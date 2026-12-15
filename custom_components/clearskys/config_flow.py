"""Set up ClearSkys for a place."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig, SelectSelectorMode

from .api import ClearSkysError, ClearSkysNoAnswer, fetch
from .const import CONF_PROFILE, DEFAULT_PROFILE, DOMAIN, PROFILES

PROFILE_SELECTOR = SelectSelector(SelectSelectorConfig(
    options=PROFILES, mode=SelectSelectorMode.DROPDOWN, translation_key="profile"))


class ClearSkysConfigFlow(ConfigFlow, domain=DOMAIN):
    """A place, its name and a scoring profile."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            lat, lon = user_input[CONF_LATITUDE], user_input[CONF_LONGITUDE]
            profile = user_input[CONF_PROFILE]
            # Four decimals (about 10 m): a dark site down the road is its own place.
            await self.async_set_unique_id(f"{lat:.4f},{lon:.4f},{profile}")
            self._abort_if_unique_id_configured()
            for e in self._async_current_entries(include_ignore=False):
                # Places added before 1.0.2 carry a two-decimal unique ID.
                if (round(e.data.get(CONF_LATITUDE, 999), 4), round(e.data.get(CONF_LONGITUDE, 999), 4),
                        e.options.get(CONF_PROFILE, e.data.get(CONF_PROFILE))) == (round(lat, 4), round(lon, 4), profile):
                    return self.async_abort(reason="already_configured")
            try:
                await fetch(async_get_clientsession(self.hass), lat, lon, profile)
            except ClearSkysNoAnswer:
                pass   # the server was busy; the place itself is fine
            except ClearSkysError:
                errors["base"] = "cannot_connect"
            if not errors:
                return self.async_create_entry(title=user_input[CONF_NAME], data=user_input)

        hc = self.hass.config
        schema = vol.Schema({
            vol.Required(CONF_NAME, default=hc.location_name or "Home"): str,
            vol.Required(CONF_LATITUDE, default=hc.latitude): cv.latitude,
            vol.Required(CONF_LONGITUDE, default=hc.longitude): cv.longitude,
            vol.Required(CONF_PROFILE, default=DEFAULT_PROFILE): PROFILE_SELECTOR,
        })
        return self.async_show_form(step_id="user", data_schema=self.add_suggested_values_to_schema(
            schema, user_input or {}), errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return ClearSkysOptionsFlow()


class ClearSkysOptionsFlow(OptionsFlow):
    """Change the scoring profile."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(
            CONF_PROFILE, self.config_entry.data.get(CONF_PROFILE, DEFAULT_PROFILE))
        return self.async_show_form(step_id="init", data_schema=vol.Schema({
            vol.Required(CONF_PROFILE, default=current): PROFILE_SELECTOR}))
