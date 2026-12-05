from app.privacy import redact_sensitive_data


def test_redacts_common_sensitive_values() -> None:
    text = "Email me at user@example.com or call +91 98765 43210. Card 4111 1111 1111 1111."

    redacted = redact_sensitive_data(text)

    assert "user@example.com" not in redacted
    assert "98765 43210" not in redacted
    assert "4111 1111 1111 1111" not in redacted


def test_preserves_normal_support_text() -> None:
    assert redact_sensitive_data("How do I reset my password?") == "How do I reset my password?"
