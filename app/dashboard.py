"""Staff dashboard. Frontend subteam (Muhammad) owns this file.

Exposes two things:

* ``rows_from_tickets(tickets)`` — a pure helper (no network, no imports)
  that turns a list of ticket dictionaries into rows for a Gradio Dataframe.
* ``build_dashboard()`` — creates a Gradio ``Tab`` that lets staff list,
  filter, inspect and update support tickets.

The client functions (``get_tickets``, ``get_ticket``, ``update_ticket``) are
owned by Ali in ``app/api_client.py``. Until that file lands, the importer falls
back to no-op stubs so this module can still be imported and tested on its own.

Ali's main file calls ``build_dashboard()`` inside his ``gr.Blocks(...)``
context, so the ``with gr.Tab(...)`` in here attaches to that active layout.
"""
import importlib

# The columns the staff table shows, and the ticket keys that feed them.
COLUMNS = ["ID", "Message", "Department", "Category", "Status", "Created"]
KEYS = ["id", "message", "department", "category", "status", "created_at"]

STATUS_CHOICES = ["open", "in_progress", "resolved"]


def rows_from_tickets(tickets):
    """Convert a list of ticket dicts into table rows (pure, testable)."""
    return [[ticket.get(key, "") for key in KEYS] for ticket in tickets]


def _load_client():
    """Import Ali's client functions, or return no-op stubs if missing."""
    try:
        client = importlib.import_module("app.api_client")
    except ImportError:
        client = None

    def _unavailable(*_args, **_kwargs):
        raise RuntimeError("Support service is not reachable yet.")

    return {
        "get_tickets": getattr(client, "get_tickets", _unavailable),
        "get_ticket": getattr(client, "get_ticket", _unavailable),
        "update_ticket": getattr(client, "update_ticket", _unavailable),
    }


def build_dashboard():
    """Create the Staff Dashboard tab inside the surrounding Blocks context."""
    import gradio as gr

    client = _load_client()

    with gr.Tab("Staff Dashboard"):
        table = gr.Dataframe(
            headers=COLUMNS,
            interactive=False,
            wrap=True,
            label="Support tickets",
        )
        status_msg = gr.Markdown()

        with gr.Row():
            status_filter = gr.Dropdown(
                choices=STATUS_CHOICES,
                value="open",
                label="Status",
            )
            refresh = gr.Button("Refresh")

        with gr.Row():
            ticket_id = gr.Number(
                label="Ticket ID",
                precision=0,
                minimum=1,
                value=1,
            )
            detail = gr.Textbox(label="Message", interactive=False, lines=3)

        with gr.Row():
            new_status = gr.Dropdown(
                choices=STATUS_CHOICES,
                label="New status",
            )
            save = gr.Button("Save", variant="primary")

        def refresh_table(status):
            try:
                tickets = client["get_tickets"](status=status)
            except Exception:  # noqa: BLE001 - clean message, never crash the tab
                return (
                    gr.Dataframe(value=None, headers=COLUMNS),
                    "⚠️ Could not reach the support service.",
                )
            if not tickets:
                return (
                    gr.Dataframe(value=None, headers=COLUMNS),
                    "No matching tickets.",
                )
            return gr.Dataframe(value=rows_from_tickets(tickets), headers=COLUMNS), ""

        def show_ticket(ticket_id):
            try:
                ticket = client["get_ticket"](int(ticket_id))
            except Exception:  # noqa: BLE001
                return "Ticket not found."
            return ticket.get("message", "") if ticket else "Ticket not found."

        def update_status(ticket_id, new_status):
            if not new_status:
                return status_msg.value
            try:
                updated = client["update_ticket"](int(ticket_id), new_status)
            except Exception:  # noqa: BLE001
                return "⚠️ Could not save the status."
            if updated and updated.get("id") == int(ticket_id):
                return f"✅ Ticket #{ticket_id} set to {new_status}."
            return "⚠️ Update failed."

        refresh.click(refresh_table, [status_filter], [table, status_msg])
        status_filter.change(refresh_table, [status_filter], [table, status_msg])
        ticket_id.change(show_ticket, [ticket_id], [detail])
        save.click(update_status, [ticket_id, new_status], [status_msg])
