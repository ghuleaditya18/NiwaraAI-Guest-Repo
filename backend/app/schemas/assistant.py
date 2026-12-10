"""Assistant chat request and response schemas."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class AssistantChatRequest(BaseModel):
    """Incoming guest message payload."""

    message: str = Field(..., min_length=1, max_length=1000)
    session_id: str | None = Field(default=None, max_length=120)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty.")
        return cleaned


class SupportingKnowledgeItem(BaseModel):
    """Supporting database knowledge record returned alongside an assistant answer."""

    id: int
    slug: str
    title: str
    category: str
    content: str
    source: str

    model_config = ConfigDict(from_attributes=True)


class PendingServiceAction(BaseModel):
    """Action metadata returned when guest confirmation is required."""

    request_type: str
    item: str
    quantity: int
    description: str
    requires_confirmation: bool = True


class AssistantChatResponse(BaseModel):
    """Structured assistant response from POST /api/v1/assistant/chat."""

    kind: Literal["faq", "tool_confirmation", "escalation", "privacy", "fallback"]
    reply: str
    escalation_label: str | None = None
    supporting_documents: list[SupportingKnowledgeItem] = Field(default_factory=list)
    pending_action: PendingServiceAction | None = None
    retrieval_mode: str = "database_keyword_lookup"
