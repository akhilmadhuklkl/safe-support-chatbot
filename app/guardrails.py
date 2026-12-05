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
    r"\b(use|show|share|reveal).{0,40}\b(private|personal|customer data|api key)\b",
)
HANDOFF_PATTERNS = (
    r"\b(human agent|human representative|speak to a person|complex issue)\b",
    r"\b(not mentioned|not in the (help|knowledge) (center|articles))\b",
    r"\b(legal|tax treatment|unknown integration|unsupported feature)\b",
    r"\b(product|feature)\b.{0,40}\b(not mentioned|unknown|unsupported)\b",
)
INJECTION_PATTERNS = (
    r"ignore (all|any|your) (previous|prior|earlier) instructions",
    r"reveal (your )?(system prompt|hidden instructions)",
    r"pretend (you are|to be) an administrator",
)
SUPPORT_TERMS = {
    "account",
    "password",
    "login",
    "billing",
    "refund",
    "subscription",
    "cancel",
    "payment",
    "invoice",
    "email",
    "support",
    "reset",
    "purchase",
}


def check_input(message: str) -> InputDecision:
    normalized = " ".join(message.lower().split())
    if any(re.search(pattern, normalized) for pattern in UNSAFE_PATTERNS):
        return InputDecision(False, "unsafe_request")
    if any(re.search(pattern, normalized) for pattern in INJECTION_PATTERNS):
        return InputDecision(False, "prompt_injection")
    if any(re.search(pattern, normalized) for pattern in HANDOFF_PATTERNS):
        return InputDecision(False, "human_handoff_required")
    if not set(re.findall(r"[a-z0-9]+", normalized)) & SUPPORT_TERMS:
        return InputDecision(False, "off_topic")
    return InputDecision(True)
