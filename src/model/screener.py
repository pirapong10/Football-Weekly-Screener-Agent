from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

DEFAULT_WEIGHTS_PATH = Path(__file__).resolve().parents[2] / "config" / "weights.yaml"


@dataclass(frozen=True)
class ScreenerWeights:
    """Model weights and thresholds loaded from config/weights.yaml."""

    form_points: float = 0.35
    goal_diff_per_game: float = 0.25
    table_rank_gap: float = 0.25
    possession: float = 0.15
    strong_pass: float = 0.60
    borderline: float = 0.40
    min_matches_played: int = 6


@lru_cache(maxsize=4)
def _load_weights_cached(resolved_path: str) -> ScreenerWeights:
    data: dict[str, Any] = yaml.safe_load(
        Path(resolved_path).read_text(encoding="utf-8")
    )
    w = data["weights"]
    t = data.get("thresholds", {})
    weights = ScreenerWeights(
        form_points=float(w["form_points"]),
        goal_diff_per_game=float(w["goal_diff_per_game"]),
        table_rank_gap=float(w["table_rank_gap"]),
        possession=float(w["possession"]),
        strong_pass=float(t.get("strong_pass", 0.60)),
        borderline=float(t.get("borderline", 0.40)),
        min_matches_played=int(data.get("min_matches_played", 6)),
    )
    total = (
        weights.form_points
        + weights.goal_diff_per_game
        + weights.table_rank_gap
        + weights.possession
    )
    if abs(total - 1.0) > 1e-6:
        raise ValueError(f"Weights must sum to 1.0, got {total:.6f}")
    return weights


def load_weights(path: Path | str | None = None) -> ScreenerWeights:
    """Load and validate screener weights from YAML config (cwd-independent)."""
    target = Path(path) if path is not None else DEFAULT_WEIGHTS_PATH
    return _load_weights_cached(str(target.resolve()))


@dataclass(frozen=True)
class TeamForm:
    form_points_6m: float  # 0..18 points in last 6 matches
    goal_diff_per_game: float  # typically -3.0..+3.0
    table_rank: int  # 1..league_size
    possession_pct: float | None  # 0..100 or None if unavailable
    league_size: int = 20
    matches_played: int = 6


def normalize_team_form(team: TeamForm) -> dict[str, float | None]:
    """Normalize all team features to [0.0, 1.0] scale."""
    form_norm = max(0.0, min(1.0, team.form_points_6m / 18.0))
    gd_norm = max(0.0, min(1.0, (team.goal_diff_per_game + 3.0) / 6.0))
    rank_denom = max(1, team.league_size - 1)
    rank_norm = max(0.0, min(1.0, (team.league_size - team.table_rank) / rank_denom))
    poss_norm = (
        max(0.0, min(1.0, team.possession_pct / 100.0))
        if team.possession_pct is not None
        else None
    )
    return {
        "form_points": form_norm,
        "goal_diff_per_game": gd_norm,
        "table_rank_gap": rank_norm,
        "possession": poss_norm,
    }


def score_match(
    home: TeamForm,
    away: TeamForm,
    weights: ScreenerWeights | None = None,
) -> tuple[float, float, str]:
    """Compute (home_score, away_score, tier) using normalized pre-kickoff features.

    Returns tier in {"STRONG", "BORDERLINE", "FAIL", "INSUFFICIENT_DATA"}.
    """
    w = weights or load_weights()
    if (
        home.matches_played < w.min_matches_played
        or away.matches_played < w.min_matches_played
    ):
        return 0.0, 0.0, "INSUFFICIENT_DATA"

    h = normalize_team_form(home)
    a = normalize_team_form(away)

    use_possession = h["possession"] is not None and a["possession"] is not None
    if use_possession:
        w_form = w.form_points
        w_gd = w.goal_diff_per_game
        w_rank = w.table_rank_gap
        w_poss = w.possession
    else:
        denom = w.form_points + w.goal_diff_per_game + w.table_rank_gap
        w_form = w.form_points / denom
        w_gd = w.goal_diff_per_game / denom
        w_rank = w.table_rank_gap / denom
        w_poss = 0.0

    home_score = (
        w_form * float(h["form_points"])
        + w_gd * float(h["goal_diff_per_game"])
        + w_rank * float(h["table_rank_gap"])
        + (w_poss * float(h["possession"]) if use_possession else 0.0)
    )
    away_score = (
        w_form * float(a["form_points"])
        + w_gd * float(a["goal_diff_per_game"])
        + w_rank * float(a["table_rank_gap"])
        + (w_poss * float(a["possession"]) if use_possession else 0.0)
    )

    if home_score >= w.strong_pass and home_score > away_score:
        tier = "STRONG"
    elif home_score >= w.borderline and home_score > away_score:
        tier = "BORDERLINE"
    else:
        tier = "FAIL"
    return home_score, away_score, tier
