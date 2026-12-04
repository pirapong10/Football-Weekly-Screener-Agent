from src.delivery.telegram import DeliveryDeduplicator


def test_telegram_delivery_deduplication() -> None:
    sent_messages: list[str] = []
    dedup = DeliveryDeduplicator()

    first = dedup.send_once("run-2026-01", "match-1", "Pick: HOME", sent_messages.append)
    second = dedup.send_once("run-2026-01", "match-1", "Pick: HOME", sent_messages.append)
    different_run = dedup.send_once("run-2026-02", "match-1", "Pick: HOME", sent_messages.append)

    assert first is True
    assert second is False
    assert different_run is True
    assert len(sent_messages) == 2


def test_split_telegram_message_over_4096() -> None:
    from src.delivery.telegram import split_telegram_message

    long_text = "a" * 5000
    chunks = split_telegram_message(long_text, limit=4096)
    assert len(chunks) == 2
    assert len(chunks[0]) == 4096
    assert len(chunks[1]) == 904


def test_send_telegram_html_hides_token_on_error(monkeypatch) -> None:
    import pytest
    import requests

    from src.delivery.telegram import escape_html, send_telegram_html, split_telegram_message

    secret_token = "999999:SECRET_TOKEN_DO_NOT_LEAK"

    def fake_post(*args, **kwargs):
        raise requests.ConnectionError(f"Failed to connect to https://api.telegram.org/bot{secret_token}/sendMessage")

    monkeypatch.setattr(requests, "post", fake_post)
    with pytest.raises(RuntimeError) as exc_info:
        send_telegram_html(secret_token, "@chat", "<b>Test</b>")
    assert secret_token not in str(exc_info.value)

    escaped = escape_html("A & B < C > D")
    assert escaped == "A &amp; B &lt; C &gt; D"

    lines = ["<b>Match 1</b>\n" * 100, "<b>Match 2</b>\n" * 100]
    chunks = split_telegram_message("".join(lines), limit=500)
    assert all(len(c) <= 500 for c in chunks)
    assert all(c.count("<b>") == c.count("</b>") for c in chunks)
