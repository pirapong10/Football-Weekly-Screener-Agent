from src.data.http_client import fetch_with_retry


def test_fetch_with_retry_succeeds_after_transient_error() -> None:
    attempts = 0

    def flaky_fetch() -> dict:
        nonlocal attempts
        attempts += 1
        if attempts < 2:
            return {"errors": {"rateLimit": "Too many requests"}, "response": []}
        return {"errors": [], "response": [{"id": 1}]}

    result = fetch_with_retry(flaky_fetch, max_retries=3)
    assert attempts == 2
    assert result["errors"] == []
