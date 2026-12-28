import json

import pytest

from agent.classifier import classify, INTENTS
from agent import retriever


@pytest.mark.parametrize(
    "message,expected",
    [
        ("How do I cancel?", "enquiry"),
        ("How can I request a refund?", "enquiry"),
        ("What are your opening hours?", "enquiry"),
        ("Please cancel my subscription", "request"),
        ("Could you reset my password?", "request"),
        ("I want to speak to a human", "request"),
        ("I need a refund", "request"),
        ("Why was I charged twice?", "complaint"),
        ("Your staff was rude about my refund", "complaint"),
        ("I am very unhappy with your terrible service", "complaint"),
        ("My server is not working", "report"),
        ("I can’t log in", "report"),
        ("The checkout page crashes whenever I apply a promo code.", "report"),
    ],
)
def test_intents(message, expected):
    result = classify(message)
    assert result.intent == expected and result.intent in INTENTS
    assert 0.55 <= result.confidence <= 1


@pytest.mark.parametrize(
    "message", ["asdf qwerty", "", "the", "reportingbugs", "unopened"]
)
def test_unclear(message):
    assert classify(message).confidence < 0.55


@pytest.mark.parametrize(
    "text,entry",
    [
        ("WHAT are your   opening-hours?", "KB001"),
        ("What methods of payment do you accept?", "KB002"),
        ("How do I reset my password?", "KB003"),
        ("What is your refund policy?", "KB004"),
        ("How do I cancel?", "KB005"),
        ("How long does standard shipping take?", "KB006"),
    ],
)
def test_retrieval(text, entry):
    hit = retriever.retrieve(text)
    assert hit.found and hit.entry_id == entry
    assert hit.context and hit.score >= 0.60
    assert hit.department in retriever.DEPARTMENTS


@pytest.mark.parametrize(
    "text",
    [
        "",
        "the my",
        "refund",
        "opning ours",
        "What is corporate pricing?",
        "What are your opening hours and refund policy?",
        "payment methods and password reset",
    ],
)
def test_miss(text):
    assert retriever.retrieve(text) == retriever.Retrieval(
        False, 0, None, "", "General Support"
    )


@pytest.mark.parametrize("content", [None, "[]", "{", "{}", "[{}]", "[null]"])
def test_unavailable_kb(tmp_path, monkeypatch, content):
    path = tmp_path / "faq.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    monkeypatch.setattr(retriever, "KB_PATH", path)
    assert not retriever.retrieve("opening hours").found


def test_duplicate_ids(tmp_path):
    row = json.loads(retriever.KB_PATH.read_text(encoding="utf-8"))[0]
    path = tmp_path / "faq.json"
    path.write_text(json.dumps([row, row]), encoding="utf-8")
    with pytest.raises(ValueError):
        retriever.load_entries(path)
