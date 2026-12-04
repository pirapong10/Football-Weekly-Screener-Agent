from src.model.backtest import (
    HistoricalMatch,
    compute_pre_kickoff_form,
    parse_utc,
    run_backtest,
)
from src.model.screener import load_weights


def test_parse_utc_handles_timezone_offsets() -> None:
    dt_z = parse_utc("2025-08-16T14:00:00Z")
    dt_bkk = parse_utc("2025-08-16T21:00:00+07:00")
    assert dt_z == dt_bkk


def test_compute_pre_kickoff_form_ranks_teams_and_excludes_future() -> None:
    matches = [
        HistoricalMatch("m1", "2025-08-16T14:00:00Z", "57", "65", 3, 0),
        HistoricalMatch("m2", "2025-08-16T14:00:00Z", "64", "61", 1, 1),
        HistoricalMatch("m3", "2025-08-23T14:00:00Z", "57", "64", 0, 3),
    ]
    form_57 = compute_pre_kickoff_form(matches, "57", "2025-08-23T14:00:00Z")
    form_65 = compute_pre_kickoff_form(matches, "65", "2025-08-23T14:00:00Z")
    assert form_57.table_rank == 1
    assert form_65.table_rank == 4
    assert form_57.form_points_6m == 3.0


def test_run_backtest_skips_insufficient_history() -> None:
    weights = load_weights()
    matches = [
        HistoricalMatch("m1", "2025-08-16T14:00:00Z", "57", "65", 2, 0),
        HistoricalMatch("m2", "2025-08-23T14:00:00Z", "57", "64", 1, 2),
    ]
    result = run_backtest(matches, as_of_utc="2025-09-01T00:00:00Z", weights=weights)
    assert result["total"] == 2
    assert result["evaluated"] == 0
