"""Staff queue and ticket editor for the shared Gradio application."""

from app import api_client

COLUMNS = ["ID", "Message", "Department", "Category", "Status", "Created (UTC)"]
KEYS = ["id", "message", "department", "category", "status", "created_at"]
STATUS_LABELS = {"open": "Open", "in_progress": "In progress", "resolved": "Resolved"}
STATUS_CHOICES = list(STATUS_LABELS)
FILTERS = {"All": None, **{label: key for key, label in STATUS_LABELS.items()}}


def rows_from_tickets(tickets):
    """Keep the database ID in each row, independent of sorting and filtering."""
    return [[ticket.get(key, "") for key in KEYS] for ticket in tickets]


def load_queue(label):
    """Return the current rows and a separate message for empty or failed loads."""
    try:
        tickets = api_client.get_tickets(status=FILTERS[label])
    except api_client.ServiceError as exc:
        return [], f"Queue unavailable. {exc}"
    if not tickets:
        return [], "No matching tickets."
    count = len(tickets)
    return rows_from_tickets(tickets), f"{count} ticket{'s' if count != 1 else ''}"


def parse_id(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if (
        isinstance(value, str)
        and value.isascii()
        and value.isdigit()
        and len(value) <= 19
    ):
        value = int(value)
    if type(value) is not int or not 1 <= value <= 2**63 - 1:
        raise api_client.ServiceError("Enter a positive ticket ID.")
    return value


def save_status(loaded_id, entered_id, status):
    """Only update the record the staff member has actually inspected."""
    if parse_id(entered_id) != loaded_id:
        raise api_client.ServiceError("Load this ticket before saving.")
    if status not in STATUS_CHOICES:
        raise api_client.ServiceError("Choose a status before saving.")
    # The client verifies both the ID and status returned by PATCH.
    updated = api_client.update_ticket(loaded_id, status)
    return f"Ticket #{updated['id']} saved as {STATUS_LABELS[updated['status']]}."


def build_dashboard():
    """Attach the staff tab to Ali's existing Blocks instance."""
    import gradio as gr

    with gr.Tab("Staff Dashboard", elem_id="staff-tab") as tab:
        gr.Markdown(
            "## Support tickets\nSelect a row or enter a ticket ID to review a request."
        )
        with gr.Row():
            status_filter = gr.Radio(
                choices=list(FILTERS),
                value="Open",
                label="Filter by status",
                elem_id="queue-filter",
                scale=4,
            )
            refresh = gr.Button("Refresh", scale=1)
        queue_info = gr.Markdown(elem_id="queue-info")
        table = gr.Dataframe(
            headers=COLUMNS,
            datatype=["number", "str", "str", "str", "str", "str"],
            type="array",
            interactive=False,
            wrap=True,
            show_label=False,
            elem_id="ticket-table",
            height=300,
        )
        loaded_id = gr.State(None)
        with gr.Row():
            # Keep the exact input so a fractional ID cannot round to a real ticket.
            ticket_id = gr.Textbox(
                label="Ticket ID",
                placeholder="Enter a positive whole number",
                lines=1,
                elem_id="ticket-id",
            )
            lookup = gr.Button("Load ticket")
        notice = gr.Markdown(elem_id="ticket-notice")
        detail = gr.Textbox(
            label="Customer message",
            interactive=False,
            lines=3,
            elem_id="ticket-detail",
        )
        with gr.Row():
            new_status = gr.Dropdown(
                choices=[(label, key) for key, label in STATUS_LABELS.items()],
                label="New status",
                interactive=False,
                elem_id="ticket-status",
            )
            save = gr.Button("Save status", variant="primary", interactive=False)

        def cleared(note=""):
            return (
                None,
                "",
                gr.update(value=None, interactive=False),
                gr.update(interactive=False),
                note,
            )

        def refresh_table(label, note=""):
            rows, summary = load_queue(label)
            return (
                gr.update(value=rows, visible=bool(rows)),
                summary,
                None,
                *cleared(note),
            )

        def show_ticket(value):
            try:
                ticket = api_client.get_ticket(parse_id(value))
            except api_client.ServiceError as exc:
                return value, *cleared(str(exc))
            key = ticket["id"]
            info = f"Ticket #{key} · {ticket['department']} · {STATUS_LABELS[ticket['status']]}"
            return (
                str(key),
                key,
                ticket["message"],
                gr.update(value=ticket["status"], interactive=True),
                gr.update(interactive=True),
                info,
            )

        def select_row(evt: gr.SelectData):
            # row_value follows the displayed row, unlike its position in the API list.
            return show_ticket(evt.row_value[0] if evt.row_value else None)

        def update_status(selected, entered, status, label):
            try:
                note = save_status(selected, entered, status)
            except api_client.ServiceError as exc:
                # Keep the existing table and selection for review after a failed save.
                return (*[gr.skip() for _ in range(7)], str(exc))
            return refresh_table(label, note)

        editor = [loaded_id, detail, new_status, save, notice]
        all_outputs = [table, queue_info, ticket_id, *editor]
        options = dict(
            concurrency_id="ticket-queue", concurrency_limit=1, api_name=False
        )
        gr.on(
            triggers=[tab.select, refresh.click, status_filter.input],
            fn=refresh_table,
            inputs=[status_filter],
            outputs=all_outputs,
            trigger_mode="always_last",
            **options,
        )
        ticket_id.input(lambda: cleared(), inputs=[], outputs=editor, **options)
        gr.on(
            triggers=[lookup.click, ticket_id.submit],
            fn=show_ticket,
            inputs=[ticket_id],
            outputs=[ticket_id, *editor],
            **options,
        )
        table.select(select_row, inputs=[], outputs=[ticket_id, *editor], **options)
        save.click(
            update_status,
            inputs=[loaded_id, ticket_id, new_status, status_filter],
            outputs=all_outputs,
            **options,
        )
