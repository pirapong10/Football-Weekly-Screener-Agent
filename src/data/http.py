"""HTTP helper with bounded retries and a per-client minimum request interval."""
import time
from typing import Any, Callable

import requests


class RetryingHttpClient:
    def __init__(self, timeout_seconds: float = 15, max_retries: int = 3,
                 backoff_seconds: float = 0.5, min_interval_seconds: float = 0.25,
                 session: requests.Session | None = None,
                 before_request: Callable[[], Any] | None = None):
        if timeout_seconds <= 0 or max_retries < 0 or backoff_seconds < 0 or min_interval_seconds < 0:
            raise ValueError("invalid HTTP client configuration")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self.min_interval_seconds = min_interval_seconds
        self.session = session or requests.Session()
        self.before_request = before_request
        self._last_request_at = 0.0

    def get_json(self, url: str, params: dict[str, Any] | None = None,
                 headers: dict[str, str] | None = None) -> Any:
        if not url:
            raise ValueError("url must not be empty")
        for attempt in range(self.max_retries + 1):
            # Called before every outbound attempt, including retries, so a daily
            # quota reservation is never bypassed by retry behavior.
            if self.before_request is not None:
                self.before_request()
            wait = self.min_interval_seconds - (time.monotonic() - self._last_request_at)
            if wait > 0:
                time.sleep(wait)
            try:
                response = self.session.get(url, params=params, headers=headers,
                                            timeout=self.timeout_seconds)
                self._last_request_at = time.monotonic()
                response.raise_for_status()
                return response.json()
            except (requests.Timeout, requests.ConnectionError, requests.HTTPError,
                    requests.exceptions.JSONDecodeError) as exc:
                retryable = not isinstance(exc, requests.HTTPError) or (
                    exc.response is not None and
                    (exc.response.status_code == 429 or exc.response.status_code >= 500)
                )
                if not retryable or attempt >= self.max_retries:
                    raise
                time.sleep(self.backoff_seconds * (2 ** attempt))
        raise RuntimeError("HTTP request failed")
