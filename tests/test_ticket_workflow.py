"""Exercise the real FastAPI adapter with an isolated database per test."""

import os
import subprocess
import sys
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("TICKETS_DB", str(tmp_path / "tickets.db"))
    with TestClient(app) as api:
        yield api


def test_ticket_lifecycle(client):
    assert client.get("/health").status_code == 200
    cases = [
        ("You charged me twice", "complaint", "Billing"),
        ("My server is not working", "report", "Technical Support"),
        ("Please cancel my subscription", "request", "General Support"),
        ("I want to speak to a person", "request", "General Support"),
        ("Do you offer corporate pricing?", "enquiry", "General Support"),
    ]
    ids = []
    for message, category, department in cases:
        chat = client.post("/chat", json={"message": message}).json()
        assert chat["escalate"] is True
        ids.append(chat["ticket_id"])
        saved = client.get(f"/tickets/{ids[-1]}").json()
        assert saved["status"] == "open" and saved["message"] == message
        assert saved["department"] == chat["department"] == department
        assert saved["category"] == chat["category"] == category
    manual = client.post(
        "/tickets", json={"message": "Review my account", "category": "request"}
    )
    assert manual.status_code == 201
    ids.append(manual.json()["id"])
    assert [t["id"] for t in client.get("/tickets").json()] == ids[::-1]
    path = f"/tickets/{ids[0]}"
    for status in ("in_progress", "resolved"):
        updated = client.patch(path, json={"status": status}).json()
        assert updated["id"] == ids[0] and updated["status"] == status
        assert client.get(f"/tickets?status={status}").json() == [updated]
    assert len(client.get("/tickets?status=open").json()) == len(ids) - 1
    # A fresh interpreter imports the app and reopens the same temporary DB.
    subprocess.run(
        [
            sys.executable,
            "-c",
            "from fastapi.testclient import TestClient; from backend.main import app; "
            f"assert TestClient(app).get('{path}').json()['status'] == 'resolved'",
        ],
        check=True,
    )


def test_failed_model_creates_one_ticket(client, monkeypatch):
    from agent.qwen_wrapper import ModelUnavailable

    unavailable = Mock(side_effect=ModelUnavailable())

    monkeypatch.setattr("agent.pipeline.generate_answer", unavailable)
    result = client.post(
        "/chat", json={"message": "What are your opening hours?"}
    ).json()
    unavailable.assert_called_once_with(
        "What are your opening hours?", "We open at 8 AM WAT on weekdays."
    )
    assert result["escalate"] and result["ticket_id"] is not None
    assert [row["id"] for row in client.get("/tickets").json()] == [result["ticket_id"]]


@pytest.mark.skipif(os.getenv("RUN_LIVE_QWEN") != "1", reason="Requires local Ollama")
@pytest.mark.parametrize(
    "question",
    [
        "What are your opening hours?",
        "What is your refund policy?",
        "How long does standard shipping take?",
        "How do I cancel?",
        "How do I reset my password?",
        "What payment methods do you accept?",
    ],
)
def test_live_faq(client, question):
    from agent.retriever import retrieve

    result = client.post("/chat", json={"message": question}).json()
    assert result["reply"] == retrieve(question).context
    assert result["escalate"] is False and result["ticket_id"] is None
    assert client.get("/tickets").json() == []


def test_faq_reaches_model_without_creating_ticket(client, monkeypatch):
    """Only the inference call is simulated in this offline check."""

    def answer(question, context):
        assert question == "When do you open?"
        assert context == "We open at 8 AM WAT on weekdays."
        return context

    monkeypatch.setattr("agent.pipeline.generate_answer", answer)
    result = client.post("/chat", json={"message": "  When do you open?  "})
    assert result.status_code == 200
    assert result.json() == {
        "category": "enquiry",
        "department": "General Support",
        "reply": "We open at 8 AM WAT on weekdays.",
        "escalate": False,
        "ticket_id": None,
    }
    assert client.get("/tickets").json() == []


@pytest.mark.parametrize("path", ["/chat", "/tickets"])
def test_trim_before_length_validation(client, path):
    for message in ("", "  ", "\t\n", "x" * 2001):
        assert client.post(path, json={"message": message}).status_code == 422
    assert client.get("/tickets").json() == []
    for size in (1, 2000):
        message = "x" * size
        response = client.post(path, json={"message": "  " + message + "  "})
        assert response.status_code == (200 if path == "/chat" else 201)
        assert client.get("/tickets").json()[0]["message"] == message


def test_department_contract(client):
    from agent.router import DEPARTMENTS

    for name in ("", "   ", "Unknown"):
        result = client.post("/tickets", json={"message": "Help", "department": name})
        assert result.status_code == 422
    assert client.get("/tickets").json() == []
    for name in DEPARTMENTS:
        result = client.post("/tickets", json={"message": "Help", "department": name})
        assert result.status_code == 201 and result.json()["department"] == name
    default = client.post("/tickets", json={"message": "Help"})
    assert default.json()["department"] == "General Support"


def test_missing_directory_created(client, tmp_path, monkeypatch):
    db = tmp_path / "nested" / "tickets.db"
    monkeypatch.setenv("TICKETS_DB", str(db))
    response = client.post("/tickets", json={"message": "Please review my account"})
    assert response.status_code == 201
    assert db.is_file()
    assert client.get("/tickets").json() == [response.json()]


@pytest.mark.parametrize("path", ["/chat", "/tickets"])
def test_failed_write_does_not_confirm_ticket(client, tmp_path, monkeypatch, path):
    with monkeypatch.context() as env:
        # A directory cannot be opened as a SQLite file.
        env.setenv("TICKETS_DB", str(tmp_path))
        response = client.post(path, json={"message": "You charged me twice"})
        assert response.status_code == 503
        assert set(response.json()) == {"detail"}
        assert str(tmp_path) not in response.text
    assert client.get("/tickets").json() == []
    assert client.post(path, json={"message": "You charged me twice"}).is_success
    assert len(client.get("/tickets").json()) == 1


@pytest.mark.parametrize("invalid", [0, -1, 2**63])
def test_ticket_id_range(client, invalid):
    path = f"/tickets/{invalid}"
    assert client.get(path).status_code == 422
    assert client.patch(path, json={"status": "resolved"}).status_code == 422
