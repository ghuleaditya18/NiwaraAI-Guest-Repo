"""Representative hotel profile and verified knowledge seed dataset."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_session_factory
from app.models.hotel import Hotel
from app.models.knowledge_document import KnowledgeDocument

HOTEL_PROFILE_SEED = {
    "name": "The Regal Crown",
    "tagline": "Your Guest Companion",
    "description": "Personal hotel guest assistance portal for stay information and concierge requests.",
    "reception_hours": "24/7",
    "check_in_time": "2:00 PM",
    "check_out_time": "11:00 AM",
    "is_active": True,
}

KNOWLEDGE_DOCUMENTS_SEED = [
    {
        "slug": "breakfast",
        "title": "Breakfast Timings",
        "category": "Dining",
        "content": "Breakfast is served from 7:00 AM to 10:00 AM.",
        "source": "hotel_operations_faq",
        "document_type": "faq",
        "chunk_index": 0,
        "chunk_metadata": {
            "section": "Dining",
            "keywords": ["breakfast", "morning meal", "dining", "eat"],
            "prompt_suggestion": "What time is breakfast?",
        },
        "is_active": True,
    },
    {
        "slug": "checkin",
        "title": "Check-in Information",
        "category": "Arrival",
        "content": "Standard check-in time begins at 2:00 PM.",
        "source": "hotel_operations_faq",
        "document_type": "faq",
        "chunk_index": 0,
        "chunk_metadata": {
            "section": "Arrival",
            "keywords": ["check-in", "check in", "checkin", "arrival", "get into my room"],
            "prompt_suggestion": "What is the check-in time?",
        },
        "is_active": True,
    },
    {
        "slug": "checkout",
        "title": "Check-out Information",
        "category": "Departure",
        "content": "Standard check-out time is 11:00 AM.",
        "source": "hotel_operations_faq",
        "document_type": "faq",
        "chunk_index": 0,
        "chunk_metadata": {
            "section": "Departure",
            "keywords": ["check-out", "check out", "checkout", "departure", "leave"],
            "prompt_suggestion": "What is the check-out time?",
        },
        "is_active": True,
    },
    {
        "slug": "wifi",
        "title": "Wi-Fi Availability",
        "category": "Connectivity",
        "content": "Complimentary Wi-Fi is available in guest rooms.",
        "source": "hotel_operations_faq",
        "document_type": "faq",
        "chunk_index": 0,
        "chunk_metadata": {
            "section": "Connectivity",
            "keywords": ["wi-fi", "wifi", "internet", "network", "wireless"],
            "prompt_suggestion": "Is Wi-Fi available?",
        },
        "is_active": True,
    },
    {
        "slug": "reception",
        "title": "Reception Availability",
        "category": "Front Desk",
        "content": "Reception is available 24/7 for guest assistance.",
        "source": "hotel_operations_faq",
        "document_type": "faq",
        "chunk_index": 0,
        "chunk_metadata": {
            "section": "Front Desk",
            "keywords": ["reception", "front desk", "night", "midnight", "24/7", "desk"],
            "prompt_suggestion": "Is reception available at night?",
        },
        "is_active": True,
    },
]


def seed_database(db: Session) -> dict[str, int]:
    """Idempotently seed the hotel profile and verified knowledge documents."""
    hotels_created = 0
    knowledge_created = 0

    existing_hotel = db.execute(
        select(Hotel).where(Hotel.name == HOTEL_PROFILE_SEED["name"])
    ).scalar_one_or_none()
    if existing_hotel is None:
        db.add(Hotel(**HOTEL_PROFILE_SEED))
        hotels_created = 1

    for entry in KNOWLEDGE_DOCUMENTS_SEED:
        existing_doc = db.execute(
            select(KnowledgeDocument).where(KnowledgeDocument.slug == entry["slug"])
        ).scalar_one_or_none()
        if existing_doc is None:
            db.add(KnowledgeDocument(**entry))
            knowledge_created += 1

    db.commit()
    return {
        "hotels_created": hotels_created,
        "knowledge_created": knowledge_created,
    }


def main() -> None:
    """CLI entry point to seed PostgreSQL."""
    session_factory = get_session_factory()
    with session_factory() as db:
        result = seed_database(db)
        print(
            f"Seed completed: {result['hotels_created']} hotel(s) created, "
            f"{result['knowledge_created']} knowledge document(s) created."
        )


if __name__ == "__main__":
    main()
