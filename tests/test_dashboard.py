"""Offline staff queue tests. No Gradio server or live database is needed."""

import pytest

from app import api_client, dashboard


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("Open", "open"),
        ("In progress", "in_progress"),
        ("Resolved", "resolved"),
        ("All", None),
    ],
)
def test_queue_filters_and_preserves_ids(monkeypatch, label, expected):
    def get_tickets(*, status):
        assert status == expected
        return [
            dict(
                id=47,
                message="Duplicate",
                department="Billing",
                category="complaint",
                status="open",
                created_at="2026-01-01T10:00:00",
            ),
            dict(id=9, message="Duplicate"),
        ]

    monkeypatch.setattr(api_client, "get_tickets", get_tickets)
    rows, summary = dashboard.load_queue(label)
    assert summary == "2 tickets"
    assert rows[0] == [
        47,
        "Duplicate",
        "Billing",
        "complaint",
        "open",
        "2026-01-01T10:00:00",
    ]
    assert rows[1][0] == 9


def test_empty_queue_is_distinct_from_failure(monkeypatch):
    monkeypatch.setattr(api_client, "get_tickets", lambda status: [])
    assert dashboard.load_queue("Open") == ([], "No matching tickets.")

    def offline(status):
        raise api_client.ServiceError("Offline")

    monkeypatch.setattr(api_client, "get_tickets", offline)
    assert dashboard.load_queue("Open") == ([], "Queue unavailable. Offline")


@pytest.mark.parametrize("value", [None, True, 0, -1, 1.5, "2.5", "", "x", 2**63])
def test_rejects_invalid_ids(value):
    with pytest.raises(api_client.ServiceError, match="positive ticket ID"):
        dashboard.parse_id(value)


@pytest.mark.parametrize(
    ("loaded", "entered", "status"),
    [(None, 1, "open"), (5, 6, "resolved"), (5, 5, None), (5, 5, "closed")],
)
def test_invalid_selection_never_sends_a_patch(monkeypatch, loaded, entered, status):
    monkeypatch.setattr(
        api_client, "update_ticket", lambda *_: pytest.fail("Unexpected PATCH")
    )
    with pytest.raises(api_client.ServiceError):
        dashboard.save_status(loaded, entered, status)


def test_save_confirms_the_selected_id_and_status(monkeypatch):
    def update(ticket_id, status):
        assert (ticket_id, status) == (47, "in_progress")
        return {"id": ticket_id, "status": status}

    monkeypatch.setattr(api_client, "update_ticket", update)
    assert (
        dashboard.save_status(47, 47.0, "in_progress")
        == "Ticket #47 saved as In progress."
    )


def test_unconfirmed_save_does_not_retry_or_report_success(monkeypatch):
    calls = []

    def timeout(ticket_id, status):
        calls.append((ticket_id, status))
        raise api_client.Unconfirmed("Timeout")

    monkeypatch.setattr(api_client, "update_ticket", timeout)
    with pytest.raises(api_client.Unconfirmed, match="Timeout"):
        dashboard.save_status(9, "9", "resolved")
    assert calls == [(9, "resolved")]
