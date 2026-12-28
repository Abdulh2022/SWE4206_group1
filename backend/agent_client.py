"""The one place where the API talks to the AI and routing code."""


def handle_message(message):
    """Decide how to answer a customer message.

    TEMPORARY: sends every message to a human until the classifier, search,
    model and routing code are ready. Replace the body with a call to that
    code, and keep the same four keys in the result.
    """
    return {
        "reply": "Thank you. I am passing this to a member of our staff.",
        "category": "enquiry",
        "department": "General Support",
        "escalate": True,
    }
