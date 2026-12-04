from src.data.cache import SQLiteCache


def test_sqlite_cache_zero_requests_on_second_run() -> None:
    cache = SQLiteCache()
    calls = 0

    def fake_fetch() -> dict:
        nonlocal calls
        calls += 1
        return {"response": [{"id": 1}]}

    first = cache.get_or_fetch("fixtures:39:2024", fake_fetch)
    second = cache.get_or_fetch("fixtures:39:2024", fake_fetch)

    assert first == second
    assert calls == 1

    cache.save_finished_match_stats("1208021", 39, 2024, 55.0, 45.0, {"shots": 12})
    assert cache.has_finished_match_stats("1208021") is True
    cache.close()


def test_sqlite_cache_ttl_expiration() -> None:
    cache = SQLiteCache()
    calls = 0

    def fake_fetch() -> dict:
        nonlocal calls
        calls += 1
        return {"call": calls}

    first = cache.get_or_fetch("standings:39:2024", fake_fetch, ttl_seconds=60.0)
    second = cache.get_or_fetch("standings:39:2024", fake_fetch, ttl_seconds=60.0)
    expired = cache.get_or_fetch("standings:39:2024", fake_fetch, ttl_seconds=0.0)

    assert first == {"call": 1}
    assert second == {"call": 1}
    assert expired == {"call": 2}
    assert calls == 2
    cache.close()
