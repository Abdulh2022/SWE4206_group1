"""The API. Run it with: uvicorn backend.main:app"""

from fastapi import FastAPI, HTTPException

from backend import agent_client, storage
from backend.schemas import ChatRequest, Status, TicketCreate, TicketUpdate

app = FastAPI(title="Customer Support API")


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
def get_ticket(ticket_id: int):
    ticket = storage.get_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@app.patch("/tickets/{ticket_id}")
def update_ticket(ticket_id: int, body: TicketUpdate):
    ticket = storage.update_status(ticket_id, body.status)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket
