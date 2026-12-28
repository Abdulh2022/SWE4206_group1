from typing import get_args

import pytest

from agent.router import DEPARTMENTS, route
from backend.schemas import Department


def test_router_departments_match_ticket_departments():
    assert set(DEPARTMENTS) == set(get_args(Department))


@pytest.mark.parametrize(
    "confidence,score,reason",
    [
        (0.54, 0.90, "unclear_intent"),
        (0.90, 0.59, "weak_retrieval"),
        (0.90, 0.00, "missing_knowledge"),
    ],
)
def test_unsupported_enquiry_escalates(confidence, score, reason):
    decision = route("enquiry", confidence, score)
    assert decision.escalate is True
    assert decision.department == "General Support"
    assert decision.reason == reason


@pytest.mark.parametrize("confidence,score", [(0.90, 0.90), (0.55, 0.60)])
def test_confident_enquiry_is_answered(confidence, score):
    decision = route("enquiry", confidence, score)
    assert decision.escalate is False
    assert decision.reason == "supported_enquiry"


@pytest.mark.parametrize(
    "intent,message,department,reason",
    [
        ("complaint", "You charged me twice", "Billing", "complaint_needs_staff"),
        (
            "report",
            "My server is not working",
            "Technical Support",
            "report_needs_staff",
        ),
        ("complaint", "Your staff was rude", "Complaints", "complaint_needs_staff"),
        (
            "request",
            "Please cancel my subscription",
            "General Support",
            "request_needs_staff",
        ),
        # An explicit handoff overrides even an otherwise answerable enquiry.
        (
            "enquiry",
            "I want to speak to a person",
            "General Support",
            "human_requested",
        ),
    ],
)
def test_departments(intent, message, department, reason):
    decision = route(intent, 0.9, 0.9, message)
    assert decision.escalate is True
    assert decision.department == department
    assert decision.reason == reason
