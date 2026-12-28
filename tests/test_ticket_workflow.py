"""Run in a combined checkout of the AI branch and team PRs #6 and #8."""

import os
import subprocess
import sys
from importlib.util import find_spec

import pytest

pytestmark = pytest.mark.skipif(
    not find_spec("backend") or not find_spec("agent.pipeline"),
    reason="Needs ticket API PR #6 and routing PR #8",
)


@pytest.fixture
def client(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from agent.pipeline import handle_message
    from backend import agent_client
    from backend.main import app

    monkeypatch.setenv("TICKETS_DB", str(tmp_path / "tickets.db"))
    # PR #6 currently has an always-escalate placeholder. Wire only this test.
    monkeypatch.setattr(agent_client, "handle_message", handle_message)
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

    def unavailable(question, context):
        raise ModelUnavailable()

    monkeypatch.setattr("agent.pipeline.generate_answer", unavailable)
    result = client.post(
        "/chat", json={"message": "What are your opening hours?"}
    ).json()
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
