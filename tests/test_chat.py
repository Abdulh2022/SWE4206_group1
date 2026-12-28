"""Run these tests without Gradio, network access or model weights."""

from unittest.mock import Mock

import httpx
import pytest

from app import api_client as api
from app.chat import Conversation, submit


@pytest.fixture
def service(monkeypatch):
    def reply(status, data):
        return httpx.Response(
            status, json=data, request=httpx.Request("POST", "http://test")
        )

    request = Mock()
    request.respond = lambda status, data: setattr(
        request, "return_value", reply(status, data)
    )
    monkeypatch.setattr(httpx, "request", request)
    return request


def ticket(**changes):
    return dict(
        dict(
            id=8,
            message="Help",
            category="request",
            department="General Support",
            status="open",
            created_at="2026-12-28T12:00:00+00:00",
        ),
        **changes,
    )


def chat(**changes):
    return dict(
        dict(
            reply="See our refund policy.",
            category="enquiry",
            department="Billing",
            escalate=False,
            ticket_id=None,
        ),
        **changes,
    )


def test_faq_then_manual(service):
    session = Conversation()
    service.respond(200, chat())
    action = submit(session, "  What is your refund policy?  ")
    assert next(action) == ""
    assert session.pending and not service.called
    assert list(submit(session, "", manual=True)) == []
    list(action)
    assert not session.pending and session.ticket_id is None
    assert service.call_args.args == ("POST", api.BASE_URL + "/chat")
    assert service.call_args.kwargs["json"] == {
        "message": "What is your refund policy?"
    }
    assert len(session.history) == 2
    service.respond(201, ticket(message=session.latest, department="Billing"))
    list(submit(session, "", manual=True))
    assert service.call_args.args == ("POST", api.BASE_URL + "/tickets")
    assert service.call_args.kwargs["json"] == dict(
        message=session.latest, category="request", department="Billing"
    )
    assert session.ticket_id == 8
    assert "Ticket #8" in session.banner and "Billing" in session.banner
    list(submit(session, "", manual=True))
    assert service.call_count == 2
    assert len(session.history) == 3


def test_automatic_handoff_never_creates_manual_duplicate(service):
    service.respond(
        200,
        chat(escalate=True, ticket_id=12, category="complaint", reply="Needs staff."),
    )
    session = Conversation()
    list(submit(session, "You charged me twice"))
    list(submit(session, "", manual=True))
    assert session.ticket_id == 12 and service.call_count == 1
    assert "Ticket #12" in session.history[-1]["content"]
    assert Conversation().history == []
    service.respond(201, ticket())
    list(submit(session, "Help", manual=True))
    assert session.ticket_id == 8 and service.call_count == 2


@pytest.mark.parametrize("text", ["", "   ", "x" * 2001])
@pytest.mark.parametrize("manual", [False, True])
def test_message_validation(service, text, manual):
    session = Conversation()
    list(submit(session, text, manual))
    assert not service.called and not session.history and not session.pending


@pytest.mark.parametrize(
    "response",
    [
        chat(escalate=True),
        chat(ticket_id=12),
        chat(escalate=True, ticket_id=True),
        chat(escalate=True, ticket_id=-2),
        chat(reply=" "),
        {},
        None,
    ],
)
def test_invalid_confirmation(service, response):
    service.respond(200, response)
    session = Conversation()
    list(submit(session, "Help"))
    assert (
        session.uncertain and not session.ticket_id and "Ticket #" not in session.banner
    )


@pytest.mark.parametrize("manual", [False, True])
def test_timeout_no_automatic_retry(service, manual):
    service.side_effect = httpx.ReadTimeout("slow")
    session = Conversation()
    list(submit(session, "Help", manual))
    assert not session.pending and session.uncertain
    assert "timed out" in session.banner
    list(submit(session, "Help", manual))
    list(submit(session, "", True))
    assert service.call_count == 1 and not session.ticket_id


def test_storage_error(service):
    service.respond(503, {"detail": "private"})
    session = Conversation()
    assert list(submit(session, "Help", True))[-1] == "Help"
    assert session.history == [] and not session.ticket_id
    assert "unavailable" in session.banner and "private" not in session.banner


def test_offline(service):
    service.side_effect = httpx.ConnectError("offline")
    session = Conversation()
    assert list(submit(session, "Help"))[-1] == "Help"
    assert not session.history and "Cannot reach" in session.banner


def test_ticket_client(service):
    service.respond(200, [ticket()])
    assert api.get_tickets() == [ticket()]
    assert service.call_args.kwargs["params"] == {}
    api.get_tickets("open")
    assert service.call_args.kwargs["params"] == {"status": "open"}
    service.respond(200, ticket())
    assert api.get_ticket(8)["message"] == "Help"
    with pytest.raises(api.Unconfirmed):
        api.update_ticket(8, "resolved")
    service.respond(200, ticket(status="resolved"))
    assert api.update_ticket(8, "resolved")["status"] == "resolved"
    assert service.call_args.args == ("PATCH", api.BASE_URL + "/tickets/8")
    assert service.call_args.kwargs["json"] == {"status": "resolved"}


def test_ambiguous_manual_save_is_not_confirmed(service):
    service.respond(201, ticket(message="An unrelated message"))
    session = Conversation()
    list(submit(session, "Help", manual=True))
    assert session.uncertain and session.ticket_id is None
    list(submit(session, "Help", manual=True))
    assert service.call_count == 1
