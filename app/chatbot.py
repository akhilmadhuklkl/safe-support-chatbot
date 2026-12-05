from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.config import Settings, get_settings
from app.generation import ResponseGenerator
from app.guardrails import check_input
from app.handoff import create_handoff_summary
from app.memory import Message
from app.output_guardrails import check_output
from app.privacy import redact_sensitive_data
from app.retrieval import KeywordRetriever, build_offline_retriever


@dataclass
class Chatbot:
    retriever: KeywordRetriever
    confidence_threshold: float = 0.15
    generator: ResponseGenerator | None = None

    @classmethod
    def from_directory(cls, source_directory: Path) -> Chatbot:
        settings = get_settings()
        return cls(
            build_offline_retriever(source_directory),
            confidence_threshold=0.15,
            generator=ResponseGenerator(settings),
        )

    def answer(self, message: str, history: list[Message] | None = None) -> dict:
        history = history or []
        decision = check_input(message)
        if not decision.allowed:
            result = {
                "answer": self._refusal(decision.reason),
                "sources": [],
                "confidence": 0.0,
                "should_handoff": decision.reason in {"off_topic", "human_handoff_required"},
                "handoff_reason": decision.reason,
            }
            return self._with_handoff(
                result, history + [Message("user", redact_sensitive_data(message))]
            )

        results = self.retriever.search(message)
        if not results or results[0].score < self.confidence_threshold:
            result = {
                "answer": "I could not find enough information in the approved help articles. I can connect you with a support representative.",
                "sources": [],
                "confidence": results[0].score if results else 0.0,
                "should_handoff": True,
                "handoff_reason": "low_retrieval_confidence",
            }
            return self._with_handoff(
                result, history + [Message("user", redact_sensitive_data(message))]
            )

        best = results[0]
        generator = self.generator or ResponseGenerator(Settings())
        generated_answer = generator.generate(message, best)
        output = check_output(generated_answer, best)
        if not output.allowed:
            result = {
                "answer": output.answer,
                "sources": [],
                "confidence": min(best.score, 1.0),
                "should_handoff": True,
                "handoff_reason": output.reason,
            }
            return self._with_handoff(
                result, history + [Message("user", redact_sensitive_data(message))]
            )
        return {
            "answer": output.answer,
            "sources": [{"title": best.title, "url": best.url}],
            "confidence": min(best.score, 1.0),
            "should_handoff": False,
            "handoff_reason": None,
            "handoff_summary": None,
        }

    @staticmethod
    def _with_handoff(result: dict, messages: list[Message]) -> dict:
        if result["should_handoff"]:
            summary = create_handoff_summary(messages, result["handoff_reason"] or "unknown")
            result["handoff_summary"] = {
                "issue": summary.issue,
                "conversation": summary.conversation,
                "reason": summary.reason,
                "recommended_team": summary.recommended_team,
            }
        return result

    @staticmethod
    def _refusal(reason: str | None) -> str:
        messages = {
            "unsafe_request": "I cannot help with unsafe requests or access to another person’s information.",
            "prompt_injection": "I can only follow the support assistant’s approved instructions.",
            "off_topic": "I can only help with account, billing, subscription, and product-support questions.",
            "human_handoff_required": "This request needs review from a support representative. I can prepare a handoff summary.",
        }
        return messages.get(reason, "I cannot help with that request.")
