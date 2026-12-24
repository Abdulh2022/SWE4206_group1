
import gradio as gr
import time

# Temporary demo responses.
# Replace these with the team's actual AI/backend functions.
def generate_response(message):
    message = message.lower()

    if any(word in message for word in ["human", "agent", "person", "staff"]):
        return (
            "I'll connect you with a human support representative.",
            True
        )

    if "hello" in message or "hi" in message:
        return ("Hello! Welcome to our AI customer support. How can I help you?", False)

    if "refund" in message:
        return (
            "I can help you with your refund request. "
            "Please provide your order reference.",
            False
        )

    if "order" in message:
        return (
            "I'd be happy to help with your order. "
            "Please provide your order number.",
            False
        )

    return (
        "Thank you for contacting support. "
        "Could you provide more details so I can assist you?",
        False
    )


def send_message(message, history):
    if not message or not message.strip():
        return history, "", " "

    history = history or []

    # Add user's message
    history.append({
        "role": "user",
        "content": message
    })

    # Generate assistant response
    response, escalated = generate_response(message)

    history.append({
        "role": "assistant",
        "content": response
    })

    status = (
        "⚠️ Your conversation requires human support."
        if escalated
        else "🟢 AI Support is active."
    )

    return history, "", status


def request_human(history):
    history = history or []

    history.append({
        "role": "assistant",
        "content": (
            "👤 Human support requested. "
            "A support representative will assist you shortly."
        )
    })

    return history, "⚠️ Escalation requested. Waiting for a human agent."


def new_session():
    return [], "🟢 New session started. How can I help you?"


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
    theme=gr.themes.Soft(),
    css=CUSTOM_CSS,
    title="AI Customer Support"
) as demo:

    gr.Markdown(
        """
        # 🤖 AI Customer Support Assistant

        Welcome! Chat with our AI assistant or request a human agent.
        """,
        elem_id="main-title"
    )

    status = gr.Markdown(
        "🟢 AI Support is active.",
        elem_id="status"
    )

    chatbot = gr.Chatbot(
        label="Support Conversation",
        height=430,
        type="messages",
        show_copy_button=True,
        avatar_images=(None, None)
    )

    with gr.Row():
        message = gr.Textbox(
            placeholder="Type your message here...",
            show_label=False,
            scale=8,
            lines=1
        )

        send = gr.Button(
            "Send",
            variant="primary",
            scale=1
        )

    with gr.Row():
        human_button = gr.Button(
            "👤 Talk to a Human",
            variant="secondary"
        )

        new_button = gr.Button(
            "➕ New Session",
            variant="stop"
        )

    # Send message
    send.click(
        send_message,
        inputs=[message, chatbot],
        outputs=[chatbot, message, status]
    )

    message.submit(
        send_message,
        inputs=[message, chatbot],
        outputs=[chatbot, message, status]
    )

    # Human escalation
    human_button.click(
        request_human,
        inputs=[chatbot],
        outputs=[chatbot, status]
    )

    # Start new session
    new_button.click(
        new_session,
        inputs=[],
        outputs=[chatbot, status]
    )


if __name__ == "__main__":
    demo.launch()
