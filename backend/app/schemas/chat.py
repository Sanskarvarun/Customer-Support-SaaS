from datetime import datetime
from typing import Optional, List, Any

from pydantic import BaseModel


class CitationSource(BaseModel):
    document_name: str
    section: str
    chunk_id: str
    content: str


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[int] = None
    # For confirmation flows
    confirm_action: Optional[bool] = None
    pending_action: Optional[str] = None
    pending_action_data: Optional[dict] = None


class ChatResponse(BaseModel):
    message: str
    conversation_id: int
    message_id: int
    category: Optional[str] = None
    sentiment: Optional[str] = None
    citations: Optional[List[CitationSource]] = None
    # For confirmation prompts
    requires_confirmation: bool = False
    pending_action: Optional[str] = None
    pending_action_data: Optional[dict] = None


class ConversationResponse(BaseModel):
    id: int
    title: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    sender: str
    content: str
    category: Optional[str]
    sentiment: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
