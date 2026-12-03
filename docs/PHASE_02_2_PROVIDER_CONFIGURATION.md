# Phase 02.2 — Provider configuration and credential safety

## Environment variables

Copy `.env.example` to `.env` and populate credentials locally. The real `.env` file is ignored by Git.

| Variable | Purpose |
|---|---|
| `API_FOOTBALL_KEY` | API-Football authentication key |
| `API_FOOTBALL_DAILY_CAP` | Local request-budget ceiling; default 100 |
| `API_FOOTBALL_BASE_URL` | API-Football v3 base URL |
| `FOOTBALL_DATA_API_KEY` | football-data.org authentication key |
| `THE_ODDS_API_KEY` | The Odds API authentication key |
| `THE_ODDS_API_REGIONS` | Odds regions, default `eu` |
| `THE_ODDS_API_BOOKMAKERS` | Optional bookmaker key allow-list |
| `ANTHROPIC_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Optional downstream integrations |

## Separation of responsibilities

- API-Football and football-data.org are candidate football-data sources for fixtures, standings, recent matches, and statistics. Their league/season coverage must be verified per competition before enabling a league.
- The Odds API is a separate odds source. It must not be used as a substitute for fixtures, standings, team form, or possession.
- Keep odds markets and bookmaker snapshots separate from the statistical screener's feature/scoring pipeline. No odds-based scoring is enabled by this configuration alone.

## Request-budget safeguards

`API_FOOTBALL_DAILY_CAP=100` is an application-side ceiling, not a claim about the provider account's purchased quota. The implementation must count requests across retries, cache hits must not consume provider requests, and the collector must stop before exceeding the configured ceiling. Record provider, endpoint, timestamp, and remaining budget without logging credentials.

## Before enabling live requests

1. Revoke and regenerate any credential that has been pasted into a chat, issue, log, or other shared surface.
2. Store replacement credentials only in local `.env` or the deployment secret manager.
3. Verify each provider's current plan quota and endpoint access in its official dashboard.
4. Verify all ten configured league IDs and season identifiers using provider responses; do not guess IDs.
5. Validate returned bookmaker keys against The Odds API response data; configured names are a requested allow-list, not proof of availability.
6. Use sanitized fixtures for adapter contract tests. Never commit raw authenticated responses or headers.

## Current implementation status

This document and `.env.example` define configuration only. They do not claim that a live adapter, quota enforcement, bookmaker filtering, or league coverage has been implemented. Those require dedicated code and tests in the next phase.
