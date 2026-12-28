from typing import get_args

import pytest

from agent.classifier import INTENTS, classify
from backend.schemas import Category


def test_classifier_intents_match_ticket_categories():
    assert set(INTENTS) == set(get_args(Category))


@pytest.mark.parametrize(
    "message,intent",
    [
        ("What are your opening hours?", "enquiry"),
        ("I am very unhappy with your terrible service", "complaint"),
        ("My server is not working", "report"),
        ("Please cancel my subscription", "request"),
    ],
)
def test_classify(message, intent):
    result = classify(message)
    assert result.intent == intent
    assert result.intent in INTENTS
    assert 0.55 <= result.confidence <= 1.0


def test_unclear_message_has_low_confidence():
    assert classify("asdf qwerty").confidence < 0.55
