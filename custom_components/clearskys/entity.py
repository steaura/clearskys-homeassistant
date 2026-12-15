"""Shared entity base: one device per place."""
from __future__ import annotations

from urllib.parse import urlencode

from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, DOMAIN, SITE_URL, VERSION
from .coordinator import ClearSkysCoordinator


class ClearSkysEntity(CoordinatorEntity[ClearSkysCoordinator]):
    """An entity of one place's forecast."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION

    def __init__(self, coordinator: ClearSkysCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        query = urlencode({"lat": round(entry.data[CONF_LATITUDE], 4),
                           "lon": round(entry.data[CONF_LONGITUDE], 4), "name": entry.title})
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"ClearSkys {entry.title}",
            manufacturer="ClearSkys",
            model="Stargazing forecast",
            sw_version=VERSION,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=f"{SITE_URL}/?{query}",
        )
