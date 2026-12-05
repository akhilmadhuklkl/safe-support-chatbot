from app.observability import Metrics, new_request_id


def test_request_ids_are_short_and_unique() -> None:
    first = new_request_id()
    second = new_request_id()

    assert len(first) == 12
    assert first != second


def test_metrics_track_handoffs_and_latency() -> None:
    metrics = Metrics()
    metrics.record_chat(
        {"should_handoff": True, "handoff_reason": "off_topic", "sources": []}, 12.5
    )

    snapshot = metrics.snapshot()

    assert snapshot["chat_requests"] == 1
    assert snapshot["handoffs"] == 1
    assert snapshot["average_latency_ms"] == 12.5
