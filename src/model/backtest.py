from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from src.model.screener import ScreenerWeights, TeamForm, score_match


def parse_utc(ts: str) -> datetime:
    """Parse an ISO-8601 timestamp (e.g. '...Z' or '...+07:00') into UTC datetime."""
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@dataclass(frozen=True)
class HistoricalMatch:
    match_id: str
    kickoff_utc: str
    home_team_id: str
    away_team_id: str
    home_goals: int
    away_goals: int
    home_possession: float | None = None
    away_possession: float | None = None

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
    """Compute rolling form and league rank strictly before target_kickoff_utc."""
    target_dt = parse_utc(target_kickoff_utc)
    prior_matches = [m for m in matches if parse_utc(m.kickoff_utc) < target_dt]

    # Compute league table standings strictly from prior_matches
    table: dict[str, list[int]] = {}  # team_id -> [points, gd, gf]
    for m in prior_matches:
        for tid in (m.home_team_id, m.away_team_id):
            if tid not in table:
                table[tid] = [0, 0, 0]
        h_gd = m.home_goals - m.away_goals
        a_gd = -h_gd
        table[m.home_team_id][1] += h_gd
        table[m.home_team_id][2] += m.home_goals
        table[m.away_team_id][1] += a_gd
        table[m.away_team_id][2] += m.away_goals
        if m.home_goals > m.away_goals:
            table[m.home_team_id][0] += 3
        elif m.home_goals < m.away_goals:
            table[m.away_team_id][0] += 3
        else:
            table[m.home_team_id][0] += 1
            table[m.away_team_id][0] += 1

    sorted_teams = sorted(
        table.keys(),
        key=lambda tid: (table[tid][0], table[tid][1], table[tid][2]),
        reverse=True,
    )
    league_size = max(len(sorted_teams), 2)
    rank = sorted_teams.index(team_id) + 1 if team_id in table else (league_size // 2)

    team_matches = [
        m
        for m in prior_matches
        if m.home_team_id == team_id or m.away_team_id == team_id
    ]
    team_matches.sort(key=lambda m: parse_utc(m.kickoff_utc))
    recent = team_matches[-window:]
    if not recent:
        return TeamForm(0.0, 0.0, rank, None, league_size=league_size, matches_played=0)

    points = 0.0
    gd_total = 0
    poss_values: list[float] = []
    for m in recent:
        is_home = m.home_team_id == team_id
        gf = m.home_goals if is_home else m.away_goals
        ga = m.away_goals if is_home else m.home_goals
        gd_total += gf - ga
        if gf > ga:
            points += 3.0
        elif gf == ga:
            points += 1.0
        poss = m.home_possession if is_home else m.away_possession
        if poss is not None:
            poss_values.append(poss)

    avg_poss = sum(poss_values) / len(poss_values) if poss_values else None
    return TeamForm(
        form_points_6m=points,
        goal_diff_per_game=gd_total / len(recent),
        table_rank=rank,
        possession_pct=avg_poss,
        league_size=league_size,
        matches_played=len(team_matches),
    )


def run_backtest(
    matches: list[HistoricalMatch],
    as_of_utc: str | None = None,
    weights: ScreenerWeights | None = None,
) -> dict[str, float | int]:
    """Backtest screener precision on STRONG HOME picks vs. always-HOME baseline."""
    as_of_dt = parse_utc(as_of_utc) if as_of_utc is not None else None
    eligible = [
        m for m in matches if as_of_dt is None or parse_utc(m.kickoff_utc) < as_of_dt
    ]
    eligible.sort(key=lambda m: parse_utc(m.kickoff_utc))

    evaluated = 0
    strong_count = 0
    strong_hits = 0
    baseline_hits = 0

    for match in eligible:
        home_form = compute_pre_kickoff_form(
            eligible, match.home_team_id, match.kickoff_utc
        )
        away_form = compute_pre_kickoff_form(
            eligible, match.away_team_id, match.kickoff_utc
        )
        _, _, tier = score_match(home_form, away_form, weights=weights)
        if tier == "INSUFFICIENT_DATA":
            continue

        evaluated += 1
        if tier == "STRONG":
            strong_count += 1
            if match.actual_outcome == "HOME":
                strong_hits += 1
        if match.actual_outcome == "HOME":
            baseline_hits += 1

    return {
        "total": len(eligible),
        "evaluated": evaluated,
        "strong_count": strong_count,
        "strong_precision": strong_hits / strong_count if strong_count else 0.0,
        "baseline_home_accuracy": baseline_hits / evaluated if evaluated else 0.0,
    }
