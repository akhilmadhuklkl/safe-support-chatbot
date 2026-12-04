from app.output_guardrails import check_output
from app.retrieval import SearchResult


SOURCE = SearchResult(
    content="Open Account Settings to cancel your subscription.",
    title="Subscription Guide",
    url="https://support.example.com/subscription",
    category="billing",
    section="Cancel",
    score=0.8,
)


def test_allows_source_grounded_answer() -> None:
    result = check_output("According to the Subscription Guide, open Account Settings.", SOURCE)

    assert result.allowed is True


def test_blocks_sensitive_output() -> None:
    result = check_output("According to the Subscription Guide, the password is secret.", SOURCE)

    assert result.allowed is False
    assert result.reason == "sensitive_output"


def test_blocks_answer_without_source_context() -> None:
    result = check_output("You can cancel at any time.", SOURCE)

    assert result.allowed is False
    assert result.reason == "missing_source_context"
