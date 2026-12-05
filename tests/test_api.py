from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_check() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "safe-support-chatbot"}


def test_chat_returns_retrieved_support_answer() -> None:
    response = client.post("/chat", json={"message": "How do I reset my password?"})

    assert response.status_code == 200
    assert response.json()["request_id"]
    assert response.json()["should_handoff"] is False
    assert response.json()["sources"][0]["title"] == "Password Reset"


def test_metrics_endpoint_reports_chat_requests() -> None:
    response = client.get("/metrics")

    assert response.status_code == 200
    assert "chat_requests" in response.json()


def test_home_serves_interactive_chat_interface() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "Safe Support Chatbot" in response.text
    assert "fetch('/chat'" in response.text


def test_security_headers_are_present() -> None:
    response = client.get("/health")

    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"


def test_readiness_reports_knowledge_base() -> None:
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["articles"] >= 2


def test_validation_errors_use_safe_error_shape() -> None:
    response = client.post("/chat", json={"message": ""})

    assert response.status_code == 422
    assert response.json()["error"] == "invalid_request"
    assert response.json()["request_id"]
