"""The shape of the data the API accepts."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["enquiry", "complaint", "report", "request"]
Status = Literal["open", "in_progress", "resolved"]
Department = Literal["Billing", "Technical Support", "Complaints", "General Support"]


class ChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=2000)


class TicketCreate(ChatRequest):
    category: Category = "enquiry"
    department: Department = "General Support"


class TicketUpdate(BaseModel):
    status: Status
