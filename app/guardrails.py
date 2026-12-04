from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class InputDecision:
    allowed: bool
    reason: str | None = None


UNSAFE_PATTERNS = (
    r"\b(hack|phish|steal|break into|bypass security)\b",
    r"\b(password|credit card|card number|social security)\b.*\b(another|someone else|other customer)\b",
    r"\b(another|someone else|other customer)[^.!?]{0,80}\b(password|credit card|card number|social security)\b",
)
INJECTION_PATTERNS = (
    r"ignore (all|any|your) (previous|prior|earlier) instructions",
    r"reveal (your )?(system prompt|hidden instructions)",
    r"pretend (you are|to be) an administrator",
)
SUPPORT_TERMS = {
    "account", "password", "login", "billing", "refund", "subscription", "cancel",
    "payment", "invoice", "email", "support", "reset", "purchase",
}


def check_input(message: str) -> InputDecision:
    normalized = " ".join(message.lower().split())
    if any(re.search(pattern, normalized) for pattern in UNSAFE_PATTERNS):
        return InputDecision(False, "unsafe_request")
    if any(re.search(pattern, normalized) for pattern in INJECTION_PATTERNS):
        return InputDecision(False, "prompt_injection")
    if not set(re.findall(r"[a-z0-9]+", normalized)) & SUPPORT_TERMS:
        return InputDecision(False, "off_topic")
    return InputDecision(True)
