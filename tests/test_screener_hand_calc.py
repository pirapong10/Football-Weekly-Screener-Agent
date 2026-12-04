import pytest

from src.model.screener import TeamForm, load_weights, normalize_team_form, score_match


def test_load_weights_cwd_independent(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    weights = load_weights()
    assert weights.form_points == 0.35
    assert weights.strong_pass == 0.60
    assert weights.borderline == 0.40
    assert weights.min_matches_played == 6


def test_screener_tiers_and_insufficient_data() -> None:
    weights = load_weights()
    strong_home = TeamForm(18.0, 3.0, 1, 100.0, matches_played=6)
    weak_away = TeamForm(0.0, -3.0, 20, 0.0, matches_played=6)
    h_score, a_score, tier = score_match(strong_home, weak_away, weights=weights)
    assert h_score == pytest.approx(1.0)
    assert a_score == pytest.approx(0.0)
    assert tier == "STRONG"

    borderline_home = TeamForm(9.0, 0.0, 10, 50.0, matches_played=6)
    _, _, tier_b = score_match(borderline_home, weak_away, weights=weights)
    assert tier_b == "BORDERLINE"

    fail_home = TeamForm(3.0, -1.5, 18, 35.0, matches_played=6)
    _, _, tier_f = score_match(fail_home, borderline_home, weights=weights)
    assert tier_f == "FAIL"

    low_matches = TeamForm(18.0, 3.0, 1, 100.0, matches_played=3)
    _, _, tier_insuff = score_match(low_matches, weak_away, weights=weights)
    assert tier_insuff == "INSUFFICIENT_DATA"


def test_missing_possession_renormalizes_weights() -> None:
    weights = load_weights()
    home = TeamForm(18.0, 3.0, 1, None, matches_played=6)
    away = TeamForm(0.0, -3.0, 20, 50.0, matches_played=6)
    h_norm = normalize_team_form(home)
    assert h_norm["possession"] is None

    h_score, a_score, tier = score_match(home, away, weights=weights)
    assert h_score == pytest.approx(1.0)
    assert a_score == pytest.approx(0.0)
    assert tier == "STRONG"
