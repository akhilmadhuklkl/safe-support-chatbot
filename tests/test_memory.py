from app.memory import ConversationMemory


def test_memory_keeps_only_recent_messages() -> None:
    memory = ConversationMemory(max_messages=2)
    memory.add("abc", "user", "first")
    memory.add("abc", "assistant", "second")
    memory.add("abc", "user", "third")

    assert [message.content for message in memory.get("abc")] == ["second", "third"]
