"""Tests for the Nexpulse config flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.nexpulse.api import NexpulseAuthError, NexpulseConnectionError
from custom_components.nexpulse.const import CONF_API_KEY, CONF_URL, DOMAIN

from .conftest import ME_RUN


async def test_user_flow_success(hass: HomeAssistant) -> None:
    """A valid URL and API key create an entry."""
    with patch(
        "custom_components.nexpulse.api.NexpulseClient.async_me",
        new=AsyncMock(return_value=ME_RUN),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["type"] is FlowResultType.FORM

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_URL: "nexpulse.local:8440/", CONF_API_KEY: " npk_abc "},
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["title"] == "Nexpulse (nexpulse.local:8440)"
        assert result["data"] == {
            CONF_URL: "http://nexpulse.local:8440",
            CONF_API_KEY: "npk_abc",
        }


async def test_user_flow_invalid_auth(hass: HomeAssistant) -> None:
    """A rejected API key shows invalid_auth."""
    with patch(
        "custom_components.nexpulse.api.NexpulseClient.async_me",
        new=AsyncMock(side_effect=NexpulseAuthError("bad key")),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_URL: "http://nexpulse.local:8440", CONF_API_KEY: "bad"},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "invalid_auth"}


async def test_user_flow_cannot_connect(hass: HomeAssistant) -> None:
    """An unreachable instance shows cannot_connect."""
    with patch(
        "custom_components.nexpulse.api.NexpulseClient.async_me",
        new=AsyncMock(side_effect=NexpulseConnectionError("down")),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_URL: "http://nexpulse.local:8440", CONF_API_KEY: "npk_abc"},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "cannot_connect"}


async def test_user_flow_invalid_url(hass: HomeAssistant) -> None:
    """An unusable URL shows invalid_url without contacting nexpulse."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: "ftp://nexpulse.local", CONF_API_KEY: "npk_abc"},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_URL: "invalid_url"}


async def test_user_flow_already_configured(hass: HomeAssistant) -> None:
    """The same instance cannot be added twice."""
    MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: "http://nexpulse.local:8440", CONF_API_KEY: "npk_abc"},
        unique_id="http://nexpulse.local:8440",
    ).add_to_hass(hass)

    with patch(
        "custom_components.nexpulse.api.NexpulseClient.async_me",
        new=AsyncMock(return_value=ME_RUN),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_URL: "http://nexpulse.local:8440", CONF_API_KEY: "npk_abc"},
        )
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "already_configured"
