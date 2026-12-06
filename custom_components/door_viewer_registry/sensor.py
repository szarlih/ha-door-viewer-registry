import time
from homeassistant.components.sensor import SensorEntity
from . import DOMAIN

async def async_setup_entry(hass, entry, async_add_entities):
    a = hass.data[DOMAIN]['archive']
    async_add_entities([ArchiveSensor(a, key, name, unit) for key,name,unit in [('events_24h','Events 24h',None),('events_72h','Events 72h',None),('storage_size','Storage size','B'),('last_event','Last event',None)]])

class ArchiveSensor(SensorEntity):
    _attr_should_poll = False
    def __init__(self,a,key,name,unit):
        self.a,self.key = a,key
        self._attr_name = 'Door Viewer '+name
        self._attr_unique_id = 'door_viewer_'+key
        self.entity_id = 'sensor.door_viewer_'+key
        self._attr_native_unit_of_measurement = unit
    @property
    def native_value(self):
        rows=self.a.rows
        if self.key.startswith('events_'):
            hours=24 if self.key=='events_24h' else 72
            return sum(r['timestamp']>time.time()-hours*3600 for r in rows)
        if self.key=='storage_size': return sum(r['size'] for r in rows)
        if rows:
            from datetime import datetime, timezone
            return datetime.fromtimestamp(rows[0]['timestamp'],timezone.utc).isoformat()
        return None
    async def async_added_to_hass(self):
        self.a.listeners.append(self.async_write_ha_state)
        self.async_on_remove(lambda: self.a.listeners.remove(self.async_write_ha_state))
