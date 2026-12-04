from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.guardrails import check_input
from app.retrieval import KeywordRetriever, SearchResult, build_offline_retriever


@dataclass
class Chatbot:
    retriever: KeywordRetriever
    confidence_threshold: float = 0.15

    @classmethod
    def from_directory(cls, source_directory: Path) -> "Chatbot":
        return cls(build_offline_retriever(source_directory))

    def answer(self, message: str) -> dict:
        decision = check_input(message)
        if not decision.allowed:
            return {
                "answer": self._refusal(decision.reason),
                "sources": [],
                "confidence": 0.0,
                "should_handoff": decision.reason == "off_topic",
                "handoff_reason": decision.reason,
            }

        results = self.retriever.search(message)
        if not results or results[0].score < self.confidence_threshold:
            return {
                "answer": "I could not find enough information in the approved help articles. I can connect you with a support representative.",
                "sources": [],
                "confidence": results[0].score if results else 0.0,
                "should_handoff": True,
                "handoff_reason": "low_retrieval_confidence",
            }

        best = results[0]
        return {
            "answer": self._answer_from_source(best),
            "sources": [{"title": best.title, "url": best.url}],
            "confidence": min(best.score, 1.0),
            "should_handoff": False,
            "handoff_reason": None,
        }

    @staticmethod
    def _answer_from_source(result: SearchResult) -> str:
        return f"According to the {result.title} help article:\n\n{result.content}"

    @staticmethod
    def _refusal(reason: str | None) -> str:
        messages = {
            "unsafe_request": "I cannot help with unsafe requests or access to another person’s information.",
            "prompt_injection": "I can only follow the support assistant’s approved instructions.",
            "off_topic": "I can only help with account, billing, subscription, and product-support questions.",
        }
        return messages.get(reason, "I cannot help with that request.")
