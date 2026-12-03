import pytest

from src.data.request_budget import DailyRequestBudget, RequestBudgetExceeded


def test_budget_counts_each_reserved_request(tmp_path):
    budget = DailyRequestBudget(str(tmp_path / "budget.sqlite3"), daily_cap=2)
    assert budget.remaining() == 2
    assert budget.consume() == 1
    assert budget.consume() == 0
    assert budget.remaining() == 0
    with pytest.raises(RequestBudgetExceeded):
        budget.consume()


def test_budget_is_shared_between_instances(tmp_path):
    path = str(tmp_path / "budget.sqlite3")
    first = DailyRequestBudget(path, daily_cap=2)
    second = DailyRequestBudget(path, daily_cap=2)
    first.consume()
    second.consume()
    assert first.remaining() == 0
