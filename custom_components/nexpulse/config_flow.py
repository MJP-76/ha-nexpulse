"""Config and options flow for Nexpulse."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    NexpulseAuthError,
    NexpulseClient,
    NexpulseError,
    normalize_url,
)
from .const import (
    CONF_API_KEY,
    CONF_SCAN_INTERVAL,
    CONF_SERVER_ID,
    CONF_SOURCE,
    CONF_STATS_RANGE,
    CONF_URL,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SOURCE,
    DEFAULT_STATS_RANGE,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    SOURCES,
    STATS_RANGES,
)

_API_KEY_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


class NexpulseConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Nexpulse."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial setup step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                url = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors[CONF_URL] = "invalid_url"
            else:
                api_key = user_input[CONF_API_KEY].strip()
                client = NexpulseClient(
                    async_get_clientsession(self.hass), url, api_key
                )
                try:
                    await client.async_me()
                except NexpulseAuthError:
                    errors["base"] = "invalid_auth"
                except NexpulseError:
                    errors["base"] = "cannot_connect"
                else:
                    await self.async_set_unique_id(url)
                    self._abort_if_unique_id_configured()
                    netloc = urlsplit(url).netloc
                    return self.async_create_entry(
                        title=f"Nexpulse ({netloc})",
                        data={CONF_URL: url, CONF_API_KEY: api_key},
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_URL, default="http://"): str,
                    vol.Required(CONF_API_KEY): _API_KEY_SELECTOR,
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> config_entries.ConfigFlowResult:
        """Handle reauthentication when the API key is rejected."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Ask for a new API key."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            api_key = user_input[CONF_API_KEY].strip()
            client = NexpulseClient(
                async_get_clientsession(self.hass), entry.data[CONF_URL], api_key
            )
            try:
                await client.async_me()
            except NexpulseAuthError:
                errors["base"] = "invalid_auth"
            except NexpulseError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    data={**entry.data, CONF_API_KEY: api_key},
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_API_KEY): _API_KEY_SELECTOR}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> NexpulseOptionsFlow:
        """Return the options flow handler."""
        return NexpulseOptionsFlow()


class NexpulseOptionsFlow(config_entries.OptionsFlowWithReload):
    """Handle options for Nexpulse."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Manage the Nexpulse options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        options = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=options.get(
                            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                        ),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_SCAN_INTERVAL,
                            max=MAX_SCAN_INTERVAL,
                            step=10,
                            unit_of_measurement="seconds",
                            mode=NumberSelectorMode.BOX,
                        )
                    ),
                    vol.Required(
                        CONF_STATS_RANGE,
                        default=options.get(CONF_STATS_RANGE, DEFAULT_STATS_RANGE),
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=list(STATS_RANGES),
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Required(
                        CONF_SOURCE,
                        default=options.get(CONF_SOURCE, DEFAULT_SOURCE),
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=list(SOURCES),
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Optional(
                        CONF_SERVER_ID,
                        description={
                            "suggested_value": options.get(CONF_SERVER_ID, "")
                        },
                    ): TextSelector(),
                }
            ),
        )
