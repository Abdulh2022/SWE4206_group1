import pytest

from agent.router import DEPARTMENTS, route


def test_low_confidence_escalates():
    decision = route("Complaint", 0.2, 0.1)
    assert decision.escalate is True
    assert decision.department in DEPARTMENTS


def test_confident_enquiry_is_answered():
    assert route("Enquiry", 0.9, 0.9).escalate is False


@pytest.mark.parametrize("intent,message,department", [
    ("Complaint", "You charged me twice", "Billing"),
    ("Report", "My server is not working", "Technical Support"),
    ("Complaint", "Your staff was rude", "Complaints"),
    ("Enquiry", "I want to speak to a person", "General"),
])
def test_departments(intent, message, department):
    decision = route(intent, 0.9, 0.9, message)
    assert decision.escalate
    assert decision.department == department
