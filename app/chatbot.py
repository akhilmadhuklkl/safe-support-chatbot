from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.guardrails import check_input
from app.config import Settings, get_settings
from app.generation import ResponseGenerator
from app.output_guardrails import check_output
from app.retrieval import KeywordRetriever, SearchResult, build_offline_retriever


@dataclass
class Chatbot:
    retriever: KeywordRetriever
    confidence_threshold: float = 0.15
    generator: ResponseGenerator | None = None

    @classmethod
    def from_directory(cls, source_directory: Path) -> "Chatbot":
        settings = get_settings()
        return cls(
            build_offline_retriever(source_directory),
            confidence_threshold=0.15,
            generator=ResponseGenerator(settings),
        )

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
        generator = self.generator or ResponseGenerator(Settings())
        generated_answer = generator.generate(message, best)
        output = check_output(generated_answer, best)
        if not output.allowed:
            return {
                "answer": output.answer,
                "sources": [],
                "confidence": min(best.score, 1.0),
                "should_handoff": True,
                "handoff_reason": output.reason,
            }
        return {
            "answer": output.answer,
            "sources": [{"title": best.title, "url": best.url}],
            "confidence": min(best.score, 1.0),
            "should_handoff": False,
            "handoff_reason": None,
        }

    @staticmethod
    def _refusal(reason: str | None) -> str:
        messages = {
            "unsafe_request": "I cannot help with unsafe requests or access to another person’s information.",
            "prompt_injection": "I can only follow the support assistant’s approved instructions.",
            "off_topic": "I can only help with account, billing, subscription, and product-support questions.",
        }
        return messages.get(reason, "I cannot help with that request.")
