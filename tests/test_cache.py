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
