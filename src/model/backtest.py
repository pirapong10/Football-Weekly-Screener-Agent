from __future__ import annotations

from dataclasses import dataclass

from src.model.screener import ScreenerWeights, TeamForm, score_match


@dataclass(frozen=True)
class HistoricalMatch:
    match_id: str
    kickoff_utc: str
    home_form: TeamForm
    away_form: TeamForm
    home_goals: int
    away_goals: int
    home_team_id: str = ""
    away_team_id: str = ""

    @property
    def actual_outcome(self) -> str:
        if self.home_goals > self.away_goals:
            return "HOME"
        if self.home_goals < self.away_goals:
            return "AWAY"
        return "DRAW"


def compute_pre_kickoff_form(
    matches: list[HistoricalMatch],
    team_id: str,
    target_kickoff_utc: str,
    window: int = 6,
) -> TeamForm:
    """Compute rolling team form strictly from matches with kickoff_utc < target_kickoff_utc."""
    past = [
        m
        for m in matches
        if m.kickoff_utc < target_kickoff_utc
        and (m.home_team_id == team_id or m.away_team_id == team_id)
    ]
    past.sort(key=lambda m: m.kickoff_utc)
    recent = past[-window:]
    if not recent:
        return TeamForm(0.0, 0.0, 10, 50.0)

    points = 0.0
    gd_total = 0
    for m in recent:
        is_home = m.home_team_id == team_id
        gf = m.home_goals if is_home else m.away_goals
        ga = m.away_goals if is_home else m.home_goals
        gd_total += gf - ga
        if gf > ga:
            points += 3.0
        elif gf == ga:
            points += 1.0

    return TeamForm(
        form_points_6m=points,
        goal_diff_per_game=gd_total / len(recent),
        table_rank=10,
        possession_pct=50.0,
    )


def run_backtest(
    matches: list[HistoricalMatch],
    as_of_utc: str | None = None,
    weights: ScreenerWeights | None = None,
) -> dict[str, float | int]:
    """Backtest screener precision on screened HOME picks vs. always-HOME baseline."""
    eligible = [
        m for m in matches if as_of_utc is None or m.kickoff_utc < as_of_utc
    ]
    if not eligible:
        return {
            "total": 0,
            "screened_count": 0,
            "model_accuracy": 0.0,
            "screened_home_precision": 0.0,
            "baseline_home_accuracy": 0.0,
        }

    model_hits = 0
    screened_home = 0
    screened_home_hits = 0
    baseline_hits = 0

    for match in eligible:
        _, _, pick = score_match(match.home_form, match.away_form, weights=weights)
        if pick == match.actual_outcome:
            model_hits += 1
        if pick == "HOME":
            screened_home += 1
            if match.actual_outcome == "HOME":
                screened_home_hits += 1
        if match.actual_outcome == "HOME":
            baseline_hits += 1

    total = len(eligible)
    return {
        "total": total,
        "screened_count": screened_home,
        "model_accuracy": model_hits / total,
        "screened_home_precision": (
            screened_home_hits / screened_home if screened_home else 0.0
        ),
        "baseline_home_accuracy": baseline_hits / total,
    }
