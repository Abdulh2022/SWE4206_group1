"""The shape of the data the API accepts."""

from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["enquiry", "complaint", "report", "request"]
Status = Literal["open", "in_progress", "resolved"]


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class TicketCreate(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    category: Category = "enquiry"
    department: str = Field(default="General Support", min_length=1)


class TicketUpdate(BaseModel):
    status: Status
