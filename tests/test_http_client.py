import requests
import pytest
from src.data.http import RetryingHttpClient


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self.payload = payload or {"ok": True}

    def raise_for_status(self):
        if self.status_code >= 400:
            error = requests.HTTPError(f"status {self.status_code}")
            error.response = self
            raise error

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = 0

    def get(self, *args, **kwargs):
        self.calls += 1
        item = next(self.responses)
        if isinstance(item, Exception):
            raise item
        return item


def test_http_client_retries_server_error():
    session = FakeSession([FakeResponse(503), FakeResponse(200, {"data": 1})])
    client = RetryingHttpClient(max_retries=1, backoff_seconds=0,
                                min_interval_seconds=0, session=session)
    assert client.get_json("https://example.test") == {"data": 1}
    assert session.calls == 2


def test_http_client_does_not_retry_client_error():
    session = FakeSession([FakeResponse(401), FakeResponse(200)])
    client = RetryingHttpClient(max_retries=2, backoff_seconds=0,
                                min_interval_seconds=0, session=session)
    with pytest.raises(requests.HTTPError):
        client.get_json("https://example.test")
    assert session.calls == 1


def test_http_client_requires_url():
    client = RetryingHttpClient(min_interval_seconds=0)
    with pytest.raises(ValueError):
        client.get_json("")


def test_before_request_runs_for_each_retry():
    reservations = []
    session = FakeSession([FakeResponse(503), FakeResponse(200)])
    client = RetryingHttpClient(max_retries=1, backoff_seconds=0,
                                min_interval_seconds=0, session=session,
                                before_request=lambda: reservations.append("reserved"))
    client.get_json("https://example.test")
    assert len(reservations) == 2
