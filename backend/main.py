"""The API. Run it with: uvicorn backend.main:app"""

import sqlite3
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Path as PathParam
from fastapi.responses import JSONResponse

from backend import agent_client, storage
from backend.schemas import ChatRequest, Status, TicketCreate, TicketUpdate

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
app = FastAPI(title="Customer Support API")
TicketID = Annotated[int, PathParam(ge=1, le=2**63 - 1)]


@app.exception_handler(sqlite3.Error)
async def storage_unavailable(request, exc):
    return JSONResponse(
        status_code=503,
        content={"detail": "Ticket storage is unavailable. Please try again later."},
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat")
def chat(body: ChatRequest):
    """Answer a message, and open a ticket if a human is needed."""
    result = agent_client.handle_message(body.message)
    ticket_id = None
    if result["escalate"]:
        ticket = storage.create_ticket(
            body.message, result["category"], result["department"]
        )
        ticket_id = ticket["id"]
    return {**result, "ticket_id": ticket_id}


@app.post("/tickets", status_code=201)
def create_ticket(body: TicketCreate):
    return storage.create_ticket(body.message, body.category, body.department)


@app.get("/tickets")
def list_tickets(status: Status | None = None):
    return storage.list_tickets(status)


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: TicketID):
    ticket = storage.get_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@app.patch("/tickets/{ticket_id}")
def update_ticket(ticket_id: TicketID, body: TicketUpdate):
    ticket = storage.update_status(ticket_id, body.status)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket
