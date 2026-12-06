"""Local door viewer event archive."""
import asyncio
import hashlib
import logging
import time
from pathlib import Path
import sqlite3
from aiohttp import web
from homeassistant.components.http import HomeAssistantView, KEY_HASS, StaticPathConfig
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.image import async_get_image
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change
from homeassistant.util import dt as dt_util
from homeassistant.const import Platform, EVENT_HOMEASSISTANT_STARTED

DOMAIN = "door_viewer_registry"
_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR, Platform.NUMBER, Platform.BUTTON]

class Archive:
    def __init__(self, hass, entry):
        self.hass, self.entry = hass, entry
        self.path = Path(hass.config.path('.storage', 'door_viewer_registry'))
        self.retention = entry.options.get('retention', entry.data['retention'])
        self.lock = asyncio.Lock()
        self.rows = []
        self.listeners = []
        self.active = True
    def db(self):
        db = sqlite3.connect(self.path / 'events.sqlite3')
        db.execute('PRAGMA secure_delete=ON')
        return db
    def init(self):
        self.path.mkdir(parents=True, exist_ok=True)
        with self.db() as db:
            db.execute('CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, ts REAL, kind TEXT, mime TEXT, data BLOB)')
    def purge(self):
        with self.db() as db:
            db.execute('DELETE FROM events WHERE ts <= ?', (time.time()-self.retention*3600,))
    def refresh(self):
        with self.db() as db:
            return [dict(zip(('id','timestamp','kind','size'), r)) for r in db.execute('SELECT id,ts,kind,length(data) FROM events WHERE ts>? ORDER BY ts DESC', (time.time()-self.retention*3600,))]
    def insert(self, key, ts, kind, mime, data):
        with self.db() as db:
            db.execute('INSERT OR IGNORE INTO events VALUES (?,?,?,?,?)',(key,ts,kind,mime,data))
    def picture(self, key):
        with self.db() as db:
            return db.execute('SELECT mime,data FROM events WHERE id=? AND ts>?',(key,time.time()-self.retention*3600)).fetchone()
    def clear(self):
        with self.db() as db:
            db.execute('DELETE FROM events')
    async def update(self):
        self.rows = await self.hass.async_add_executor_job(self.refresh)
        for listener in list(self.listeners):
            listener()
        self.hass.bus.async_fire("door_viewer_registry_updated")
    async def cleanup(self, _now=None):
        async with self.lock:
            await self.hass.async_add_executor_job(self.purge)
            await self.update()
    async def capture(self, state):
        if not self.active or not state:
            return
        stamp = dt_util.parse_datetime(state.state)
        if stamp is None:
            return
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)
        ts = stamp.timestamp()
        key = hashlib.sha256(f'{state.entity_id}:{ts}'.encode()).hexdigest()
        async with self.lock:
            if not self.active or ts <= time.time()-self.retention*3600 or any(r['id']==key for r in self.rows):
                return
            for attempt in range(3):
                current = self.hass.states.get(state.entity_id)
                if current is None or current.state != state.state:
                    return
                try:
                    photo = await async_get_image(self.hass,state.entity_id)
                    current = self.hass.states.get(state.entity_id)
                    if current is None or current.state != state.state:
                        return
                    alarm = self.hass.states.get(self.entry.data.get('alarm',''))
                    kind = alarm.state if alarm and alarm.state not in ('unknown','unavailable') else 'Unknown'
                    await self.hass.async_add_executor_job(self.insert,key,ts,kind,photo.content_type,photo.content)
                    await self.update()
                    return
                except Exception:
                    if attempt == 2:
                        _LOGGER.exception('Unable to archive image %s',state.state)
                    else:
                        await asyncio.sleep(2)

class EventsView(HomeAssistantView):
    url = '/api/door_viewer_registry/events'
    name = 'api:door_viewer_registry:events'
    requires_auth = True
    async def get(self, request):
        archive = request.app[KEY_HASS].data.get(DOMAIN,{}).get('archive')
        if not archive or not request['hass_user'].permissions.check_entity(archive.entry.data['image'],'read'):
            raise web.HTTPForbidden()
        rows = [r for r in archive.rows if r['timestamp']>time.time()-archive.retention*3600]
        return self.json({'events':rows,'retention':archive.retention,'size':sum(r['size'] for r in rows)})

class PictureView(HomeAssistantView):
    url = '/api/door_viewer_registry/picture/{key}'
    name = 'api:door_viewer_registry:picture'
    requires_auth = True
    async def get(self,request,key):
        archive = request.app[KEY_HASS].data.get(DOMAIN,{}).get('archive')
        if not archive or not request['hass_user'].permissions.check_entity(archive.entry.data['image'],'read'):
            raise web.HTTPForbidden()
        result = await archive.hass.async_add_executor_job(archive.picture,key)
        if not result:
            raise web.HTTPNotFound()
        return web.Response(body=result[1],content_type=result[0],headers={'Cache-Control':'no-store'})

async def async_setup_entry(hass,entry):
    data = hass.data.setdefault(DOMAIN,{})
    if not data.get("frontend_registered"):
        url = "/door_viewer_registry/door-viewer-registry-card.js"
        await hass.http.async_register_static_paths([StaticPathConfig(url, str(Path(__file__).with_name("door-viewer-registry-card.js")), False)])
        add_extra_js_url(hass, url + "?v=0.1.2")
        data["frontend_registered"] = True
    archive = Archive(hass,entry)
    await hass.async_add_executor_job(archive.init)
    await archive.cleanup()
    data['archive'] = archive
    if not data.get('views'):
        hass.http.register_view(EventsView())
        hass.http.register_view(PictureView())
        data['views'] = True
    async def changed(event):
        old,new = event.data.get('old_state'),event.data.get('new_state')
        if new and (not old or old.state != new.state):
            await archive.capture(new)
    async def initial(_event=None):
        await archive.capture(hass.states.get(entry.data['image']))
    entry.async_on_unload(async_track_state_change_event(hass,[entry.data['image']],changed))
    entry.async_on_unload(async_track_time_change(hass,archive.cleanup,hour=3,minute=0,second=0))
    await hass.config_entries.async_forward_entry_setups(entry,PLATFORMS)
    if hass.is_running:
        hass.async_create_task(initial())
    else:
        entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED,initial))
    return True

async def async_unload_entry(hass,entry):
    if await hass.config_entries.async_unload_platforms(entry,PLATFORMS):
        archive = hass.data[DOMAIN].pop('archive')
        archive.active = False
        return True
    return False
