import pytest

from src.data.http_client import DailyRequestBudget, fetch_with_retry


def test_fetch_with_retry_succeeds_after_transient_error() -> None:
    attempts = 0

    def flaky_fetch() -> dict:
        nonlocal attempts
        attempts += 1
        if attempts < 2:
            return {"errors": {"rateLimit": "Too many requests"}, "response": []}
        return {"errors": [], "response": [{"id": 1}]}

    result = fetch_with_retry(flaky_fetch, max_retries=3, backoff_seconds=0.0)
    assert attempts == 2
    assert result["errors"] == []


def test_fetch_with_retry_raises_when_exhausted() -> None:
    def always_fail() -> dict:
        return {"errors": {"plan": "Blocked"}, "response": []}

    with pytest.raises(RuntimeError, match="failed after 2 attempts"):
        fetch_with_retry(always_fail, max_retries=2, backoff_seconds=0.0)


def test_daily_budget_counts_every_retry() -> None:
    budget = DailyRequestBudget(daily_limit=5)
    attempts = 0

    def flaky_fetch() -> dict:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            return {"errors": {"rateLimit": "limit"}, "response": []}
        return {"errors": [], "response": []}

    fetch_with_retry(flaky_fetch, max_retries=3, backoff_seconds=0.0, budget=budget)
    assert budget.used_today() == 3
    budget.close()
