# Phase 03 — API-Football adapter and request-budget controls

## Implemented in this branch

- `ApiFootballProvider` implements the normalized `FootballDataProvider` interface.
- Reads `API_FOOTBALL_KEY`, `API_FOOTBALL_BASE_URL`, and `API_FOOTBALL_DAILY_CAP` from environment variables.
- Sends the API key only in the documented `x-apisports-key` request header.
- Maps API-Football fixtures, standings, and the latest completed team fixtures into normalized domain models.
- Uses a persistent SQLite UTC-day request budget shared across provider calls.
- Reserves budget before every outbound HTTP attempt, including retries. If the cap is reached, no additional request is sent.
- Does not log or include credentials in adapter-generated errors.
- Adds provider-specific nullable league identifiers; no competition IDs are guessed.

## Important data limitation

The recent-match adapter does not call the per-fixture statistics endpoint. Therefore `possession_pct` remains `None` until a separate, budget-aware statistics enrichment step is implemented. It must never be silently converted to zero.

API-Football documents that fixtures support league/season/date filters and team/last filters; standings are returned by league/season; fixture statistics are a separate endpoint. See the official [API-Football v3 documentation](https://www.api-football.com/documentation-v3).

## Daily cap semantics

`API_FOOTBALL_DAILY_CAP=100` is enforced locally by this application. It is not a statement of the provider account's plan allowance. The budget counts HTTP attempts (including retries) in UTC calendar days and is persisted in `data/request_budget.sqlite3`. The file is ignored by Git.

## Not implemented / not claimed

- Live API request verification using the account credentials.
- Automatic discovery or approval of all ten league IDs and current season coverage.
- football-data.org fallback adapter.
- The Odds API adapter, bookmaker-key verification, odds snapshots, or AH/1X2 normalization.
- Possession enrichment.
- Provider plan/quota verification.

The Odds API is intentionally a separate market-data service. Its documented sports/odds endpoints use sport keys discovered from its sports endpoint and regions/markets parameters; configured bookmaker names must be verified against actual API responses. See [The Odds API v4 documentation](https://the-odds-api.com/liveapi/guides/v4/).

football-data.org remains a candidate secondary source. Its free-plan rate policy and competition access are account/plan-dependent; competition availability must be confirmed before assigning codes. See the official [competition documentation](https://docs.football-data.org/general/v4/competition.html) and [API policies](https://docs.football-data.org/general/v4/policies.html).

## Tests

Unit tests use sanitized fixture payloads and mocked HTTP responses. No real API key is needed for CI. A passing CI run validates adapter mapping and request-budget behavior, not live account access or league coverage.
