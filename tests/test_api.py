from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_check() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_is_safe_before_knowledge_base_is_ready() -> None:
    response = client.post("/chat", json={"message": "How do I reset my password?"})

    assert response.status_code == 200
    assert response.json()["should_handoff"] is True
    assert response.json()["confidence"] == 0.0
