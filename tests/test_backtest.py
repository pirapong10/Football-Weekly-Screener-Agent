from src.model.backtest import HistoricalMatch, run_backtest
from src.model.screener import ScreenerWeights, TeamForm


def test_backtest_beats_home_baseline_and_respects_weights() -> None:
    weights = ScreenerWeights()
    assert weights.possession_diff < 0.1
    assert weights.opponent_strength_6m > 0.0

    matches = [
        HistoricalMatch(
            match_id="m1",
            kickoff_utc="2025-08-16T14:00:00Z",
            home_form=TeamForm(2.1, 0.8, 6.0, 55.0, 0.75),
            away_form=TeamForm(1.0, 1.5, 3.0, 45.0, 0.40),
            home_goals=2,
            away_goals=0,
        ),
        HistoricalMatch(
            match_id="m2",
            kickoff_utc="2025-08-23T14:00:00Z",
            home_form=TeamForm(0.9, 1.8, 2.5, 62.0, 0.30),
            away_form=TeamForm(2.0, 0.7, 5.5, 38.0, 0.80),
            home_goals=0,
            away_goals=2,
        ),
    ]

    result = run_backtest(matches, as_of_utc="2025-09-01T00:00:00Z", weights=weights)
    assert result["total"] == 2
    assert result["model_accuracy"] == 1.0
    assert result["baseline_home_accuracy"] == 0.5
