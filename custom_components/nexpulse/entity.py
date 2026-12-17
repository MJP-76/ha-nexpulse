"""Base entity for the Nexpulse integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_URL, DOMAIN, NAME
from .coordinator import NexpulseConfigEntry, NexpulseCoordinator


class NexpulseEntity(CoordinatorEntity[NexpulseCoordinator]):
    """Base class for all Nexpulse entities."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: NexpulseCoordinator,
        entry: NexpulseConfigEntry,
    ) -> None:
        """Initialise the entity."""
        super().__init__(coordinator)
        self._entry = entry

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information for the Nexpulse server."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=NAME,
            manufacturer="nexpulse",
            model="Speed test tracker",
            sw_version=self.coordinator.data.get("version")
            or self.coordinator.me.get("version"),
            configuration_url=self._entry.data[CONF_URL],
        )
