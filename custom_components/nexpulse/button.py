"""Button platform for Nexpulse."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import (
    NexpulseApiError,
    NexpulseAuthError,
    NexpulseConnectionError,
)
from .const import (
    CONF_SERVER_ID,
    CONF_SOURCE,
    DEFAULT_SOURCE,
    RUNNING_SCAN_INTERVAL,
)
from .coordinator import NexpulseConfigEntry, NexpulseCoordinator
from .entity import NexpulseEntity

_ERROR_MESSAGES = {
    "busy": "A Nexpulse test is already running.",
    "key_read_only": "This API key is read-only and cannot start tests.",
    "invalid_server_id": "The configured server ID is not valid for this source.",
    "unknown_source": "The configured source does not exist.",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NexpulseConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the start-test button when the API key may run tests."""
    coordinator: NexpulseCoordinator = entry.runtime_data
    if not coordinator.me.get("can_run_tests"):
        return
    async_add_entities([NexpulseStartTestButton(coordinator, entry)])


class NexpulseStartTestButton(NexpulseEntity, ButtonEntity):
    """Start a speed test through the nexpulse API."""

    _attr_translation_key = "start_test"
    _attr_icon = "mdi:speedometer"

    def __init__(
        self, coordinator: NexpulseCoordinator, entry: NexpulseConfigEntry
    ) -> None:
        """Initialise the button."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_start_test"

    async def async_press(self) -> None:
        """Start a test with the configured source."""
        options = self._entry.options
        source = str(options.get(CONF_SOURCE, DEFAULT_SOURCE))
        server_id = str(options.get(CONF_SERVER_ID) or "").strip() or None

        try:
            await self.coordinator.client.async_start_test(source, server_id)
        except NexpulseAuthError as err:
            raise HomeAssistantError(
                "Nexpulse rejected the API key. Reconfigure the integration."
            ) from err
        except NexpulseApiError as err:
            message = _ERROR_MESSAGES.get(err.code or "", err.message)
            if err.code == "source_disabled":
                message = f"The '{source}' source is disabled in nexpulse."
            raise HomeAssistantError(message) from err
        except NexpulseConnectionError as err:
            raise HomeAssistantError(f"Could not reach Nexpulse: {err}") from err

        self.coordinator.update_interval = timedelta(
            seconds=RUNNING_SCAN_INTERVAL
        )
        await self.coordinator.async_request_refresh()
