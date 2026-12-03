"""Deterministic validation for normalized provider output."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable
from .models import Fixture, MatchRecord, Standing


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors

    @property
    def status(self) -> str:
        if self.errors:
            return "DATA NOT VERIFIED"
        if self.warnings:
            return "DATA INCOMPLETE"
        return "DATA VERIFIED"


def _valid_iso_datetime(value: str) -> bool:
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except (TypeError, ValueError):
        return False


def validate_fixtures(items: Iterable[Fixture]) -> ValidationReport:
    report = ValidationReport()
    seen: set[str] = set()
    for item in items:
        if not item.fixture_id:
            report.errors.append("fixture_id is missing")
        elif item.fixture_id in seen:
            report.errors.append(f"duplicate fixture_id: {item.fixture_id}")
        seen.add(item.fixture_id)
        if not item.league_id or not item.home_team_id or not item.away_team_id:
            report.errors.append(f"fixture {item.fixture_id}: required team/league identifier missing")
        if item.home_team_id == item.away_team_id and item.home_team_id:
            report.errors.append(f"fixture {item.fixture_id}: home and away team are identical")
        if not _valid_iso_datetime(item.kickoff_utc):
            report.errors.append(f"fixture {item.fixture_id}: invalid kickoff_utc")
    return report


def validate_standings(items: Iterable[Standing], expected_team_count: int | None = None) -> ValidationReport:
    report = ValidationReport()
    seen_ids: set[str] = set()
    seen_ranks: set[int] = set()
    rows = list(items)
    for item in rows:
        if not item.team_id or item.team_id in seen_ids:
            report.errors.append(f"missing or duplicate team_id: {item.team_id}")
        seen_ids.add(item.team_id)
        if item.rank < 1 or item.rank in seen_ranks:
            report.errors.append(f"invalid or duplicate rank: {item.rank}")
        seen_ranks.add(item.rank)
        if min(item.played, item.points, item.goals_for, item.goals_against) < 0:
            report.errors.append(f"negative table statistic for team {item.team_id}")
        if item.played < 6:
            report.warnings.append(f"team {item.team_id}: fewer than 6 matches played")
    if expected_team_count is not None and len(rows) != expected_team_count:
        report.warnings.append(f"expected {expected_team_count} teams, received {len(rows)}")
    return report


def validate_recent_matches(items: Iterable[MatchRecord], expected_limit: int = 6) -> ValidationReport:
    report = ValidationReport()
    seen: set[tuple[str, str]] = set()
    rows = list(items)
    for item in rows:
        key = (item.team_id, item.match_id)
        if not item.match_id or key in seen:
            report.errors.append(f"missing or duplicate team/match key: {key}")
        seen.add(key)
        if item.venue not in {"home", "away"}:
            report.errors.append(f"match {item.match_id}: venue must be home or away")
        if item.result not in {"W", "D", "L"}:
            report.errors.append(f"match {item.match_id}: result must be W, D or L")
        if min(item.goals_for, item.goals_against) < 0:
            report.errors.append(f"match {item.match_id}: goals cannot be negative")
        if not _valid_iso_datetime(item.played_at_utc):
            report.errors.append(f"match {item.match_id}: invalid played_at_utc")
        if item.possession_pct is not None and not 0 <= item.possession_pct <= 100:
            report.errors.append(f"match {item.match_id}: possession_pct must be between 0 and 100")
        if item.possession_pct is None:
            report.warnings.append(f"match {item.match_id}: possession unavailable")
    if len(rows) < expected_limit:
        report.warnings.append(f"only {len(rows)} of {expected_limit} requested matches available")
    return report
