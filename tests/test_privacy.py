from app.privacy import mask_pii, detect_pii


def test_email_masked():
    out, d = mask_pii("Write to john@example.com please")
    assert "[EMAIL]" in out and "john@example.com" not in out and d["EMAIL"] == 1


def test_phone_masked():
    out, d = mask_pii("Call +123456789 now")
    assert "[PHONE]" in out and "123456789" not in out and d["PHONE"] == 1


def test_example_from_task():
    out, _ = mask_pii("My name is John. Contact me at john@example.com or +123456789.")
    assert out == "My name is John. Contact me at [EMAIL] or [PHONE]."


def test_formatted_phone():
    out, _ = mask_pii("Phone: 8 (999) 123-45-67")
    assert "[PHONE]" in out


def test_no_pii_unchanged():
    text = "Order number 12345 is late"
    assert mask_pii(text)[0] == text
    assert detect_pii(text) == {"EMAIL": 0, "PHONE": 0}


def test_pii_not_sent_to_ai():
    from app.assistant import handle_request
    from app.audit_logger import AuditLogger
    seen = []
    handle_request("Mail me: a@b.com", AuditLogger("/tmp/_t.log"), ai=lambda p: seen.append(p) or "ok")
    assert seen and "a@b.com" not in seen[0] and "[EMAIL]" in seen[0]
