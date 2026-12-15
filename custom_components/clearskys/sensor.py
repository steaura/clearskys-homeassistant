"""ClearSkys sensors: tonight's score and what goes into it."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass)
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import Tonight
from .const import CONFIDENCE_LEVELS
from .coordinator import ClearSkysConfigEntry, ClearSkysCoordinator
from .entity import ClearSkysEntity


@dataclass(frozen=True, kw_only=True)
class ClearSkysSensorDescription(SensorEntityDescription):
    value: Callable[[Tonight], Any]
    attrs: Callable[[Tonight], dict[str, Any]] | None = None


def _score_attrs(t: Tonight) -> dict[str, Any]:
    return {
        "label": t.label or None,
        "band": t.band,
        "profile": t.profile_tag or "General",
        "best_window": t.best,
        # Tonight hour by hour: the place's local hour, when it starts (ISO,
        # for charts; None from an older server), the score and its band.
        "hourly": [{"hour": h.hour, "time": h.start.isoformat() if h.start else None,
                    "score": h.score, "band": h.band} for h in t.hours],
        "next_nights": [{"day": n.day, "score": n.score, "band": n.band, "label": n.label,
                         "cloud": n.cloud, "best_window": n.best} for n in t.nights],
    }


def _night(i: int, field: str) -> Callable[[Tonight], Any]:
    def get(t: Tonight) -> Any:
        return getattr(t.nights[i], field) if len(t.nights) > i else None
    return get


def _night_attrs(i: int) -> Callable[[Tonight], dict[str, Any]]:
    def get(t: Tonight) -> dict[str, Any]:
        if len(t.nights) <= i:
            return {}
        n = t.nights[i]
        return {"day": n.day, "label": n.label, "band": n.band, "cloud": n.cloud, "best_window": n.best}
    return get


SENSORS: tuple[ClearSkysSensorDescription, ...] = (
    ClearSkysSensorDescription(key="score", state_class=SensorStateClass.MEASUREMENT,
                               value=lambda t: t.score, attrs=_score_attrs),
    ClearSkysSensorDescription(key="rating", value=lambda t: t.label or None),
    ClearSkysSensorDescription(key="best_window", value=lambda t: t.best),
    ClearSkysSensorDescription(key="cloud", native_unit_of_measurement=PERCENTAGE,
                               state_class=SensorStateClass.MEASUREMENT, value=lambda t: t.cloud),
    ClearSkysSensorDescription(key="moon", native_unit_of_measurement=PERCENTAGE,
                               state_class=SensorStateClass.MEASUREMENT, value=lambda t: t.moon),
    ClearSkysSensorDescription(key="event", value=lambda t: t.event),
    ClearSkysSensorDescription(key="confidence", device_class=SensorDeviceClass.ENUM,
                               options=CONFIDENCE_LEVELS, value=lambda t: t.confidence,
                               attrs=lambda t: {"method": t.confidence_method}),
    ClearSkysSensorDescription(key="sunset", device_class=SensorDeviceClass.TIMESTAMP,
                               value=lambda t: t.sunset),
    ClearSkysSensorDescription(key="tomorrow_score", state_class=SensorStateClass.MEASUREMENT,
                               value=_night(0, "score"), attrs=_night_attrs(0)),
    ClearSkysSensorDescription(key="updated", device_class=SensorDeviceClass.TIMESTAMP,
                               entity_category=EntityCategory.DIAGNOSTIC, value=lambda t: t.made),
)


async def async_setup_entry(hass: HomeAssistant, entry: ClearSkysConfigEntry,
                            async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    async_add_entities(ClearSkysSensor(coordinator, d) for d in SENSORS)


class ClearSkysSensor(ClearSkysEntity, SensorEntity):
    entity_description: ClearSkysSensorDescription

    def __init__(self, coordinator: ClearSkysCoordinator, description: ClearSkysSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        f = self.entity_description.attrs
        return f(self.coordinator.data) if f else None
