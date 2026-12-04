from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScreenerWeights:
    """Model weights with reduced possession impact and opponent strength factor."""

    xg_diff: float = 0.45
    shots_on_target_diff: float = 0.25
    possession_diff: float = 0.05  # Reduced from typical high-possession bias
    opponent_strength_6m: float = 0.25  # Last 6 matches opponent strength


@dataclass(frozen=True)
class TeamForm:
    xg_per_match: float
    xga_per_match: float
    shots_on_target_per_match: float
    possession_pct: float
    opponent_strength_last_6: float  # Higher = stronger recent opponents (0.0 to 1.0)


def score_match(
    home: TeamForm,
    away: TeamForm,
    weights: ScreenerWeights | None = None,
) -> tuple[float, float, str]:
    """Compute (home_score, away_score, pick) using pre-kickoff team form."""
    w = weights or ScreenerWeights()

    home_net_xg = home.xg_per_match - home.xga_per_match
    away_net_xg = away.xg_per_match - away.xga_per_match

    home_score = (
        w.xg_diff * home_net_xg
        + w.shots_on_target_diff * home.shots_on_target_per_match
        + w.possession_diff * (home.possession_pct / 100.0)
        + w.opponent_strength_6m * home.opponent_strength_last_6
    )
    away_score = (
        w.xg_diff * away_net_xg
        + w.shots_on_target_diff * away.shots_on_target_per_match
        + w.possession_diff * (away.possession_pct / 100.0)
        + w.opponent_strength_6m * away.opponent_strength_last_6
    )

    diff = home_score - away_score
    if diff > 0.15:
        pick = "HOME"
    elif diff < -0.15:
        pick = "AWAY"
    else:
        pick = "DRAW"
    return home_score, away_score, pick
