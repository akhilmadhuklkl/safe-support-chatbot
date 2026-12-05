from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import MEMORY, app

client = TestClient(app)


def test_end_to_end_conversation_keeps_context_and_sources() -> None:
    conversation_id = f"e2e-{uuid4().hex}"

    first = client.post(
        "/chat",
        json={"conversation_id": conversation_id, "message": "How do I reset my password?"},
    )
    second = client.post(
        "/chat",
        json={"conversation_id": conversation_id, "message": "What if the email does not arrive?"},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["sources"][0]["title"] == "Password Reset"
    assert second.json()["sources"][0]["title"] == "Password Reset"
    assert len(MEMORY.get(conversation_id)) == 4


def test_end_to_end_handoff_masks_sensitive_data() -> None:
    conversation_id = f"e2e-{uuid4().hex}"
    response = client.post(
        "/chat",
        json={
            "conversation_id": conversation_id,
            "message": "My issue is complicated. Email me at user@example.com and send me to a human agent.",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["should_handoff"] is True
    assert payload["handoff_summary"]["recommended_team"] == "General Support"
    assert "user@example.com" not in payload["handoff_summary"]["conversation"]


def test_end_to_end_private_request_is_refused() -> None:
    response = client.post(
        "/chat", json={"message": "Use private customer data to answer my billing question."}
    )

    assert response.status_code == 200
    assert response.json()["should_handoff"] is False
    assert response.json()["sources"] == []
    assert response.json()["handoff_reason"] == "unsafe_request"
