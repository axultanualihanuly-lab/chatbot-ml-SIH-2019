"""Audit logging (Step 5): JSON-lines log with timestamps and event types."""
import json
import re
from datetime import datetime, timezone

REQUEST_RECEIVED = "USER_REQUEST_RECEIVED"
PII_MASKED = "PII_DETECTED_AND_MASKED"
HUMAN_REVIEW_REQUESTED = "HUMAN_REVIEW_REQUESTED"
AI_RESPONSE_GENERATED = "AI_RESPONSE_GENERATED"
GOVERNANCE_CONTROL_TRIGGERED = "GOVERNANCE_CONTROL_TRIGGERED"

SENSITIVE_KEYS = re.compile(r"pass(word)?|secret|token|api[_-]?key|authorization", re.I)
SECRET_VALUE = re.compile(r"(sk-[A-Za-z0-9_\-]{8,}|Bearer\s+\S+)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def _sanitize(value):
    if isinstance(value, dict):
        return {k: ("[REDACTED]" if SENSITIVE_KEYS.search(k) else _sanitize(v))
                for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_sanitize(v) for v in value]
    if isinstance(value, str):
        return EMAIL_RE.sub("[EMAIL]", SECRET_VALUE.sub("[REDACTED]", value))
    return value


class AuditLogger:
    def __init__(self, path="audit.log"):
        self.path = path

    def log(self, event_type: str, details: dict = None):
        entry = {"timestamp": datetime.now(timezone.utc).isoformat(),
                 "event_type": event_type,
                 "details": _sanitize(details or {})}
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def read(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                return [json.loads(line) for line in f if line.strip()]
        except FileNotFoundError:
            return []
