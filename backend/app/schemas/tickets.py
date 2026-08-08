from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel


class CreateTicketRequest(BaseModel):
    subject: str
    description: str
    category: str = "other"
    priority: str = "medium"


class TicketResponse(BaseModel):
    id: int
    ticket_number: str
    user_id: int
    conversation_id: Optional[int]
    category: str
    priority: str
    status: str
    subject: str
    description: str
    created_at: datetime
    updated_at: datetime
    user_name: Optional[str] = None
    user_email: Optional[str] = None

    model_config = {"from_attributes": True}


class UpdateTicketStatusRequest(BaseModel):
    status: str


class AdminTicketFilter(BaseModel):
    priority: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None
    skip: int = 0
    limit: int = 50


class AdminConversationFilter(BaseModel):
    category: Optional[str] = None
    sentiment: Optional[str] = None
    status: Optional[str] = None
    skip: int = 0
    limit: int = 50
