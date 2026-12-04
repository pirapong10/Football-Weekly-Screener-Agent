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
