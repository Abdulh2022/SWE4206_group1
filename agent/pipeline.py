"""Connects the classifier, retriever, router and model for one message.

This module never saves tickets. The API opens one when "escalate" is True.
"""

import logging
import re

from agent.classifier import classify
from agent.qwen_wrapper import ModelUnavailable, generate_answer
from agent.retriever import retrieve
from agent.router import DEPARTMENTS, GENERAL, route

logger = logging.getLogger(__name__)

NEEDS_HUMAN = "NEEDS_HUMAN"
MIN_WORD_OVERLAP = 0.5

NUMBER_WORDS = {
    word: str(number)
    for number, word in enumerate(
        "one two three four five six seven eight nine ten eleven twelve".split(),
        start=1,
    )
}
UNIT = r"(am|pm|%|percent|minutes?|hours?|days?|weeks?|months?|years?)"
FACT = re.compile(
    r"([₦$€£]|\bngn )?\s*(\d+(?:\.\d+)?)"
    r"(?:[\s-]*(?:business |working |calendar )?" + UNIT + r"(?![a-z]))?"
)
DAY = re.compile(
    r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday"
    r"|weekdays?|weekends?|noon|midnight|daily)\b"
)
NEGATION = re.compile(r"\b(not|no|never|cannot|non|without)\b|n't\b")
FILLER = set(
    "a an the and or of to in on at by for from with is are be can will you your "
    "we our us it its this that they them please within between until".split()
)


def _normalise(text):
    text = text.lower().replace("\u2019", "'")
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)  # 5,000 -> 5000
    text = re.sub(r"\b([ap])\.\s?m\b\.?", r"\1m", text)  # a.m. -> am
    text = re.sub(r"(?<=\d):00\b", "", text)  # 8:00 -> 8
    text = re.sub(r"(?<=\d):(?=\d\d)", ".", text)  # 8:30 -> 8.30
    # Only convert "two days", so "one of our staff" is not read as a number.
    return re.sub(
        r"\b(" + "|".join(NUMBER_WORDS) + r")(?=[\s-]+(?:business |working |calendar )?"
        + UNIT + r"\b)",
        lambda match: NUMBER_WORDS[match.group(1)],
        text,
    )


def _facts(text):
    """Return the amounts, times, periods and days stated in the text."""
    facts = set()
    for currency, number, unit in FACT.findall(text):
        unit = {"percent": "%"}.get(unit, unit.rstrip("s"))
        currency = {"ngn": "₦"}.get(currency.strip(), currency.strip())
        facts.add((currency, number, unit))
    return facts | {day.rstrip("s") for day in DAY.findall(text)}


def _words(text):
    """Return the first five letters of each meaningful word."""
    words = re.findall(r"[a-z]+", text)
    return {word[:5] for word in words if word not in FILLER}


def is_supported(answer, context):
    """Check an answer against the approved text it should be based on.

    Every figure and day must appear in the context, both texts must agree on
    whether something is negative, and half the words must be shared. This is
    a simple rule check: when unsure it says no, and staff take over.
    """
    answer, context = _normalise(answer), _normalise(context)
    if not _facts(answer) <= _facts(context):
        return False
    if bool(NEGATION.search(answer)) != bool(NEGATION.search(context)):
        return False
    words = _words(answer)
    if not words:
        return bool(_facts(answer))
    return len(words & _words(context)) / len(words) >= MIN_WORD_OVERLAP


def _field(result, name):
    """Read a retrieval field from either a dictionary or an object."""
    return result[name] if isinstance(result, dict) else getattr(result, name)


def _ask_model(message, context):
    """Return (answer, None), or (None, reason) if it cannot be trusted."""
    try:
        answer = (generate_answer(message, context) or "").strip()
    except ModelUnavailable:
        return None, "model_unavailable"
    if not answer:
        return None, "blank_answer"
    if NEEDS_HUMAN in answer:
        return None, "model_needs_human"
    if not is_supported(answer, context):
        return None, "unsupported_answer"
    return answer, None


def handle_message(message):
    """Answer a customer message or hand it to staff.

    Returns a dictionary with reply, category, department and escalate.
    """
    classification = classify(message)
    retrieval = retrieve(message)
    found = _field(retrieval, "found")
    score = _field(retrieval, "score") if found else 0

    decision = route(classification.intent, classification.confidence, score, message)
    department, reason = decision.department, decision.reason
    answer = None

    if not decision.escalate:
        # The message named no department, so use the one on the FAQ entry.
        entry_department = _field(retrieval, "department")
        if department == GENERAL and entry_department in DEPARTMENTS:
            department = entry_department
        answer, failure = _ask_model(message, _field(retrieval, "context"))
        reason = failure or reason

    # The message itself is left out because it may hold personal details.
    logger.info("department=%s reason=%s", department, reason)
    return {
        # Do not mention a ticket here: the API has not saved one yet.
        "reply": answer or f"This needs a member of our {department} team.",
        "category": classification.intent,
        "department": department,
        "escalate": answer is None,
    }
