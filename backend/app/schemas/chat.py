from pydantic import BaseModel, Field, field_validator
from datetime import datetime

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: str | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str):
        if not value.strip():
            raise ValueError("Message cannot be empty or contain only spaces")
        return value.strip()


class ChatResponse(BaseModel):
    conversation_id: str
    response: str
    status: str

class MessageItem(BaseModel):
    role: str
    content: str
    created_at: datetime | None = None


class ConversationHistoryResponse(BaseModel):
    conversation_id: str
    messages: list[MessageItem]

class ConversationSummary(BaseModel):
    conversation_id: str
    title: str
    updated_at: datetime | None = None


class ConversationListResponse(BaseModel):
    conversations: list[ConversationSummary]