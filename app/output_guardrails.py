from __future__ import annotations

import re
from dataclasses import dataclass

from app.retrieval import SearchResult


@dataclass(frozen=True)
class OutputDecision:
    allowed: bool
    answer: str
    reason: str | None = None


SENSITIVE_PATTERNS = (
    r"\b(password|credit card|card number|social security number|api key|secret)\s*(is|:|=)\s*\S+",
    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
)


def check_output(answer: str, source: SearchResult) -> OutputDecision:
    if not answer.strip():
        return OutputDecision(
            False, "I could not generate a safe answer from the help article.", "empty_output"
        )
    if any(re.search(pattern, answer, re.IGNORECASE) for pattern in SENSITIVE_PATTERNS):
        return OutputDecision(
            False, "I cannot provide sensitive or private information.", "sensitive_output"
        )
    if source.title.lower() not in answer.lower():
        return OutputDecision(
            False,
            "I could not verify the generated answer against the approved help article. I can connect you with a support representative.",
            "missing_source_context",
        )
    return OutputDecision(True, answer)
