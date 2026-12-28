"""Shared HTTP client for the customer chat and staff queue."""

import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from backend.schemas import Category, Department, Status

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


class ServiceError(Exception):
    """A safe message for the UI, without server or customer details."""


class Unconfirmed(ServiceError):
    """A submission may have reached storage. Do not retry automatically."""


class _Response(BaseModel):
    model_config = ConfigDict(strict=True)
    category: Category
    department: Department


class _Chat(_Response):
    reply: str = Field(min_length=1)
    escalate: bool
    ticket_id: int | None = Field(gt=0)


class _Ticket(_Response):
    id: int = Field(gt=0)
    message: str
    status: Status
    created_at: str


def _request(method, path, schema, **kwargs):
    # A cold Ollama call can take longer than an ordinary ticket lookup.
    timeout = httpx.Timeout(140 if path == "/chat" else 12, connect=4)
    try:
        response = httpx.request(
            method, BASE_URL + path, timeout=timeout, trust_env=False, **kwargs
        )
        response.raise_for_status()
        payload = response.json()
        schema.validate_python(payload)
        return payload
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        if code == 503:
            raise ServiceError(
                "Ticket storage is unavailable. Please try again later."
            ) from exc
        if code == 422:
            raise ServiceError(
                "Check the message and ticket details and try again."
            ) from exc
        if code == 404:
            raise ServiceError("Ticket not found.") from exc
        raise Unconfirmed(f"Support service error (HTTP {code}).") from exc
    except (httpx.ConnectError, httpx.ConnectTimeout, httpx.InvalidURL) as exc:
        raise ServiceError(
            "Cannot reach the support API. Check that it is running."
        ) from exc
    except httpx.TimeoutException as exc:
        raise Unconfirmed("The support service timed out.") from exc
    except (httpx.RequestError, ValidationError, ValueError) as exc:
        raise Unconfirmed("No valid response from the support service.") from exc


def send_chat(message):
    result = _request("POST", "/chat", TypeAdapter(_Chat), json={"message": message})
    if (
        result["escalate"] != (result["ticket_id"] is not None)
        or not result["reply"].strip()
    ):
        raise Unconfirmed("The chat response was incomplete.")
    return result


def create_ticket(message, category="request", department="General Support"):
    data = {"message": message, "category": category, "department": department}
    result = _request("POST", "/tickets", TypeAdapter(_Ticket), json=data)
    if any(result[field] != value for field, value in data.items()):
        raise Unconfirmed("The returned ticket did not match the request.")
    return result


def get_tickets(status=None):
    params = {"status": status} if status else {}
    return _request("GET", "/tickets", TypeAdapter(list[_Ticket]), params=params)


def get_ticket(ticket_id):
    result = _request("GET", f"/tickets/{int(ticket_id)}", TypeAdapter(_Ticket))
    if result["id"] != int(ticket_id):
        raise Unconfirmed("The ticket ID did not match.")
    return result


def update_ticket(ticket_id, status):
    result = _request(
        "PATCH",
        f"/tickets/{int(ticket_id)}",
        TypeAdapter(_Ticket),
        json={"status": status},
    )
    if result["id"] != int(ticket_id) or result["status"] != status:
        raise Unconfirmed("Could not confirm the status change.")
    return result
