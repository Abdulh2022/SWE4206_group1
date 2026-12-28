import pytest

from agent.classifier import INTENTS, classify


@pytest.mark.parametrize("message,intent", [
    ("What are your opening hours?", "Enquiry"),
    ("I am very unhappy with your terrible service", "Complaint"),
    ("My server is not working", "Report"),
    ("Please cancel my subscription", "Request"),
])
def test_classify(message, intent):
    result = classify(message)
    assert result.intent == intent
    assert result.intent in INTENTS
    assert 0.55 <= result.confidence <= 1.0


def test_unclear_message_has_low_confidence():
    assert classify("asdf qwerty").confidence < 0.55
