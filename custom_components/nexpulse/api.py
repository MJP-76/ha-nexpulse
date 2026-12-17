"""Async API client for the nexpulse REST API (v1)."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit, urlunsplit

import aiohttp

from .const import API_TIMEOUT


class NexpulseError(Exception):
    """Base error for the Nexpulse integration."""


class NexpulseConnectionError(NexpulseError):
    """Raised when the nexpulse instance cannot be reached."""


class NexpulseAuthError(NexpulseError):
    """Raised when the API key is missing, unknown or rejected."""


class NexpulseApiError(NexpulseError):
    """Raised when nexpulse answers with an error payload."""

    def __init__(self, status: int, code: str | None, message: str) -> None:
        """Initialise the error."""
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def normalize_url(value: str) -> str:
    """Return a clean base URL, or raise ValueError for an unusable one."""
    value = value.strip()
    if not value:
        raise ValueError("empty URL")
    if "://" not in value:
        value = f"http://{value}"
    parts = urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ValueError("URL must be http(s)://host[:port][/path]")
    path = parts.path.rstrip("/")
    return urlunsplit((parts.scheme, parts.netloc.lower(), path, "", ""))


def _error_from_response(data: Any, status: int) -> tuple[str | None, str]:
    """Extract (code, message) from a nexpulse error response."""
    detail = data.get("detail") if isinstance(data, dict) else None
    if isinstance(detail, dict):
        code = detail.get("code")
        message = detail.get("message") or detail.get("template") or f"HTTP {status}"
        return (str(code) if code is not None else None), str(message)
    if isinstance(detail, str) and detail:
        return None, detail
    return None, f"HTTP {status}"


class NexpulseClient:
    """Thin aiohttp client for the nexpulse API."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        base_url: str,
        api_key: str,
        timeout: float = API_TIMEOUT,
    ) -> None:
        """Initialise the client."""
        self._session = session
        self._base_url = normalize_url(base_url)
        self._api_key = api_key
        self._timeout = timeout

    @property
    def base_url(self) -> str:
        """Return the normalised base URL."""
        return self._base_url

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> Any:
        """Perform an API request and return decoded JSON."""
        url = f"{self._base_url}{path}"
        headers = {
            "X-Api-Key": self._api_key,
            "Accept": "application/json",
        }
        try:
            async with self._session.request(
                method,
                url,
                headers=headers,
                params=params,
                json=json_body,
                timeout=aiohttp.ClientTimeout(total=self._timeout),
            ) as response:
                try:
                    payload = await response.json(content_type=None)
                except (aiohttp.ContentTypeError, ValueError):
                    payload = None

                if response.status == 401:
                    _, message = _error_from_response(payload, response.status)
                    raise NexpulseAuthError(message)
                if response.status >= 400:
                    code, message = _error_from_response(payload, response.status)
                    raise NexpulseApiError(response.status, code, message)
                return payload
        except (NexpulseError,):
            raise
        except (aiohttp.ClientError, TimeoutError, OSError, ValueError) as err:
            raise NexpulseConnectionError(str(err) or err.__class__.__name__) from err

    async def async_me(self) -> dict[str, Any]:
        """Return details about the API key (GET /api/v1/me)."""
        return await self._request("GET", "/api/v1/me")

    async def async_status(self) -> dict[str, Any]:
        """Return version, running flag, live snapshot and latest result."""
        return await self._request("GET", "/api/v1/status")

    async def async_latest(self) -> dict[str, Any] | None:
        """Return the newest successful result."""
        return await self._request("GET", "/api/v1/latest")

    async def async_stats(
        self, range_name: str, source: str | None = None
    ) -> dict[str, Any]:
        """Return aggregated statistics for a range."""
        params: dict[str, str] = {"range": range_name}
        if source:
            params["source"] = source
        return await self._request("GET", "/api/v1/stats", params=params)

    async def async_start_test(
        self, source: str, server_id: str | None = None
    ) -> dict[str, Any]:
        """Start a speed test (needs a key with run scope)."""
        body: dict[str, Any] = {"source": source}
        if server_id:
            body["server_id"] = server_id
        return await self._request("POST", "/api/v1/tests", json_body=body)
