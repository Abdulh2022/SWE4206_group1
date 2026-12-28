"""Tests for ticket storage and the API. No AI model is needed."""

import pytest
from fastapi.testclient import TestClient

from backend import agent_client
from backend.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Give every test its own empty database."""
    monkeypatch.setenv("TICKETS_DB", str(tmp_path / "test.db"))
    return TestClient(app)


def test_create_then_read_ticket(client):
    created = client.post(
        "/tickets",
        json={
            "message": "My card was charged twice",
            "category": "complaint",
            "department": "Billing",
        },
    )
    assert created.status_code == 201
    ticket = created.json()
    assert ticket["status"] == "open"
    assert client.get(f"/tickets/{ticket['id']}").json() == ticket


def test_update_and_filter_by_status(client):
    first = client.post("/tickets", json={"message": "First"}).json()
    second = client.post("/tickets", json={"message": "Second"}).json()
    client.patch(f"/tickets/{first['id']}", json={"status": "resolved"})
    open_tickets = client.get("/tickets", params={"status": "open"}).json()
    assert [t["id"] for t in open_tickets] == [second["id"]]


def test_missing_ticket_returns_404(client):
    assert client.get("/tickets/999").status_code == 404
    response = client.patch("/tickets/999", json={"status": "resolved"})
    assert response.status_code == 404


def test_bad_input_is_rejected(client):
    assert client.post("/tickets", json={"message": ""}).status_code == 422
    ticket = client.post("/tickets", json={"message": "Hello"}).json()
    response = client.patch(f"/tickets/{ticket['id']}", json={"status": "lost"})
    assert response.status_code == 422


def test_chat_opens_ticket_when_escalated(client, monkeypatch):
    result = {
        "reply": "Passing you to staff.",
        "category": "complaint",
        "department": "Billing",
        "escalate": True,
    }
    monkeypatch.setattr(agent_client, "handle_message", lambda message: result)
    body = client.post("/chat", json={"message": "I want a refund"}).json()
    ticket = client.get(f"/tickets/{body['ticket_id']}").json()
    assert ticket["department"] == "Billing"
    assert ticket["message"] == "I want a refund"


def test_chat_opens_no_ticket_when_answered(client, monkeypatch):
    result = {
        "reply": "We open at 9am.",
        "category": "enquiry",
        "department": "General Support",
        "escalate": False,
    }
    monkeypatch.setattr(agent_client, "handle_message", lambda message: result)
    body = client.post("/chat", json={"message": "When do you open?"}).json()
    assert body["ticket_id"] is None
    assert client.get("/tickets").json() == []
