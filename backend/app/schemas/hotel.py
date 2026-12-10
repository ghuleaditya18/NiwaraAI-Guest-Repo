"""Hotel profile schemas."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict


class HotelResponse(BaseModel):
    """Serialized hotel profile returned by GET /api/v1/hotel."""

    id: int
    name: str
    tagline: str | None = None
    description: str | None = None
    reception_hours: str
    check_in_time: str
    check_out_time: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
