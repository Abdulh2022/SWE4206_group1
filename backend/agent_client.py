"""Connect FastAPI to the local agent. Only the API writes tickets."""

from agent import pipeline


def handle_message(message: str) -> dict:
    return pipeline.handle_message(message)
