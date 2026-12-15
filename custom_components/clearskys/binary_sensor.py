"""On when tonight scores Good or Excellent: the trigger for automations."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import ClearSkysConfigEntry
from .entity import ClearSkysEntity


async def async_setup_entry(hass: HomeAssistant, entry: ClearSkysConfigEntry,
                            async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([ClearSkysGoodNight(entry.runtime_data, "good_night")])


class ClearSkysGoodNight(ClearSkysEntity, BinarySensorEntity):
    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.good

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        t = self.coordinator.data
        return {"score": t.score, "label": t.label or None, "best_window": t.best}
