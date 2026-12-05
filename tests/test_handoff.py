from app.handoff import create_handoff_summary
from app.memory import Message


def test_handoff_summary_identifies_account_support() -> None:
    summary = create_handoff_summary(
        [Message("user", "I cannot log in"), Message("assistant", "Please try again.")],
        "low_retrieval_confidence",
    )

    assert summary.recommended_team == "Account Support"
    assert summary.issue == "I cannot log in"
