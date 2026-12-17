"""Tests for the Nexpulse API client."""

from __future__ import annotations

from typing import Any

import aiohttp
import pytest

from custom_components.nexpulse.api import (
    NexpulseApiError,
    NexpulseAuthError,
    NexpulseClient,
    NexpulseConnectionError,
    _error_from_response,
    normalize_url,
)


class FakeResponse:
    """Minimal aiohttp-like response."""

    def __init__(self, status: int, payload: Any) -> None:
        self.status = status
        self._payload = payload

    async def json(self, content_type: str | None = None) -> Any:
        if self._payload is None:
            raise ValueError("no json")
        return self._payload

    async def __aenter__(self) -> FakeResponse:
        return self

    async def __aexit__(self, *args: Any) -> None:
        return None


class FakeSession:
    """Minimal aiohttp-like session recording requests."""

    def __init__(self, response: FakeResponse | Exception) -> None:
        self.response = response
        self.calls: list[dict[str, Any]] = []

    def request(self, method: str, url: str, **kwargs: Any) -> Any:
        self.calls.append({"method": method, "url": url, **kwargs})
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("http://192.168.1.50:8440", "http://192.168.1.50:8440"),
        ("http://192.168.1.50:8440/", "http://192.168.1.50:8440"),
        ("192.168.1.50:8440", "http://192.168.1.50:8440"),
        ("https://NEXPULSE.example.com/prefix/", "https://nexpulse.example.com/prefix"),
        ("  http://host:8440  ", "http://host:8440"),
    ],
)
def test_normalize_url(raw: str, expected: str) -> None:
    """URLs are normalised consistently."""
    assert normalize_url(raw) == expected


@pytest.mark.parametrize("raw", ["", "   ", "ftp://host", "http://", "://bad"])
def test_normalize_url_invalid(raw: str) -> None:
    """Unusable URLs raise ValueError."""
    with pytest.raises(ValueError):
        normalize_url(raw)


def test_error_from_response_variants() -> None:
    """Error payloads expose code and message when present."""
    assert _error_from_response(
        {"detail": {"code": "busy", "message": "A test is already running."}}, 409
    ) == ("busy", "A test is already running.")
    assert _error_from_response({"detail": "Not signed in."}, 401) == (
        None,
        "Not signed in.",
    )
    assert _error_from_response(None, 500) == (None, "HTTP 500")


async def test_client_sends_api_key_and_returns_json() -> None:
    """The client sends X-Api-Key and decodes JSON."""
    session = FakeSession(FakeResponse(200, {"scope": "run"}))
    client = NexpulseClient(session, "http://nexpulse.local:8440/", "npk_key")
    result = await client.async_me()
    assert result == {"scope": "run"}
    call = session.calls[0]
    assert call["method"] == "GET"
    assert call["url"] == "http://nexpulse.local:8440/api/v1/me"
    assert call["headers"]["X-Api-Key"] == "npk_key"


async def test_client_stats_params() -> None:
    """Stats requests pass the range query."""
    session = FakeSession(FakeResponse(200, {"tests": 0}))
    client = NexpulseClient(session, "http://nexpulse.local:8440", "npk_key")
    await client.async_stats("30d")
    assert session.calls[0]["params"] == {"range": "30d"}
    assert session.calls[0]["url"].endswith("/api/v1/stats")


async def test_client_start_test_body() -> None:
    """Starting a test posts the source and optional server ID."""
    session = FakeSession(FakeResponse(202, {"id": 1}))
    client = NexpulseClient(session, "http://nexpulse.local:8440", "npk_key")
    await client.async_start_test("ookla", "1234")
    call = session.calls[0]
    assert call["method"] == "POST"
    assert call["json"] == {"source": "ookla", "server_id": "1234"}


async def test_client_auth_error() -> None:
    """401 responses map to NexpulseAuthError."""
    session = FakeSession(
        FakeResponse(401, {"detail": {"code": "invalid_api_key", "message": "Bad key."}})
    )
    client = NexpulseClient(session, "http://nexpulse.local:8440", "bad")
    with pytest.raises(NexpulseAuthError):
        await client.async_status()


async def test_client_api_error() -> None:
    """Error payloads map to NexpulseApiError with code."""
    session = FakeSession(
        FakeResponse(409, {"detail": {"code": "busy", "message": "A test is already running."}})
    )
    client = NexpulseClient(session, "http://nexpulse.local:8440", "npk_key")
    with pytest.raises(NexpulseApiError) as err:
        await client.async_start_test("cloudflare")
    assert err.value.status == 409
    assert err.value.code == "busy"


async def test_client_connection_error() -> None:
    """Client errors map to NexpulseConnectionError."""
    session = FakeSession(aiohttp.ClientConnectionError("refused"))
    client = NexpulseClient(session, "http://nexpulse.local:8440", "npk_key")
    with pytest.raises(NexpulseConnectionError):
        await client.async_status()
