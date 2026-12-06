from homeassistant.components.button import ButtonEntity
from . import DOMAIN
async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Clear(hass.data[DOMAIN]['archive'])])
class Clear(ButtonEntity):
    _attr_name='Door Viewer Clear history'
    _attr_unique_id='door_viewer_clear_history'
    def __init__(self,a):
        self.a=a
        self.entity_id='button.door_viewer_clear_history'
    async def async_press(self):
        async with self.a.lock:
            await self.hass.async_add_executor_job(self.a.clear)
            await self.a.update()
