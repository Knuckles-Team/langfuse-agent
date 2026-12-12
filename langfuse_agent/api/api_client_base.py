#!/usr/bin/env python
import logging
import math
import re
from collections.abc import Mapping
from typing import Any

import requests
from scion_sdk.config import setting
from scion_sdk.exceptions import ApiError, AuthError

logger = logging.getLogger(__name__)

# Regex patterns for masking sensitive data in logs.
_API_KEY_PATTERN = re.compile(r'[A-Za-z0-9]{32,}')
_PROJECT_ID_PATTERN = re.compile(r'/projects/[^/\s]+')


def _sanitize_for_logging(value: str) -> str:
    """Return a log-safe version with sensitive identifiers masked."""
    value = _PROJECT_ID_PATTERN.sub("/projects/[REDACTED_PROJECT_ID]", value)
    return value


class BaseApiClient:
    def __init__(
        self,
        public_key: str,
        secret_key: str,
        host: str,
        timeout: float | None = None,
        transport_kwargs: Mapping[str, Any] | None = None,
    ):
        self.public_key = public_key
        self.secret_key = secret_key
        self.host = host.rstrip("/")
        configured = timeout
        if configured is None:
            try:
                configured = float(setting("LANGFUSE_REQUEST_TIMEOUT_SECONDS", "30"))
            except (TypeError, ValueError):
                configured = 30.0
        if not math.isfinite(configured):
            configured = 30.0
        self.timeout = min(120.0, max(1.0, configured))
        supplied_transport = dict(transport_kwargs or {})
        if not supplied_transport.keys() <= {"verify", "cert", "proxies"}:
            raise ValueError("langfuse_transport_contract_invalid")
        # Prevent insecure SSL configuration.
        if "verify" in supplied_transport and not supplied_transport["verify"]:
            raise ValueError(
                "SSL verification cannot be disabled for Langfuse API connections"
            )
        self._transport_kwargs = supplied_transport

    def _request(
        self,
        method: str,
        endpoint: str,
        data: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        url = f"{self.host}{endpoint}"
        try:
            response = requests.request(
                method,
                url,
                auth=(self.public_key, self.secret_key),
                json=data,
                params=params,
                headers={"Content-Type": "application/json"},
                timeout=self.timeout,
                **self._transport_kwargs,
            )
            if response.status_code == 401:
                raise AuthError("langfuse_authentication_failed")
            response.raise_for_status()
            if response.text:
                return response.json()
            return {"success": True}
        except requests.exceptions.RequestException as e:
            # Sanitize the URL before logging to prevent secret exposure.
            safe_url = _sanitize_for_logging(url)
            logger.debug(
                "langfuse_api request failed: %s %s — %s", method, safe_url, e
            )
            raise ApiError(f"langfuse_api_request_failed:{type(e).__name__}") from None
