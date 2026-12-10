"""Service layer for storing guest-confirmed service requests in PostgreSQL."""

from uuid import uuid4
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import DatabaseConnectionError
from app.models.service_request import ServiceRequest
from app.schemas.service_request import ServiceRequestCreate

ALLOWED_REQUEST_TYPES = {"housekeeping"}
INITIAL_STATUS = "PENDING_STAFF_REVIEW"


class ServiceRequestValidationError(ValueError):
    """Raised when a service request fails business validation."""


def create_service_request(db: Session, payload: ServiceRequestCreate) -> ServiceRequest:
    """Validate guest confirmation and persist a service request as PENDING_STAFF_REVIEW."""
    if payload.guest_confirmed is not True:
        raise ServiceRequestValidationError(
            "Explicit guest confirmation is required before submitting a service request."
        )

    normalized_type = payload.request_type.strip().lower()
    if normalized_type not in ALLOWED_REQUEST_TYPES:
        raise ServiceRequestValidationError(
            f"Unsupported service request type: '{payload.request_type}'."
        )

    reference_code = f"HK-{uuid4().hex[:6].upper()}"
    record = ServiceRequest(
        reference_code=reference_code,
        session_id=payload.session_id,
        request_type=normalized_type,
        item=payload.item,
        quantity=payload.quantity,
        description=payload.description,
        status=INITIAL_STATUS,
        guest_confirmed=True,
    )

    try:
        db.add(record)
        db.commit()
        db.refresh(record)
        return record
    except SQLAlchemyError as exc:
        db.rollback()
        raise DatabaseConnectionError("Failed to record service request in database.") from exc
