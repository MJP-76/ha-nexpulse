"""Shared test fixtures for the Nexpulse integration."""

from __future__ import annotations

import pytest

ME_RUN = {
    "name": "Home Assistant",
    "scope": "run",
    "can_run_tests": True,
    "version": "0.6.0",
}

ME_READ = {
    "name": "Home Assistant",
    "scope": "read",
    "can_run_tests": False,
    "version": "0.6.0",
}

LATEST = {
    "id": 42,
    "started_at": "2026-12-17T10:00:00+00:00",
    "finished_at": "2026-12-17T10:00:20+00:00",
    "source": "cloudflare",
    "trigger": "schedule",
    "schedule_id": 1,
    "status": "ok",
    "error_code": None,
    "server_id": "1234",
    "server_name": "London",
    "server_location": "London, GB",
    "isp": "Example ISP",
    "external_ip": "203.0.113.10",
    "result_url": None,
    "download_mbps": 500.5,
    "upload_mbps": 90.25,
    "ping_ms": 12.4,
    "jitter_ms": 1.2,
    "ping_low_ms": 10.1,
    "ping_high_ms": 15.9,
    "packet_loss": None,
    "loaded_down_ms": 35.0,
    "loaded_up_ms": 48.5,
    "bytes_down": 123456,
    "bytes_up": 12345,
    "below_plan": False,
}

STATUS = {
    "version": "0.6.0",
    "running": False,
    "live": None,
    "latest": LATEST,
}

LIVE = {
    "type": "snapshot",
    "running": True,
    "result_id": 43,
    "source": "cloudflare",
    "trigger": "api",
    "started_at": "2026-12-17T10:05:00+00:00",
    "phase": "download",
    "server": "London",
    "location": "London, GB",
    "ping_ms": 12.0,
    "download_mbps": 210.5,
    "upload_mbps": None,
    "current_mbps": 230.0,
    "samples": [],
}

STATUS_RUNNING = {
    "version": "0.6.0",
    "running": True,
    "live": LIVE,
    "latest": LATEST,
}

STATS = {
    "range": "7d",
    "tests": 10,
    "ok": 9,
    "failed": 1,
    "below_plan": 2,
    "download_mbps": {"avg": 480.0, "min": 400.0, "max": 550.0, "median": 490.0},
    "upload_mbps": {"avg": 88.0, "min": 80.0, "max": 95.0, "median": 89.0},
    "ping_ms": {"avg": 13.0, "min": 11.0, "max": 16.0, "median": 12.5},
    "jitter_ms": {"avg": 1.5, "min": 1.0, "max": 2.0, "median": 1.4},
    "packet_loss": {"avg": None, "min": None, "max": None, "median": None},
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading custom integrations from custom_components."""
    yield
