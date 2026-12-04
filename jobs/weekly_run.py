from __future__ import annotations

import argparse
import os
from datetime import datetime, timezone
from pathlib import Path

import yaml

from src.data.api_football import ApiFootballClient
from src.data.cache import SQLiteCache
from src.data.http_client import DailyRequestBudget
from src.delivery.telegram import (
    DeliveryDeduplicator,
    escape_html,
    send_telegram_html,
)
from src.model.backtest import HistoricalMatch, compute_pre_kickoff_form
from src.model.screener import load_weights, score_match


def run_weekly_pipeline(dry_run: bool = True) -> str:
    """Run the weekly screener pipeline: fetch -> score -> format -> Telegram."""
    api_key = os.environ.get("FOOTBALL_API_KEY", "")
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")

    leagues_cfg = yaml.safe_load(
        Path("config/leagues.yaml").read_text(encoding="utf-8")
    )
    weights = load_weights()
    cache = SQLiteCache("data/cache.db")
    budget = DailyRequestBudget(daily_limit=100, db_path="data/cache.db")
    dedup = DeliveryDeduplicator("data/cache.db")

    lines = ["<b>Weekly Football Screener</b>"]
    now_iso = datetime.now(timezone.utc).isoformat()
    run_id = datetime.now(timezone.utc).strftime("%Y-W%W")

    try:
        client = ApiFootballClient(api_key=api_key, cache=cache, budget=budget)
        for league in leagues_cfg.get("leagues", [])[:1]:
            lid = int(league["api_football_id"])
            season = int(league["season"])
            payload = client.fetch_fixtures(league_id=lid, season=season)
            records = client.parse_fixture_records(
                payload, league_code=league["name"], season=str(season)
            )
            history = [
                HistoricalMatch(
                    match_id=r.match_id,
                    kickoff_utc=r.kickoff_utc,
                    home_team_id=r.home_team_id,
                    away_team_id=r.away_team_id,
                    home_goals=r.home_goals or 0,
                    away_goals=r.away_goals or 0,
                )
                for r in records
                if r.status == "FT"
            ]
            upcoming = [r for r in records if r.status == "NS"][:5]
            for m in upcoming:
                h_form = compute_pre_kickoff_form(history, m.home_team_id, now_iso)
                a_form = compute_pre_kickoff_form(history, m.away_team_id, now_iso)
                h_score, _, tier = score_match(h_form, a_form, weights=weights)
                if tier in {"STRONG", "BORDERLINE"}:
                    lines.append(
                        f"- {escape_html(m.league_code)}: "
                        f"{escape_html(m.home_team_id)} vs {escape_html(m.away_team_id)} "
                        f"[{tier} {h_score:.2f}]"
                    )

        message = "\n".join(lines)
        if not dry_run and bot_token and chat_id:
            dedup.send_once(
                run_id=run_id,
                match_id="weekly_summary",
                message=message,
                sender=lambda msg: send_telegram_html(bot_token, chat_id, msg),
            )
        return message
    finally:
        cache.close()
        budget.close()
        dedup.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", default=False)
    args = parser.parse_args()
    print(run_weekly_pipeline(dry_run=args.dry_run))
