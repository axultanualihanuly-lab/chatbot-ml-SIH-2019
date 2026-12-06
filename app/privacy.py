"""PII detection and masking (Step 3)."""
import re

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
# +123456789, 8 (999) 123-45-67, 555-123-4567 ... (at least 8 digits in total)
PHONE_RE = re.compile(r"(?<![\w.])\+?\d[\d\s\-().]{6,}\d(?!\w)")


def detect_pii(text: str) -> dict:
    """Return counts of detected PII types."""
    emails = EMAIL_RE.findall(text)
    masked_emails = EMAIL_RE.sub(" ", text)
    phones = [p for p in PHONE_RE.findall(masked_emails) if sum(c.isdigit() for c in p) >= 8]
    return {"EMAIL": len(emails), "PHONE": len(phones)}


def mask_pii(text: str):
    """Mask emails and phone numbers. Returns (masked_text, detected_dict)."""
    detected = detect_pii(text)
    masked = EMAIL_RE.sub("[EMAIL]", text)

    def _phone(m):
        return "[PHONE]" if sum(c.isdigit() for c in m.group()) >= 8 else m.group()

    masked = PHONE_RE.sub(_phone, masked)
    return masked, detected
