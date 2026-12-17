"""The Nexpulse integration."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import NexpulseAuthError, NexpulseClient, NexpulseError
from .const import CONF_API_KEY, CONF_URL
from .coordinator import NexpulseConfigEntry, NexpulseCoordinator

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: NexpulseConfigEntry) -> bool:
    """Set up Nexpulse from a config entry."""
    client = NexpulseClient(
        async_get_clientsession(hass),
        entry.data[CONF_URL],
        entry.data[CONF_API_KEY],
    )
    try:
        me = await client.async_me()
    except NexpulseAuthError as err:
        raise ConfigEntryAuthFailed("Invalid Nexpulse API key") from err
    except NexpulseError as err:
        raise ConfigEntryNotReady(
            f"Unable to connect to Nexpulse: {err}"
        ) from err

    coordinator = NexpulseCoordinator(hass, entry, client, me)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: NexpulseConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload_entry(
    hass: HomeAssistant, entry: NexpulseConfigEntry
) -> None:
    """Reload the entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
