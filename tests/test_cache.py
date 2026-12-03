import time
from src.data.cache import SQLiteCache


def test_cache_round_trip(tmp_path):
    cache = SQLiteCache(str(tmp_path / "cache.sqlite3"), ttl_seconds=60)
    cache.set("league:2026", {"fixtures": [1, 2]})
    assert cache.get("league:2026") == {"fixtures": [1, 2]}


def test_cache_expires(tmp_path):
    cache = SQLiteCache(str(tmp_path / "cache.sqlite3"), ttl_seconds=1)
    cache.set("key", {"ok": True})
    time.sleep(1.1)
    assert cache.get("key") is None


def test_empty_key_is_rejected(tmp_path):
    cache = SQLiteCache(str(tmp_path / "cache.sqlite3"))
    try:
        cache.set("", {})
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")
