from unittest.mock import patch

import httpx
import pytest

from agent.qwen_wrapper import ModelUnavailable, generate_answer

QUESTION = "When do you open?"
FAQ = "We open at 8 AM WAT on weekdays."


@pytest.fixture
def post(monkeypatch):
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    with patch("agent.qwen_wrapper.httpx.post") as mock:
        mock.return_value.json.return_value = {
            "done": True,
            "done_reason": "stop",
            "message": {"content": FAQ},
        }
        yield mock


def test_local_chat(post):
    assert generate_answer(QUESTION, FAQ) == FAQ
    assert post.call_args.args == ("http://127.0.0.1:11434/api/chat",)
    body = post.call_args.kwargs["json"]
    assert body["model"] == "qwen2.5:3b"
    assert body["stream"] is False
    assert body["options"] == {"temperature": 0, "num_predict": 100}
    system, user = body["messages"]
    assert system["role"] == "system"
    assert QUESTION in user["content"] and FAQ in user["content"]


def test_local_import_name(post, monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "support-qwen:3b")
    generate_answer(QUESTION, FAQ)
    assert post.call_args.kwargs["json"]["model"] == "support-qwen:3b"


@pytest.mark.parametrize("context", ["", "  ", None])
def test_no_context_skips_model(post, context):
    assert generate_answer(QUESTION, context) == "NEEDS_HUMAN"
    post.assert_not_called()


@pytest.mark.parametrize(
    "answer",
    [
        " ",
        "NEEDS_HUMAN",
        "We open at 8 AM WAT.",
        FAQ.replace("WAT", "EST"),
        FAQ.replace("weekdays", "holidays"),
        FAQ.replace("8", "9"),
        QUESTION + FAQ,
    ],
)
def test_rejects_unapproved_output(post, answer):
    post.return_value.json.return_value["message"]["content"] = answer
    assert generate_answer(QUESTION, FAQ) == "NEEDS_HUMAN"


def test_token_limit(post):
    post.return_value.json.return_value["done_reason"] = "length"
    assert generate_answer(QUESTION, FAQ) == "NEEDS_HUMAN"


@pytest.mark.parametrize(
    "body",
    [
        {},
        None,
        {"message": {"content": FAQ}},
        {"done": True, "message": {"content": None}},
    ],
)
def test_invalid_response(post, body):
    post.return_value.json.return_value = body
    with pytest.raises(ModelUnavailable):
        generate_answer(QUESTION, FAQ)


@pytest.mark.parametrize(
    "error", [httpx.ConnectError("offline"), httpx.ReadTimeout("slow")]
)
def test_transport_failure(post, error):
    post.side_effect = error
    with pytest.raises(ModelUnavailable):
        generate_answer(QUESTION, FAQ)


def test_missing_model(post):
    post.return_value = httpx.Response(
        404, request=httpx.Request("POST", "http://localhost")
    )
    with pytest.raises(ModelUnavailable):
        generate_answer(QUESTION, FAQ)
