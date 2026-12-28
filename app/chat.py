"""Per-session chat behavior. No Gradio import is needed for CI."""

from dataclasses import dataclass, field

from app import api_client


@dataclass
class Conversation:
    history: list[dict] = field(default_factory=list)
    latest: str = ""
    department: str = "General Support"
    ticket_id: int | None = None
    pending: bool = False
    uncertain: bool = False
    banner: str = "Ready for your question. Use fictional details only."

    def ticket_banner(self):
        return f"Ticket #{self.ticket_id} · {self.department} · Sent to staff"


def submit(session, draft, manual=False):
    """Yield text for the composer as the session moves through one request."""
    if session.pending:
        return
    text = (draft or "").strip()
    if manual and not text:
        text = session.latest
    if not text or len(text) > 2000:
        session.banner = "Describe your issue in 1–2,000 characters."
        yield draft
        return

    same_message = text == session.latest
    if same_message and session.uncertain:
        session.banner = (
            "Submission unconfirmed. Check with staff before sending it again."
        )
        yield draft
        return
    if same_message and session.ticket_id:
        session.banner = session.ticket_banner()
        yield ""
        return

    # A manual request after an FAQ reuses the question and its department.
    reuse = manual and same_message
    if not reuse:
        session.department = "General Support"
        session.ticket_id = None
        session.uncertain = False
        session.latest = text
        session.history.append({"role": "user", "content": text})
    session.pending = True
    session.banner = "Saving your request…" if manual else "Checking your message…"
    try:
        yield ""
        if manual:
            ticket = api_client.create_ticket(text, department=session.department)
            session.ticket_id = ticket["id"]
            reply = "Your message was sent to staff for review."
        else:
            result = api_client.send_chat(text)
            session.department = result["department"]
            session.ticket_id = result["ticket_id"]
            reply = result["reply"]
        if session.ticket_id:
            reply += f" Ticket #{session.ticket_id} ({session.department})."
        session.history.append({"role": "assistant", "content": reply})
        session.banner = (
            session.ticket_banner()
            if session.ticket_id
            else "Answered by the support assistant."
        )
        draft = ""
    except api_client.ServiceError as exc:
        session.uncertain = isinstance(exc, api_client.Unconfirmed)
        session.banner = str(exc)
        if session.uncertain:
            session.banner += (
                " Submission unconfirmed. Check with staff before resending."
            )
        elif not reuse:
            session.history.pop()
            session.latest = ""
        draft = text
    finally:
        session.pending = False
    yield draft
