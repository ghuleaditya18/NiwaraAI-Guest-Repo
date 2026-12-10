"""API and service integration tests for NiwaraAI Guest Backend."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import check_database_health
from app.models.service_request import ServiceRequest


def test_database_connectivity(db_session: Session) -> None:
    """Verify SQLAlchemy session executes connectivity check cleanly."""
    assert check_database_health(db_session) is True


def test_health_endpoint(client: TestClient) -> None:
    """GET /api/v1/health returns ok and connected database status."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_hotel_information_endpoint(client: TestClient) -> None:
    """GET /api/v1/hotel returns The Regal Crown hotel profile."""
    response = client.get("/api/v1/hotel")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "The Regal Crown"
    assert data["reception_hours"] == "24/7"
    assert data["check_in_time"] == "2:00 PM"
    assert data["check_out_time"] == "11:00 AM"


def test_knowledge_retrieval_endpoints(client: TestClient) -> None:
    """GET /api/v1/knowledge supports listing, category filtering, and single document lookup."""
    list_res = client.get("/api/v1/knowledge")
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] == 5
    assert len(list_data["items"]) == 5

    dining_res = client.get("/api/v1/knowledge", params={"category": "Dining"})
    assert dining_res.status_code == 200
    dining_data = dining_res.json()
    assert dining_data["total"] == 1
    assert dining_data["items"][0]["slug"] == "breakfast"
    assert "7:00 AM to 10:00 AM" in dining_data["items"][0]["content"]

    first_id = list_data["items"][0]["id"]
    single_res = client.get(f"/api/v1/knowledge/{first_id}")
    assert single_res.status_code == 200
    assert single_res.json()["id"] == first_id

    missing_res = client.get("/api/v1/knowledge/99999")
    assert missing_res.status_code == 404


def test_assistant_faq_retrieval_from_database(client: TestClient) -> None:
    """POST /api/v1/assistant/chat returns DB-backed FAQ reply and supporting documents."""
    response = client.post(
        "/api/v1/assistant/chat",
        json={"message": "What time is breakfast?", "session_id": "test-session-1"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["kind"] == "faq"
    assert data["retrieval_mode"] == "database_keyword_lookup"
    assert "7:00 AM to 10:00 AM" in data["reply"]
    assert len(data["supporting_documents"]) == 1
    assert data["supporting_documents"][0]["slug"] == "breakfast"


def test_assistant_unknown_information_fallback(client: TestClient) -> None:
    """Unknown amenities like swimming pool return fallback without inventing facts."""
    response = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Does the hotel have a swimming pool?"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["kind"] == "fallback"
    assert data["supporting_documents"] == []
    assert "reception" in data["reply"].lower()


def test_assistant_privacy_and_escalation_rules(client: TestClient) -> None:
    """Privacy and sensitive requests are refused or escalated safely."""
    privacy_res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Can you share another guest's room number?"},
    )
    assert privacy_res.status_code == 200
    assert privacy_res.json()["kind"] == "privacy"
    assert "can't share another guest's private information" in privacy_res.json()["reply"].lower()

    refund_res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "I want a refund for my booking."},
    )
    assert refund_res.status_code == 200
    assert refund_res.json()["kind"] == "escalation"

    booking_res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Can you confirm my reservation?"},
    )
    assert booking_res.status_code == 200
    assert booking_res.json()["kind"] == "escalation"


def test_assistant_request_validation(client: TestClient) -> None:
    """Blank or missing messages return HTTP 422 validation error."""
    empty_res = client.post("/api/v1/assistant/chat", json={"message": "   "})
    assert empty_res.status_code == 422

    missing_res = client.post("/api/v1/assistant/chat", json={})
    assert missing_res.status_code == 422


def test_housekeeping_confirmation_flow_and_persistence(
    client: TestClient, db_session: Session
) -> None:
    """Housekeeping request asks confirmation first, then persists as PENDING_STAFF_REVIEW."""
    chat_res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Can you send fresh towels to my room?"},
    )
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert chat_data["kind"] == "tool_confirmation"
    assert chat_data["pending_action"]["requires_confirmation"] is True
    assert chat_data["pending_action"]["item"] == "Extra Towels"

    create_res = client.post(
        "/api/v1/service-requests",
        json={
            "session_id": "guest-session-42",
            "request_type": chat_data["pending_action"]["request_type"],
            "item": chat_data["pending_action"]["item"],
            "quantity": chat_data["pending_action"]["quantity"],
            "description": chat_data["pending_action"]["description"],
            "guest_confirmed": True,
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["status"] == "PENDING_STAFF_REVIEW"
    assert created["guest_confirmed"] is True
    assert created["reference_code"].startswith("HK-")
    assert "not been notified automatically" in created["message"]

    db_record = db_session.execute(
        select(ServiceRequest).where(ServiceRequest.reference_code == created["reference_code"])
    ).scalar_one_or_none()
    assert db_record is not None
    assert db_record.status == "PENDING_STAFF_REVIEW"


def test_housekeeping_confirmation_validation(client: TestClient) -> None:
    """Unconfirmed or invalid service requests are rejected with clear status codes."""
    unconfirmed_res = client.post(
        "/api/v1/service-requests",
        json={
            "session_id": "guest-session-42",
            "request_type": "housekeeping",
            "item": "Extra Towels",
            "quantity": 1,
            "description": "Extra towels please",
            "guest_confirmed": False,
        },
    )
    assert unconfirmed_res.status_code == 400
    assert "explicit guest confirmation is required" in unconfirmed_res.json()["detail"].lower()

    bad_type_res = client.post(
        "/api/v1/service-requests",
        json={
            "session_id": "guest-session-42",
            "request_type": "refund",
            "item": "Refund",
            "quantity": 1,
            "description": "Issue refund",
            "guest_confirmed": True,
        },
    )
    assert bad_type_res.status_code == 400

    bad_qty_res = client.post(
        "/api/v1/service-requests",
        json={
            "session_id": "guest-session-42",
            "request_type": "housekeeping",
            "item": "Extra Towels",
            "quantity": 99,
            "description": "99 towels",
            "guest_confirmed": True,
        },
    )
    assert bad_qty_res.status_code == 422
