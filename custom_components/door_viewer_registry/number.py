from homeassistant.components.number import NumberEntity
from . import DOMAIN
async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Retention(hass.data[DOMAIN]['archive'])])
class Retention(NumberEntity):
    _attr_name='Door Viewer Retention hours'
    _attr_unique_id='door_viewer_retention_hours'
    _attr_native_min_value=1
    _attr_native_max_value=720
    _attr_native_step=1
    _attr_native_unit_of_measurement='h'
    _attr_should_poll=False
    def __init__(self,a):
        self.a=a
        self.entity_id='number.door_viewer_retention_hours'
    @property
    def native_value(self): return self.a.retention
    async def async_set_native_value(self,value):
        self.a.retention=int(value)
        self.hass.config_entries.async_update_entry(self.a.entry,options={**self.a.entry.options,'retention':int(value)})
        async with self.a.lock:
            await self.a.update()
        self.async_write_ha_state()
