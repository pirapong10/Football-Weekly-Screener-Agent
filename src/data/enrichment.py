from __future__ import annotations

from typing import Any, Callable

from src.data.cache import SQLiteCache


def enrich_possession_with_budget(
    matches: list[dict[str, Any]],
    this_week_team_ids: set[str],
    cache: SQLiteCache,
    fetcher: Callable[[str], dict[str, Any]],
    max_requests: int,
) -> dict[str, Any]:
    """Enrich possession stats within a weekly request budget.

    Prioritizes matches involving teams playing this week, and skips cached matches.
    """
    normalized_ids = {str(tid) for tid in this_week_team_ids}
    prioritized = sorted(
        matches,
        key=lambda m: (
            0
            if (
                str(m.get("home_team_id", "")) in normalized_ids
                or str(m.get("away_team_id", "")) in normalized_ids
            )
            else 1
        ),
    )

    requests_used = 0
    enriched_ids: list[str] = []

    for match in prioritized:
        if requests_used >= max_requests:
            break
        match_id = str(match["match_id"])
        if cache.has_finished_match_stats(match_id):
            continue

        stats = fetcher(match_id)
        cache.save_finished_match_stats(
            match_id=match_id,
            league_id=int(match["league_id"]),
            season=int(match["season"]),
            home_possession=stats.get("home_possession"),
            away_possession=stats.get("away_possession"),
            stats=stats,
        )
        requests_used += 1
        enriched_ids.append(match_id)

    return {
        "requests_used": requests_used,
        "max_requests": max_requests,
        "enriched_ids": enriched_ids,
    }
