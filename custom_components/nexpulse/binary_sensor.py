"""Binary sensor platform for Nexpulse."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import NexpulseConfigEntry, NexpulseCoordinator
from .entity import NexpulseEntity

_LIVE_ATTRIBUTES = (
    "result_id",
    "source",
    "trigger",
    "phase",
    "server",
    "location",
    "ping_ms",
    "download_mbps",
    "upload_mbps",
    "current_mbps",
    "started_at",
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NexpulseConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Nexpulse binary sensor."""
    coordinator: NexpulseCoordinator = entry.runtime_data
    async_add_entities([NexpulseRunningBinarySensor(coordinator, entry)])


class NexpulseRunningBinarySensor(NexpulseEntity, BinarySensorEntity):
    """Whether a speed test is currently running."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING
    _attr_translation_key = "test_running"
    _attr_icon = "mdi:speedometer"

    def __init__(
        self, coordinator: NexpulseCoordinator, entry: NexpulseConfigEntry
    ) -> None:
        """Initialise the binary sensor."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_test_running"

    @property
    def is_on(self) -> bool:
        """Return True while a test is running."""
        status = self.coordinator.data.get("status") or {}
        return bool(status.get("running"))

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return live progress details while a test is running."""
        status = self.coordinator.data.get("status") or {}
        live = status.get("live")
        if not isinstance(live, dict):
            return None
        attributes = {
            key: live[key] for key in _LIVE_ATTRIBUTES if live.get(key) is not None
        }
        return attributes or None
