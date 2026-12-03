# Phase 02 — Data Provider & Validation

## Implemented in this branch

- Normalized models for fixtures, standings, and team match records.
- Provider interface that isolates vendor-specific API payloads from application logic.
- Collection service with timezone-aware date-window validation and six-match request contract.
- Deterministic validators for duplicate identifiers, malformed timestamps, invalid statistics, and incomplete coverage.
- Explicit status values: `DATA VERIFIED`, `DATA INCOMPLETE`, and `DATA NOT VERIFIED`.
- SQLite JSON cache with configurable TTL.
- HTTP GET helper with bounded exponential retry and per-client minimum request interval.
- Unit tests for validators, cache behavior, and HTTP retry behavior.

## Provider integration is intentionally not included yet

The repository currently has no confirmed provider account, API key, or verified provider league identifiers. Therefore this phase defines the adapter contract but does not claim live coverage for any of the configured leagues. A concrete adapter must map provider responses into the normalized models and have fixture/standings/recent-match contract tests using sanitized sample payloads.

## Data quality rules

- Missing possession is a warning, never silently converted to zero.
- Fewer than six matches is incomplete coverage, not a failed match record.
- Invalid identifiers, duplicate team/match keys, invalid timestamps, and out-of-range possession are validation errors.
- Do not pass data with validation errors to scoring or summarization.
- Store provider name, fetch timestamp, season, league ID, and raw-response hash in adapter metadata when a real adapter is added.

## Verification

Run locally:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

A passing local test run is required before merging. This environment has not executed the repository test suite, so no test-pass claim is made here.
