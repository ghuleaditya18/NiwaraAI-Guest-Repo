"""Guest service request schemas."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ServiceRequestCreate(BaseModel):
    """Payload for submitting a guest-confirmed service request."""

    session_id: str = Field(..., min_length=1, max_length=120)
    request_type: str = Field(default="housekeeping", min_length=1, max_length=80)
    item: str | None = Field(default=None, max_length=120)
    quantity: int = Field(default=1, ge=1, le=5)
    description: str = Field(..., min_length=1, max_length=500)
    guest_confirmed: bool

    @field_validator("session_id", "request_type", "description")
    @classmethod
    def validate_non_empty_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned

    @field_validator("item")
    @classmethod
    def clean_optional_item(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ServiceRequestResponse(BaseModel):
    """Serialized service request response."""

    id: int
    reference_code: str
    session_id: str
    request_type: str
    item: str | None = None
    quantity: int
    description: str
    status: str
    guest_confirmed: bool
    message: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
