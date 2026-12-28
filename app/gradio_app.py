"""Run the Gradio customer interface with python -m app.gradio_app."""

import gradio as gr

from app.chat import Conversation, submit
from app.dashboard import build_dashboard


def render(session, draft):
    enabled = not session.pending
    return (
        session.history.copy(),
        gr.update(value=draft, interactive=enabled),
        session.banner,
        session,
        gr.update(interactive=enabled),
        gr.update(interactive=enabled),
        gr.update(interactive=enabled),
    )


def send_message(message, session):
    for draft in submit(session, message):
        yield render(session, draft)


def request_human(message, session):
    for draft in submit(session, message, manual=True):
        yield render(session, draft)


def new_session():
    return render(Conversation(), "")


CUSTOM_CSS = """
.gradio-container {
    max-width: 1000px !important;
    margin: auto !important;
}

#main-title {
    text-align: center;
    padding: 15px;
}

#chatbot {
    border-radius: 14px;
}

#status {
    border-radius: 10px;
    padding: 10px;
}
"""


with gr.Blocks(
    theme=gr.themes.Soft(), css=CUSTOM_CSS, title="AI Customer Support"
) as demo:
    with gr.Tab("Customer Support"):
        gr.Markdown(
            """
            # 🤖 AI Customer Support Assistant

            Send a question, or describe your issue and select **Talk to a Human** to open a ticket.
            """,
            elem_id="main-title",
        )

        status = gr.Markdown(Conversation().banner, elem_id="status")

        chatbot = gr.Chatbot(
            label="Support Conversation",
            height=430,
            type="messages",
            render_markdown=False,
            elem_id="chatbot",
            show_copy_button=True,
            avatar_images=(None, None),
        )

        with gr.Row():
            message = gr.Textbox(
                placeholder="Type your message here...",
                show_label=False,
                elem_id="composer",
                scale=8,
                lines=1,
            )

            send = gr.Button("Send", variant="primary", scale=1)

        with gr.Row():
            human_button = gr.Button("👤 Talk to a Human", variant="secondary")

            new_button = gr.Button("➕ New Session", variant="stop")

        # All entry points share a queue, so a handoff cannot race an in-flight chat.
        session = gr.State(Conversation())
        outputs = [chatbot, message, status, session, send, human_button, new_button]
        options = dict(
            outputs=outputs,
            concurrency_id="support-chat",
            concurrency_limit=1,
            trigger_mode="once",
            show_progress="hidden",
            api_name=False,
        )
        gr.on(
            triggers=[send.click, message.submit],
            fn=send_message,
            inputs=[message, session],
            **options,
        )
        human_button.click(request_human, inputs=[message, session], **options)
        new_button.click(new_session, **options)

    build_dashboard()


if __name__ == "__main__":
    demo.launch()
