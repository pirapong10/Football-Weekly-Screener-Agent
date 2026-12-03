# Phase 02.1 — Automated Testing

## CI policy

GitHub Actions runs the pytest suite for Python 3.10, 3.11, and 3.12 on pushes to `main` or feature branches, pull requests targeting `main`, and manual dispatch.

## Added coverage

- Provider service requests fixtures and standings once per league.
- Recent-match requests are made once per unique team, with a six-match limit.
- Invalid league IDs, seasons, naive datetimes, and reversed date windows are rejected.

## Current limitations

The CI workflow has been committed but has not yet been observed running. A green status must be confirmed from the GitHub Actions run before treating this phase as verified. Provider-specific API contract tests remain blocked on choosing a provider and confirming credentials, league identifiers, and data coverage.
