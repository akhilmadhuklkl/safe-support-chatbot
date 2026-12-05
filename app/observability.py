from __future__ import annotations

import json
import logging
import time
from collections import Counter
from dataclasses import dataclass, field
from uuid import uuid4


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "level": record.levelname,
            "event": getattr(record, "event", record.getMessage()),
        }
        details = getattr(record, "details", {})
        payload.update(details)
        return json.dumps(payload, separators=(",", ":"))


def configure_logging() -> logging.Logger:
    logger = logging.getLogger("safe_support_chatbot")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


def new_request_id() -> str:
    return uuid4().hex[:12]


@dataclass
class Metrics:
    counters: Counter[str] = field(default_factory=Counter)
    total_latency_ms: float = 0.0

    def record_chat(self, result: dict, latency_ms: float) -> None:
        self.counters["chat_requests"] += 1
        self.total_latency_ms += latency_ms
        if result.get("should_handoff"):
            self.counters["handoffs"] += 1
        if result.get("handoff_reason") in {"unsafe_request", "prompt_injection"}:
            self.counters["blocked_requests"] += 1
        if result.get("sources"):
            self.counters["retrieval_answers"] += 1

    def snapshot(self) -> dict[str, float | int]:
        requests = self.counters["chat_requests"]
        return {
            **dict(self.counters),
            "average_latency_ms": round(self.total_latency_ms / requests, 2) if requests else 0.0,
        }
