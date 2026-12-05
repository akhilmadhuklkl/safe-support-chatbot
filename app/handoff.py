from __future__ import annotations

from dataclasses import dataclass

from app.memory import Message


@dataclass(frozen=True)
class HandoffSummary:
    issue: str
    conversation: str
    reason: str
    recommended_team: str


def create_handoff_summary(messages: list[Message], reason: str) -> HandoffSummary:
    user_messages = [message.content for message in messages if message.role == "user"]
    issue = user_messages[-1] if user_messages else "Customer issue was not captured."
    conversation = "\n".join(f"{message.role}: {message.content}" for message in messages[-6:])
    team = (
        "Account Support"
        if any(word in issue.lower() for word in ("password", "login", "log in", "account"))
        else "General Support"
    )
    return HandoffSummary(issue, conversation, reason, team)
