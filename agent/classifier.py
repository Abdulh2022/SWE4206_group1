"""English intent rules. Scores are fixed routing signals, not probabilities."""

import re
from dataclasses import dataclass

INTENTS = ("enquiry", "complaint", "report", "request")


@dataclass(frozen=True)
class Classification:
    intent: str
    confidence: float


def normalise(text: str) -> str:
    return " ".join(
        re.findall(r"[a-z0-9]+", text.casefold().replace("’", "").replace("'", ""))
    )


COMPLAINT = re.compile(
    r"\b(complain|complaint|unhappy|terrible|awful|rude|disrespectful|"
    r"unprofessional|disappointed|unacceptable|overcharged|insulted|"
    r"(?:charged|debited|paid|billed)\b.*\b(?:twice|again|two times)|"
    r"(?:duplicate|wrong|double|extra) (?:charge|charged|payment|billing)|"
    r"twice charged)\b"
)
REPORT = re.compile(
    r"\b(report|outage|offline|bug|broken|error|crash(?:es|ed|ing)?|"
    r"(?:server|site|system|service|website|app) (?:is )?down|"
    r"(?:not|isnt|wont|doesnt) (?:work|working|load|loading|respond|responding)|"
    r"(?:cant|cannot|unable to) (?:log in|login|sign in|access|reset|pay)|"
    r"(?:payment|login|reset) failed)\b"
)
ACTION = re.compile(
    r"(?:^|\b(?:please|can you|could you|would you|i want to|i need to|kindly|and) )"
    r"(?:cancel|reset|delete|change|update|close|refund|send|transfer|connect|"
    r"review|fix|remove|disable|activate|unlock|give me|help me)\b|"
    r"\b(?:human|representative|live agent|real person|speak to|talk to|"
    r"(?:want|need) (?:a |an |my )?(?:refund|agent|person|manager))\b"
)
QUESTION = re.compile(
    r"^(?:what|whats|how|when|where|why|which|who|can|could|do|does|is|are|"
    r"will|may|tell me|please explain)\b"
)


def classify(message: str) -> Classification:
    text = normalise(message)
    for intent, pattern in (
        ("complaint", COMPLAINT),
        ("report", REPORT),
        ("request", ACTION),
    ):
        if pattern.search(text):
            return Classification(intent, 0.95)
    if re.search(r"\brequest\b", text) and not re.match(
        r"how (do|can) i request\b", text
    ):
        return Classification("request", 0.90)
    if QUESTION.search(text):
        return Classification("enquiry", 0.85)
    if re.search(
        r"\b(opening hours|refund policy|payment methods|password reset|"
        r"cancellation policy|shipping time)\b",
        text,
    ):
        return Classification("enquiry", 0.70)
    return Classification("enquiry", 0.20)
