"""Decides which department a message belongs to and if staff must handle it."""

import re
from dataclasses import dataclass

BILLING = "Billing"
TECHNICAL = "Technical Support"
COMPLAINTS = "Complaints"
GENERAL = "General Support"
DEPARTMENTS = (BILLING, TECHNICAL, COMPLAINTS, GENERAL)

INTENT_CUTOFF = 0.55
RETRIEVAL_CUTOFF = 0.60

# Clear descriptions of a problem. These are checked before the topic words,
# so "Your staff was rude about my refund" goes to Complaints, not Billing.
PROBLEM_PATTERNS = (
    (BILLING, r"\b(charged|billed|debited|paid)\b.*\b(twice|two times|again)\b"),
    (BILLING, r"\b(double|duplicate|wrong|extra) (charge|charged|payment|billing)\b"),
    (BILLING, r"\b(twice|double) (charged|billed|debited)\b|\bovercharged?\b"),
    (TECHNICAL, r"\b(server|website|site|app|system|service)\b.*"
                r"\b(down|outage|offline|crash\w*|not working|not loading)\b"),
    (TECHNICAL, r"\boutage\b|\berror (message|code)\b"),
    (TECHNICAL, r"\b(cannot|can't|unable to) (log ?in|sign in)\b"),
    (COMPLAINTS, r"\b(rude|disrespectful|insulted|unprofessional)\b"),
)

# Single topic words. They only show what the message is about.
TOPIC_PATTERNS = (
    (BILLING, r"\b(refunds?|invoices?|billing|payments?|receipts?|charged?)\b"),
    (TECHNICAL, r"\b(passwords?|log ?in|servers?|website|app|bugs?|crash\w*"
                r"|errors?|not working)\b"),
    (COMPLAINTS, r"\b(complaints?|complain|unhappy|terrible|awful)\b"),
)

HUMAN_REQUEST = re.compile(
    r"\b(speak|talk|chat|connect me|transfer me|put me through)\b.*"
    r"\b(person|human|someone|somebody|agent|representative|staff|manager)\b"
    r"|\b(real|live|actual) (person|human|agent)\b"
    r"|\bhuman (agent|being|support|help)\b"
    r"|\b(need|want|get me|give me) an? (human|person|agent|representative)\b"
)


@dataclass(frozen=True)
class RouteDecision:
    department: str
    escalate: bool
    reason: str  # for tests and logs, never shown to the customer


def _normalise(message):
    return " ".join(message.lower().replace("\u2019", "'").split())


def find_department(message):
    """Return the best department, or General Support when nothing matches."""
    text = _normalise(message)
    for department, pattern in PROBLEM_PATTERNS + TOPIC_PATTERNS:
        if re.search(pattern, text):
            return department
    return GENERAL


def _escalation_reason(intent, confidence, retrieval_score, message):
    """Return why staff are needed, or None if the message can be answered."""
    if HUMAN_REQUEST.search(_normalise(message)):
        return "human_requested"
    if intent in ("complaint", "report", "request"):
        return f"{intent}_needs_staff"
    # "not >=" also catches NaN, which would slip past a plain "<".
    if intent != "enquiry" or not confidence >= INTENT_CUTOFF:
        return "unclear_intent"
    if not retrieval_score > 0:
        return "missing_knowledge"
    if not retrieval_score >= RETRIEVAL_CUTOFF:
        return "weak_retrieval"
    return None


def route(intent, confidence, retrieval_score, message=""):
    """Choose a department and decide whether to escalate.

    Only a confident enquiry with a strong knowledge match is answered.
    """
    reason = _escalation_reason(intent, confidence, retrieval_score, message)
    return RouteDecision(
        department=find_department(message),
        escalate=reason is not None,
        reason=reason or "supported_enquiry",
    )
