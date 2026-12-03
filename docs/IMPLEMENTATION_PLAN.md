# Implementation Plan: Football Weekly Screener Agent (Telegram)

Goal: weekly fixtures summary for 10 leagues, screen home teams stronger than away
(form last 6 league matches, goals for/against, table rank, possession), deliver via Telegram.

Rules: show current code before changing it; one commit = one logical change; every phase
needs real evidence (test run, log, real Telegram message); numbers come from code, not the LLM.

## Phase 0: Setup
- Repo scaffold, `.env`, Telegram bot via BotFather, chat id
- Check data-source coverage per league (especially possession for Brasileirão, Argentina, Jupiler)
- Done when: test message reaches Telegram; API call works for 1 league

## Phase 1: Data layer (`src/data`)
- Fetch next 7 days fixtures, standings, last 6 league matches (home/away split), possession per match
- SQLite cache, rate limit, retry, `data_incomplete` flag
- Done when: real run covers every league with fixtures; missing data reported

## Phase 2: Feature engine (`src/features`)
- Form points (overall + home-only vs away-only), goals for/against per game, goal diff, rank gap, avg possession
- Done when: unit tests pass and match hand-calculated examples

## Phase 3: Screener (`src/screener`)
- Hard filter: home rank higher and away form not better
- Normalize to 0-1, weights from `config/weights.yaml`, tiers: strong / borderline / fail
- Store per-match score breakdown
- Done when: weekly run produces a ranked list; 3-5 matches verified by hand

## Phase 4: Summarizer (`src/summarizer`)
- Feed screener JSON to LLM for short Thai summaries; validate numbers against the JSON; retry/fallback to template
- Done when: 10 consecutive matches summarized with all numbers matching

## Phase 5: Telegram delivery (`src/delivery`)
- Bot API sendMessage, parse_mode=HTML, split messages over 4096 chars by league, error alerts to same chat
- Done when: full real message received and readable on mobile

## Phase 6: Scheduler (`src/jobs`)
- `weekly_run.py` end-to-end; cron / systemd / GitHub Actions; logging, run lock, dry-run mode
- Done when: scheduled run fires once with logs as evidence

## Phase 7: Backtest and tuning
- Store weekly picks, compare with actual results vs baseline (all home teams), tune weights

## Risks
- Incomplete possession data: drop that indicator for the match, mark it
- Early season (< 6 matches): skip or flag
- API quota: cache, fetch only teams playing this week
- Injuries/suspensions not captured: add later
- Stats do not guarantee results: backtest before real use
