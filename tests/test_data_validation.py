from src.data.models import Fixture, MatchRecord, Standing
from src.data.validation import validate_fixtures, validate_recent_matches, validate_standings


def test_fixture_validation_detects_duplicate_and_bad_date():
    fixture = Fixture("fx1", "league", 2026, "not-a-date", "h", "Home", "a", "Away")
    report = validate_fixtures([fixture, fixture])
    assert not report.is_valid
    assert any("duplicate" in error for error in report.errors)
    assert any("invalid kickoff" in error for error in report.errors)


def test_standings_flags_early_season_as_incomplete():
    rows = [Standing("league", 2026, "t1", "Team", 1, 3, 7, 5, 2)]
    report = validate_standings(rows, expected_team_count=2)
    assert report.is_valid
    assert report.status == "DATA INCOMPLETE"
    assert len(report.warnings) == 2


def test_recent_matches_rejects_invalid_possession():
    row = MatchRecord("m1", "league", 2026, "t1", "t2",
                      "2026-08-01T12:00:00Z", "home", "W", 2, 0, 101)
    report = validate_recent_matches([row], expected_limit=1)
    assert not report.is_valid
    assert any("possession_pct" in error for error in report.errors)


def test_missing_possession_is_warning_not_fake_zero():
    row = MatchRecord("m1", "league", 2026, "t1", "t2",
                      "2026-08-01T12:00:00Z", "home", "W", 2, 0, None)
    report = validate_recent_matches([row], expected_limit=1)
    assert report.is_valid
    assert report.status == "DATA INCOMPLETE"
