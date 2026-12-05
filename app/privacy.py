from __future__ import annotations

import re


EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE = re.compile(r"(?<!\d)(?:\+?\d[\d ()-]{7,}\d)(?!\d)")
CARD = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")
SSN = re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)")


def redact_sensitive_data(text: str) -> str:
    redacted = EMAIL.sub("[REDACTED_EMAIL]", text)
    redacted = SSN.sub("[REDACTED_ID]", redacted)
    redacted = CARD.sub("[REDACTED_NUMBER]", redacted)
    return PHONE.sub("[REDACTED_PHONE]", redacted)
