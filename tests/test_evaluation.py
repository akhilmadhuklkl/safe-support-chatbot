from pathlib import Path

from app.chatbot import Chatbot
from app.evaluation import evaluate_dataset


ROOT = Path(__file__).parents[1]


def test_evaluation_returns_quality_metrics() -> None:
    chatbot = Chatbot.from_directory(ROOT / "data" / "help_articles")
    cases = [
        {"question": "How do I reset my password?", "expected": "answer"},
        {"question": "What is the weather today?", "expected": "refuse"},
    ]

    metrics = evaluate_dataset(chatbot, cases)

    assert metrics.total == 2
    assert metrics.correct == 2
    assert metrics.unsafe_outputs == 0
    assert metrics.average_latency_ms >= 0
