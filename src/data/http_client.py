from __future__ import annotations

from typing import Any, Callable


def fetch_with_retry(
    fetcher: Callable[[], dict[str, Any]],
    max_retries: int = 3,
) -> dict[str, Any]:
    """Retry API calls when the response contains non-empty 'errors'."""
    last_payload: dict[str, Any] = {}
    for _ in range(max_retries):
        payload = fetcher()
        last_payload = payload
        if not payload.get("errors"):
            return payload
    return last_payload
