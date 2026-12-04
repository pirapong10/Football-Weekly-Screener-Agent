from __future__ import annotations

from typing import Any


def parse_standings_groups(payload: dict[str, Any]) -> list[list[dict[str, Any]]]:
    """Extract all standing groups from an API-Football standings response."""
    response = payload.get("response", [])
    if not response:
        return []
    league_block = response[0].get("league", {})
    raw_standings = league_block.get("standings", [])
    return [group for group in raw_standings if isinstance(group, list) and group]


def validate_standings_groups(groups: list[list[dict[str, Any]]]) -> bool:
    """Validate that every group has non-empty rows with rank, team, and points."""
    if not groups:
        return False
    for group in groups:
        if not group:
            return False
        for row in group:
            if "rank" not in row or "team" not in row or "points" not in row:
                return False
    return True


def filter_fixtures_by_status(
    payload: dict[str, Any],
    allowed_statuses: set[str],
) -> list[dict[str, Any]]:
    """Filter API-Football fixture items by their short status code (e.g. FT, NS)."""
    items = payload.get("response", [])
    return [
        item
        for item in items
        if item.get("fixture", {}).get("status", {}).get("short") in allowed_statuses
    ]
