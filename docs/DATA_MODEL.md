# Data Model

This document defines the core tables and fields for `Football-Weekly-Screener-Agent`.

## 1. `matches`
Stores scheduled and completed football matches.

| Field | Type | Nullable | Description |
|---|---|---|---|
| `match_id` | TEXT (PK) | NO | Unique match identifier from the data provider |
| `league_code` | TEXT | NO | League identifier (e.g., `EPL`, `LALIGA`) |
| `season` | TEXT | NO | Season string (e.g., `2025-2026`) |
| `kickoff_utc` | TEXT (ISO-8601) | NO | Scheduled kickoff timestamp in UTC |
| `home_team_id` | TEXT | NO | Home team identifier |
| `away_team_id` | TEXT | NO | Away team identifier |
| `home_goals` | INTEGER | YES | Full-time home goals (NULL if not finished) |
| `away_goals` | INTEGER | YES | Full-time away goals (NULL if not finished) |
| `status` | TEXT | NO | Match status (`SCHEDULED`, `LIVE`, `FINISHED`, `POSTPONED`) |
| `updated_at` | TEXT (ISO-8601) | NO | Last update timestamp in UTC |

## 2. `team_match_stats`
Stores per-team match statistics (used for rolling form and backtesting, strictly filtered by `kickoff_utc < target_kickoff_utc`).

| Field | Type | Nullable | Description |
|---|---|---|---|
| `match_id` | TEXT (PK, FK) | NO | Reference to `matches.match_id` |
| `team_id` | TEXT (PK) | NO | Team identifier |
| `is_home` | BOOLEAN | NO | Whether the team played at home |
| `xg` | REAL | YES | Expected goals |
| `xga` | REAL | YES | Expected goals against |
| `shots` | INTEGER | YES | Total shots |
| `shots_on_target` | INTEGER | YES | Shots on target |
| `possession_pct` | REAL | YES | Ball possession percentage (0-100) |
| `opponent_rank` | INTEGER | YES | Opponent league rank prior to kickoff |

## 3. `predictions`
Stores model/screener outputs per match and run.

| Field | Type | Nullable | Description |
|---|---|---|---|
| `prediction_id` | TEXT (PK) | NO | Unique prediction identifier |
| `run_id` | TEXT | NO | Screener execution run identifier |
| `match_id` | TEXT (FK) | NO | Reference to `matches.match_id` |
| `home_score` | REAL | NO | Computed screener score for home team |
| `away_score` | REAL | NO | Computed screener score for away team |
| `pick` | TEXT | NO | Recommended pick (`HOME`, `AWAY`, `DRAW`, `SKIP`) |
| `confidence` | REAL | NO | Confidence score (0.0-1.0) |
| `created_at` | TEXT (ISO-8601) | NO | Creation timestamp in UTC |

## 4. `delivery_log`
Prevents duplicate notifications (e.g., Telegram) for the same `run_id` and `match_id`.

| Field | Type | Nullable | Description |
|---|---|---|---|
| `delivery_id` | TEXT (PK) | NO | Unique delivery record identifier |
| `run_id` | TEXT | NO | Screener execution run identifier |
| `match_id` | TEXT (FK) | NO | Reference to `matches.match_id` |
| `channel` | TEXT | NO | Delivery channel (e.g., `telegram`) |
| `status` | TEXT | NO | Delivery status (`SENT`, `FAILED`, `SKIPPED_DUPLICATE`) |
| `sent_at` | TEXT (ISO-8601) | NO | Delivery timestamp in UTC |

## 5. Model Features (API-Verified)
API-Football `/fixtures` does not provide xG in the base fixture payload. Therefore, the screener uses the 4 API-verified features normalized to `[0.0, 1.0]` before weighting, with `config/weights.yaml` as the single source of truth:
- `form_points`: Points from the last 6 matches (normalized by max 18 points)
- `goal_diff_per_game`: Goal difference per match (normalized to `[0.0, 1.0]`)
- `table_rank_gap`: League table rank (inverted & normalized by league size)
- `possession`: Average possession percentage (normalized to `[0.0, 1.0]`)
