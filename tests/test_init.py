"""Tests for setting up the Nexpulse integration and its entities."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.nexpulse.const import CONF_API_KEY, CONF_URL, DOMAIN

from .conftest import ME_READ, ME_RUN, STATS, STATUS, STATUS_RUNNING

ENTRY_DATA = {
    CONF_URL: "http://nexpulse.local:8440",
    CONF_API_KEY: "npk_test",
}


def _entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        data=ENTRY_DATA,
        unique_id="http://nexpulse.local:8440",
        title="Nexpulse (nexpulse.local:8440)",
    )


def _patches(me=ME_RUN, status=STATUS, stats=STATS):
    return (
        patch(
            "custom_components.nexpulse.api.NexpulseClient.async_me",
            new=AsyncMock(return_value=me),
        ),
        patch(
            "custom_components.nexpulse.api.NexpulseClient.async_status",
            new=AsyncMock(return_value=status),
        ),
        patch(
            "custom_components.nexpulse.api.NexpulseClient.async_stats",
            new=AsyncMock(return_value=stats),
        ),
    )


async def test_setup_creates_entities(hass: HomeAssistant) -> None:
    """Setting up the entry creates the expected entities with values."""
    entry = _entry()
    entry.add_to_hass(hass)

    p_me, p_status, p_stats = _patches()
    with p_me, p_status, p_stats:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED

    state = hass.states.get("sensor.nexpulse_latest_download")
    assert state is not None
    assert state.state == "500.5"
    assert state.attributes["unit_of_measurement"] == "Mbit/s"

    assert hass.states.get("sensor.nexpulse_latest_upload").state == "90.25"
    assert hass.states.get("sensor.nexpulse_latest_ping").state == "12.4"
    assert hass.states.get("sensor.nexpulse_latest_jitter").state == "1.2"
    assert hass.states.get("sensor.nexpulse_latest_ping_high").state == "15.9"
    assert hass.states.get("sensor.nexpulse_latest_packet_loss").state == "unknown"
    assert hass.states.get("sensor.nexpulse_latest_loaded_down").state == "35.0"
    assert (
        hass.states.get("sensor.nexpulse_latest_timestamp").state
        == "2026-12-17T10:00:20+00:00"
    )

    result = hass.states.get("sensor.nexpulse_latest_result")
    assert result.state == "ok"
    assert result.attributes["server_name"] == "London"
    assert result.attributes["isp"] == "Example ISP"
    assert result.attributes["below_plan"] is False
    assert result.attributes["source"] == "cloudflare"

    avg = hass.states.get("sensor.nexpulse_stats_download_avg")
    assert avg.state == "480.0"
    assert avg.attributes["range"] == "7d"
    assert avg.attributes["min"] == 400.0
    assert avg.attributes["max"] == 550.0
    assert avg.attributes["median"] == 490.0

    tests = hass.states.get("sensor.nexpulse_stats_tests")
    assert tests.state == "10"
    assert tests.attributes["ok"] == 9
    assert tests.attributes["failed"] == 1
    assert tests.attributes["below_plan"] == 2

    running = hass.states.get("binary_sensor.nexpulse_test_running")
    assert running.state == "off"

    button = hass.states.get("button.nexpulse_start_test")
    assert button is not None

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_read_only_key_hides_button(hass: HomeAssistant) -> None:
    """A read-only key does not create the start button."""
    entry = _entry()
    entry.add_to_hass(hass)

    p_me, p_status, p_stats = _patches(me=ME_READ)
    with p_me, p_status, p_stats:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert hass.states.get("button.nexpulse_start_test") is None
    assert hass.states.get("sensor.nexpulse_latest_download").state == "500.5"


async def test_start_test_button(hass: HomeAssistant) -> None:
    """Pressing the button starts a test and switches to fast polling."""
    entry = _entry()
    entry.add_to_hass(hass)
    start_mock = AsyncMock(return_value={"id": 43})

    p_me, p_status, p_stats = _patches(status=STATUS_RUNNING)
    with p_me, p_status, p_stats, patch(
        "custom_components.nexpulse.api.NexpulseClient.async_start_test",
        new=start_mock,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        await hass.services.async_call(
            "button",
            "press",
            {"entity_id": "button.nexpulse_start_test"},
            blocking=True,
        )
        await hass.async_block_till_done()

    start_mock.assert_awaited_once_with("cloudflare", None)
    assert entry.runtime_data.update_interval == timedelta(seconds=5)

    running = hass.states.get("binary_sensor.nexpulse_test_running")
    assert running.state == "on"
    assert running.attributes["phase"] == "download"
    assert running.attributes["current_mbps"] == 230.0
