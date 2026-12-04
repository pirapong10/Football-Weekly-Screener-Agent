import pytest

from src.model.screener import ScreenerWeights, TeamForm, score_match


def test_screener_matches_hand_calculation() -> None:
    weights = ScreenerWeights(
        xg_diff=0.45,
        shots_on_target_diff=0.25,
        possession_diff=0.05,
        opponent_strength_6m=0.25,
    )
    home = TeamForm(
        xg_per_match=2.0,
        xga_per_match=1.0,
        shots_on_target_per_match=4.0,
        possession_pct=60.0,
        opponent_strength_last_6=0.8,
    )
    away = TeamForm(
        xg_per_match=1.0,
        xga_per_match=1.0,
        shots_on_target_per_match=2.0,
        possession_pct=40.0,
        opponent_strength_last_6=0.4,
    )

    # Hand calculation:
    # home_score = 0.45*(2.0-1.0) + 0.25*4.0 + 0.05*0.60 + 0.25*0.8 = 0.45 + 1.00 + 0.03 + 0.20 = 1.68
    # away_score = 0.45*(1.0-1.0) + 0.25*2.0 + 0.05*0.40 + 0.25*0.4 = 0.00 + 0.50 + 0.02 + 0.10 = 0.62
    home_score, away_score, pick = score_match(home, away, weights=weights)
    assert home_score == pytest.approx(1.68, abs=1e-6)
    assert away_score == pytest.approx(0.62, abs=1e-6)
    assert pick == "HOME"
