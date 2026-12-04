from src.model.backtest import HistoricalMatch, run_backtest
from src.model.screener import TeamForm, load_weights


def test_backtest_beats_home_baseline_and_respects_weights() -> None:
    weights = load_weights("config/weights.yaml")
    assert weights.possession == 0.15

    matches = [
        HistoricalMatch(
            match_id="m1",
            kickoff_utc="2025-08-16T14:00:00Z",
            home_form=TeamForm(15.0, 1.5, 2, 55.0),
            away_form=TeamForm(6.0, -0.5, 14, 45.0),
            home_goals=2,
            away_goals=0,
        ),
        HistoricalMatch(
            match_id="m2",
            kickoff_utc="2025-08-23T14:00:00Z",
            home_form=TeamForm(4.0, -1.2, 17, 62.0),
            away_form=TeamForm(16.0, 1.8, 1, 38.0),
            home_goals=0,
            away_goals=2,
        ),
    ]

    result = run_backtest(matches, as_of_utc="2025-09-01T00:00:00Z", weights=weights)
    assert result["total"] == 2
    assert result["model_accuracy"] == 1.0
    assert result["baseline_home_accuracy"] == 0.5


def test_compute_pre_kickoff_form_excludes_future_matches() -> None:
    from src.model.backtest import compute_pre_kickoff_form

    matches = [
        HistoricalMatch(
            match_id="m1",
            kickoff_utc="2025-08-16T14:00:00Z",
            home_form=TeamForm(0, 0, 10, 50),
            away_form=TeamForm(0, 0, 10, 50),
            home_goals=2,
            away_goals=0,
            home_team_id="57",
            away_team_id="65",
        ),
        HistoricalMatch(
            match_id="m2",
            kickoff_utc="2025-08-23T14:00:00Z",
            home_form=TeamForm(0, 0, 10, 50),
            away_form=TeamForm(0, 0, 10, 50),
            home_goals=0,
            away_goals=3,
            home_team_id="57",
            away_team_id="64",
        ),
    ]
    form_before_m2 = compute_pre_kickoff_form(matches, "57", "2025-08-23T14:00:00Z")
    assert form_before_m2.form_points_6m == 3.0
    assert form_before_m2.goal_diff_per_game == 2.0
