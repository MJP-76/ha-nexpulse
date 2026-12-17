"""Constants for the Nexpulse integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "nexpulse"
NAME: Final = "Nexpulse"

CONF_URL: Final = "url"
CONF_API_KEY: Final = "api_key"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_STATS_RANGE: Final = "stats_range"
CONF_SOURCE: Final = "source"
CONF_SERVER_ID: Final = "server_id"

DEFAULT_SCAN_INTERVAL: Final = 300
MIN_SCAN_INTERVAL: Final = 30
MAX_SCAN_INTERVAL: Final = 3600
RUNNING_SCAN_INTERVAL: Final = 5

DEFAULT_STATS_RANGE: Final = "7d"
STATS_RANGES: Final = ("24h", "7d", "30d", "90d", "all")

DEFAULT_SOURCE: Final = "cloudflare"
SOURCES: Final = ("cloudflare", "librespeed", "ookla", "iperf3")

API_TIMEOUT: Final = 15
