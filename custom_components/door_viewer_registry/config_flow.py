import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from . import DOMAIN

class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title="Door Viewer Registry", data=user_input)
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Required("image"): selector.EntitySelector(selector.EntitySelectorConfig(domain="image")),
            vol.Optional("alarm"): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
            vol.Optional("retention", default=72): vol.All(vol.Coerce(int), vol.Range(min=1,max=720)),
        }))
