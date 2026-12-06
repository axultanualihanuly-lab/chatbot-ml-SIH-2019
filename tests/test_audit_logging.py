from app.assistant import handle_request
from app.audit_logger import AuditLogger


def events(path):
    return [e["event_type"] for e in AuditLogger(path).read()]


def test_normal_flow_events(tmp_path):
    p = str(tmp_path / "a.log")
    handle_request("Where is my order?", AuditLogger(p), ai=lambda t: "ok")
    ev = events(p)
    assert "USER_REQUEST_RECEIVED" in ev and "AI_RESPONSE_GENERATED" in ev


def test_pii_events(tmp_path):
    p = str(tmp_path / "a.log")
    handle_request("My email is john@example.com", AuditLogger(p), ai=lambda t: "ok")
    ev = events(p)
    assert "PII_DETECTED_AND_MASKED" in ev and "GOVERNANCE_CONTROL_TRIGGERED" in ev


def test_human_review_events(tmp_path):
    p = str(tmp_path / "a.log")
    handle_request("Should we approve this loan?", AuditLogger(p), ai=lambda t: "ok")
    ev = events(p)
    assert "HUMAN_REVIEW_REQUESTED" in ev and "GOVERNANCE_CONTROL_TRIGGERED" in ev
    assert "AI_RESPONSE_GENERATED" not in ev


def test_timestamp_and_type(tmp_path):
    p = str(tmp_path / "a.log")
    AuditLogger(p).log("TEST", {})
    e = AuditLogger(p).read()[0]
    assert e["timestamp"] and e["event_type"] == "TEST"


def test_no_secrets_or_raw_pii(tmp_path):
    p = str(tmp_path / "a.log")
    AuditLogger(p).log("TEST", {"password": "123", "api_key": "sk-abcdef123456",
                                "note": "mail john@example.com token Bearer abc.def"})
    raw = open(p).read()
    assert "123\"" not in raw and "sk-abcdef" not in raw
    assert "john@example.com" not in raw and "abc.def" not in raw
