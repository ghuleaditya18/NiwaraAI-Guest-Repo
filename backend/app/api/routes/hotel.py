"""Hotel profile endpoint."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.hotel import HotelResponse
from app.services.knowledge_service import get_active_hotel

router = APIRouter(tags=["hotel"])


@router.get("/hotel", response_model=HotelResponse)
def read_hotel_profile(db: Session = Depends(get_db)) -> HotelResponse:
    """Return the active hotel profile stored in PostgreSQL."""
    hotel = get_active_hotel(db)
    if hotel is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active hotel profile not found. Run the database seed script.",
        )
    return HotelResponse.model_validate(hotel)
