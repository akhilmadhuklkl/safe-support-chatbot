from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Message:
    role: str
    content: str


@dataclass
class ConversationMemory:
    max_messages: int = 10
    _conversations: dict[str, list[Message]] = field(default_factory=dict)

    def add(self, conversation_id: str, role: str, content: str) -> None:
        messages = self._conversations.setdefault(conversation_id, [])
        messages.append(Message(role, content))
        del messages[: -self.max_messages]

    def get(self, conversation_id: str) -> list[Message]:
        return list(self._conversations.get(conversation_id, []))

    def clear(self, conversation_id: str) -> None:
        self._conversations.pop(conversation_id, None)
