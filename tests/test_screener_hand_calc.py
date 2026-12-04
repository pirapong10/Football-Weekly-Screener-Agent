import pytest

from src.model.screener import TeamForm, load_weights, normalize_team_form, score_match


def test_screener_loads_weights_and_normalizes_features() -> None:
    weights = load_weights("config/weights.yaml")
    assert weights.form_points == 0.35
    assert weights.possession == 0.15

    home = TeamForm(
        form_points_6m=18.0,
        goal_diff_per_game=3.0,
        table_rank=1,
        possession_pct=100.0,
        league_size=20,
    )
    away = TeamForm(
        form_points_6m=0.0,
        goal_diff_per_game=-3.0,
        table_rank=20,
        possession_pct=0.0,
        league_size=20,
    )

    h_norm = normalize_team_form(home)
    a_norm = normalize_team_form(away)
    assert all(v == pytest.approx(1.0) for v in h_norm.values())
    assert all(v == pytest.approx(0.0) for v in a_norm.values())

    home_score, away_score, pick = score_match(home, away, weights=weights)
    assert home_score == pytest.approx(1.0)
    assert away_score == pytest.approx(0.0)
    assert pick == "HOME"
