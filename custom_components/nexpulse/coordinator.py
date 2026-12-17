"""Data update coordinator for Nexpulse."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    NexpulseAuthError,
    NexpulseClient,
    NexpulseError,
)
from .const import (
    CONF_SCAN_INTERVAL,
    CONF_STATS_RANGE,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_STATS_RANGE,
    DOMAIN,
    RUNNING_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

type NexpulseConfigEntry = ConfigEntry[NexpulseCoordinator]


class NexpulseCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll nexpulse status and statistics."""

    config_entry: NexpulseConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: NexpulseConfigEntry,
        client: NexpulseClient,
        me: dict[str, Any],
    ) -> None:
        """Initialise the coordinator."""
        self.client = client
        self.me = me
        self.stats_range = config_entry.options.get(
            CONF_STATS_RANGE, DEFAULT_STATS_RANGE
        )
        self._normal_interval = timedelta(
            seconds=int(
                config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            )
        )
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=self._normal_interval,
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch status and statistics from nexpulse."""
        try:
            status = await self.client.async_status()
        except NexpulseAuthError as err:
            raise ConfigEntryAuthFailed(
                f"Nexpulse API key was rejected: {err}"
            ) from err
        except NexpulseError as err:
            raise UpdateFailed(f"Error communicating with Nexpulse: {err}") from err

        stats: dict[str, Any] | None = None
        try:
            stats = await self.client.async_stats(self.stats_range)
        except NexpulseAuthError as err:
            raise ConfigEntryAuthFailed(
                f"Nexpulse API key was rejected: {err}"
            ) from err
        except NexpulseError as err:
            _LOGGER.warning("Could not fetch Nexpulse statistics: %s", err)

        running = bool(status.get("running"))
        self.update_interval = timedelta(
            seconds=RUNNING_SCAN_INTERVAL
            if running
            else self._normal_interval.total_seconds()
        )

        return {
            "status": status,
            "stats": stats,
            "stats_range": self.stats_range,
            "version": status.get("version") or self.me.get("version"),
        }
