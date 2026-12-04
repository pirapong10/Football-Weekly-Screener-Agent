from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class ScreenerWeights:
    """Model weights loaded from config/weights.yaml."""

    form_points: float = 0.35
    goal_diff_per_game: float = 0.25
    table_rank_gap: float = 0.25
    possession: float = 0.15


def load_weights(path: Path | str = "config/weights.yaml") -> ScreenerWeights:
    """Load screener weights from YAML config."""
    data: dict[str, Any] = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    w = data["weights"]
    return ScreenerWeights(
        form_points=float(w["form_points"]),
        goal_diff_per_game=float(w["goal_diff_per_game"]),
        table_rank_gap=float(w["table_rank_gap"]),
        possession=float(w["possession"]),
    )


@dataclass(frozen=True)
class TeamForm:
    form_points_6m: float  # 0..18 points in last 6 matches
    goal_diff_per_game: float  # typically -3.0..+3.0
    table_rank: int  # 1..league_size
    possession_pct: float  # 0..100
    league_size: int = 20


def normalize_team_form(team: TeamForm) -> dict[str, float]:
    """Normalize all team features to [0.0, 1.0] scale."""
    form_norm = max(0.0, min(1.0, team.form_points_6m / 18.0))
    gd_norm = max(0.0, min(1.0, (team.goal_diff_per_game + 3.0) / 6.0))
    rank_denom = max(1, team.league_size - 1)
    rank_norm = max(0.0, min(1.0, (team.league_size - team.table_rank) / rank_denom))
    poss_norm = max(0.0, min(1.0, team.possession_pct / 100.0))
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
    """Compute (home_score, away_score, pick) using normalized pre-kickoff features."""
    w = weights or load_weights()
    h = normalize_team_form(home)
    a = normalize_team_form(away)

    home_score = (
        w.form_points * h["form_points"]
        + w.goal_diff_per_game * h["goal_diff_per_game"]
        + w.table_rank_gap * h["table_rank_gap"]
        + w.possession * h["possession"]
    )
    away_score = (
        w.form_points * a["form_points"]
        + w.goal_diff_per_game * a["goal_diff_per_game"]
        + w.table_rank_gap * a["table_rank_gap"]
        + w.possession * a["possession"]
    )

    diff = home_score - away_score
    if diff > 0.10:
        pick = "HOME"
    elif diff < -0.10:
        pick = "AWAY"
    else:
        pick = "DRAW"
    return home_score, away_score, pick
