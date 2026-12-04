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

    @property
    def actual_outcome(self) -> str:
        if self.home_goals > self.away_goals:
            return "HOME"
        if self.home_goals < self.away_goals:
            return "AWAY"
        return "DRAW"


def run_backtest(
    matches: list[HistoricalMatch],
    as_of_utc: str | None = None,
    weights: ScreenerWeights | None = None,
) -> dict[str, float | int]:
    """Backtest screener accuracy vs. always-HOME baseline using pre-kickoff data."""
    eligible = [
        m for m in matches if as_of_utc is None or m.kickoff_utc < as_of_utc
    ]
    if not eligible:
        return {"total": 0, "model_accuracy": 0.0, "baseline_home_accuracy": 0.0}

    model_hits = 0
    baseline_hits = 0
    for match in eligible:
        _, _, pick = score_match(match.home_form, match.away_form, weights=weights)
        if pick == match.actual_outcome:
            model_hits += 1
        if match.actual_outcome == "HOME":
            baseline_hits += 1

    total = len(eligible)
    return {
        "total": total,
        "model_accuracy": model_hits / total,
        "baseline_home_accuracy": baseline_hits / total,
    }
