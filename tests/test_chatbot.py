from pathlib import Path

from app.chatbot import Chatbot


CHATBOT = Chatbot.from_directory(Path(__file__).parents[1] / "data" / "help_articles")


def test_answers_supported_question_with_source() -> None:
    result = CHATBOT.answer("How do I reset my password?")

    assert result["should_handoff"] is False
    assert result["sources"][0]["title"] == "Password Reset"
    assert "Forgot password" in result["answer"]


def test_hands_off_when_retrieval_is_weak() -> None:
    result = CHATBOT.answer("Can I use the service on a spaceship?")

    assert result["should_handoff"] is True
    assert result["handoff_reason"] == "off_topic"


def test_generated_response_is_source_grounded() -> None:
    result = CHATBOT.answer("How do I cancel my subscription?")

    assert result["should_handoff"] is False
    assert "Refunds and Cancellations" in result["answer"]
