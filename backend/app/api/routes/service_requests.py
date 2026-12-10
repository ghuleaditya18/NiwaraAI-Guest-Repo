"""Guest service request endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.service_request import ServiceRequestCreate, ServiceRequestResponse
from app.services.service_request_service import (
    ServiceRequestValidationError,
    create_service_request,
)

router = APIRouter(tags=["service-requests"])


@router.post(
    "/service-requests",
    response_model=ServiceRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_service_request(
    payload: ServiceRequestCreate,
    db: Session = Depends(get_db),
) -> ServiceRequestResponse:
    """Persist a guest-confirmed service request in PostgreSQL."""
    try:
        record = create_service_request(db, payload)
    except ServiceRequestValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    item_label = record.item or record.description
    confirmation_message = (
        f"Your request ({record.reference_code}) for {record.quantity} × {item_label} "
        f"has been recorded with status {record.status}. A staff member has not been "
        "notified automatically in this phase."
    )

    return ServiceRequestResponse(
        id=record.id,
        reference_code=record.reference_code,
        session_id=record.session_id,
        request_type=record.request_type,
        item=record.item,
        quantity=record.quantity,
        description=record.description,
        status=record.status,
        guest_confirmed=record.guest_confirmed,
        message=confirmation_message,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )
