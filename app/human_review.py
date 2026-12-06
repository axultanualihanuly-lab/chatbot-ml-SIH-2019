"""Human oversight (Step 4): simulated human review workflow."""
import re
import uuid

PENDING_REVIEW = "PENDING_REVIEW"
NOT_REQUIRED = "NOT_REQUIRED"

REVIEW_RULES = {
    "financial_decision": r"\b(loan|credit limit|mortgage|approve (the )?(credit|payment|refund)|кредит|ипотек)\w*",
    "legal_decision": r"\b(lawsuit|sue|legal action|contract termination|суд|иск)\w*",
    "employment_decision": r"\b(fire|hire|dismiss|terminate (the )?employee|уволит|нанять)\w*",
    "medical_decision": r"\b(diagnos|prescri|medical advice|диагноз)\w*",
    "account_blocking": r"\b(block|ban|close) (the |this )?(customer|account|user)\b",
}

REVIEW_MESSAGE = "This request requires human review."
_QUEUE = []  # simulated review queue


def check_review_required(text: str):
    """Return (required: bool, reasons: list[str])."""
    reasons = [name for name, pat in REVIEW_RULES.items()
               if re.search(pat, text, re.IGNORECASE)]
    return bool(reasons), reasons


def create_review_request(masked_text: str, reasons):
    item = {"review_id": str(uuid.uuid4()), "status": PENDING_REVIEW,
            "reasons": list(reasons), "request": masked_text}
    _QUEUE.append(item)
    return item


def get_review_queue():
    return list(_QUEUE)
