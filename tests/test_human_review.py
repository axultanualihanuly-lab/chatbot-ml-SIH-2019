from app.human_review import check_review_required, create_review_request, PENDING_REVIEW
from app.assistant import handle_request
from app.audit_logger import AuditLogger


def test_loan_requires_review():
    required, reasons = check_review_required("Should this customer receive a loan?")
    assert required and "financial_decision" in reasons


def test_normal_request_not_reviewed():
    assert check_review_required("How do I reset my password?")[0] is False


def test_review_status_pending():
    assert create_review_request("x", ["financial_decision"])["status"] == PENDING_REVIEW


def test_assistant_forwards_to_human(tmp_path):
    called = []
    res = handle_request("Should this customer receive a loan?",
                         AuditLogger(str(tmp_path / "a.log")), ai=lambda p: called.append(p))
    assert res["status"] == PENDING_REVIEW
    assert res["response"] == "This request requires human review."
    assert not called  # AI must not produce a decision
