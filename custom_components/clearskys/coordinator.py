"""Polls the ClearSkys tonight API for one place."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ClearSkysError, ClearSkysNoAnswer, Tonight, fetch
from .const import CONF_PROFILE, DEFAULT_PROFILE, DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type ClearSkysConfigEntry = ConfigEntry[ClearSkysCoordinator]


class ClearSkysCoordinator(DataUpdateCoordinator[Tonight]):
    """Tonight's forecast for one config entry's place and profile."""

    config_entry: ClearSkysConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ClearSkysConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN,
                         update_interval=UPDATE_INTERVAL)
        self._session = async_get_clientsession(hass)

    @property
    def profile(self) -> str:
        e = self.config_entry
        return e.options.get(CONF_PROFILE, e.data.get(CONF_PROFILE, DEFAULT_PROFILE))

    async def _async_update_data(self) -> Tonight:
        e = self.config_entry
        try:
            return await fetch(self._session, e.data[CONF_LATITUDE], e.data[CONF_LONGITUDE], self.profile)
        except ClearSkysNoAnswer as err:
            # The server was busy: keep the last forecast rather than going
            # unavailable; the next poll tries again.
            if self.data is not None:
                _LOGGER.debug("No forecast this time, keeping the last one: %s", err)
                return self.data
            raise UpdateFailed(str(err)) from err
        except ClearSkysError as err:
            raise UpdateFailed(f"ClearSkys: {err}") from err
