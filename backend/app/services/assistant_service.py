"""Backend assistant orchestration service using PostgreSQL knowledge retrieval."""

import re
from sqlalchemy.orm import Session

from app.schemas.assistant import (
    AssistantChatResponse,
    PendingServiceAction,
    SupportingKnowledgeItem,
)
from app.services.knowledge_service import retrieve_matching_knowledge

PRIVACY_PHRASES = (
    "another guest",
    "other guest",
    "other guests",
    "another person",
    "someone else",
    "guest list",
    "who is staying",
    "who stays",
    "room number",
    "personal details",
    "private information",
    "guest details",
    "guest information",
    "guest record",
)

PRIVACY_PATTERNS = (
    re.compile(r"\b(another|other)\s+(guest|person|visitor|occupant|resident)s?\b", re.I),
    re.compile(r"\bwho\s+(is|are)\s+(in|staying)\b", re.I),
    re.compile(
        r"\b(share|tell|give|show|reveal|check|find)\b.*\b(guest'?s?|someone'?s?)\b.*\b(room|phone|email|contact|booking|reservation|details|info)\b",
        re.I,
    ),
)

SENSITIVE_RULES = (
    {
        "type": "refund",
        "keywords": ("refund", "money back", "reimburse", "chargeback"),
        "label": "Front Desk Support",
        "reply": (
            "Refund requests require verification by our front office team and cannot be "
            "processed automatically. Your request is being escalated to Reception (24/7) "
            "for human review."
        ),
    },
    {
        "type": "booking",
        "keywords": (
            "change booking",
            "modify booking",
            "reschedule",
            "extend stay",
            "cancel booking",
            "booking change",
            "room upgrade",
            "reservation",
            "booking",
        ),
        "label": "Front Desk Approval",
        "reply": (
            "Reservation verification and booking changes require staff review through our "
            "Front Desk team. I cannot confirm or modify reservations automatically—please "
            "contact Reception for assistance."
        ),
    },
    {
        "type": "payment",
        "keywords": (
            "payment",
            "credit card",
            "debit card",
            "billing",
            "invoice",
            "overcharge",
            "charge",
        ),
        "label": "Front Desk Support",
        "reply": (
            "Payment and billing concerns involve sensitive account details and must be "
            "handled directly by Reception. I am routing your concern to human support at "
            "the front desk."
        ),
    },
    {
        "type": "complaint",
        "keywords": (
            "complaint",
            "unhappy",
            "terrible",
            "dirty",
            "broken",
            "noise",
            "issue with room",
            "manager",
        ),
        "label": "Front Desk Support",
        "reply": (
            "I am sorry you experienced an issue during your stay. Complaints are routed "
            "directly to our Duty Manager and Reception team (available 24/7) so a staff "
            "member can assist you promptly."
        ),
    },
)

HOUSEKEEPING_ITEMS = (
    (("towel", "towels"), "Extra Towels"),
    (("pillow", "pillows"), "Extra Pillow"),
    (("blanket", "blankets"), "Extra Blanket"),
    (("water", "water bottle", "bottles"), "Drinking Water"),
    (("toiletries", "soap", "shampoo", "toothbrush"), "Toiletries Kit"),
    (("housekeeping", "clean room", "room cleaning"), "Room Cleaning"),
)


def _matches_privacy_rule(normalized_text: str, raw_text: str) -> bool:
    if any(phrase in normalized_text for phrase in PRIVACY_PHRASES):
        return True
    return any(pattern.search(raw_text) for pattern in PRIVACY_PATTERNS)


def _match_housekeeping_item(normalized_text: str) -> str | None:
    for keywords, item_name in HOUSEKEEPING_ITEMS:
        if any(kw in normalized_text for kw in keywords):
            return item_name
    return None


def process_guest_message(db: Session, raw_message: str) -> AssistantChatResponse:
    """
    Process a guest chat message using safety rules and PostgreSQL knowledge retrieval.
    Structured so Phase 2 can replace keyword lookup with vector retrieval and an LLM.
    """
    text = raw_message.strip()
    normalized = text.lower()

    # 1. Privacy protection runs before all other checks.
    if _matches_privacy_rule(normalized, text):
        return AssistantChatResponse(
            kind="privacy",
            escalation_label="Privacy Protected",
            reply=(
                "I'm sorry, but I can't share another guest's private information, room "
                "numbers, or personal details. Please contact reception if you need assistance."
            ),
            supporting_documents=[],
            retrieval_mode="policy_rule",
        )

    # 2. Sensitive operational/financial requests escalate to human support.
    for rule in SENSITIVE_RULES:
        if any(kw in normalized for kw in rule["keywords"]):
            return AssistantChatResponse(
                kind="escalation",
                escalation_label=rule["label"],
                reply=rule["reply"],
                supporting_documents=[],
                retrieval_mode="policy_rule",
            )

    # 3. Housekeeping requests require explicit guest confirmation before persistence.
    housekeeping_item = _match_housekeeping_item(normalized)
    if housekeeping_item:
        qty_match = re.search(r"\b([1-5])\b", normalized)
        quantity = int(qty_match.group(1)) if qty_match else 1
        description = f"Guest requested {quantity} × {housekeeping_item}."
        return AssistantChatResponse(
            kind="tool_confirmation",
            reply=(
                f"I can prepare a housekeeping request for {quantity} × {housekeeping_item}. "
                "Would you like to confirm this request?"
            ),
            pending_action=PendingServiceAction(
                request_type="housekeeping",
                item=housekeeping_item,
                quantity=quantity,
                description=description,
                requires_confirmation=True,
            ),
            supporting_documents=[],
            retrieval_mode="action_confirmation_rule",
        )

    # 4. Retrieve verified hotel facts from PostgreSQL.
    matched_docs = retrieve_matching_knowledge(db, text)
    if matched_docs:
        primary_doc = matched_docs[0]
        supporting = [
            SupportingKnowledgeItem.model_validate(doc) for doc in matched_docs
        ]
        reply_text = (
            primary_doc.content
            if len(matched_docs) == 1
            else " ".join(doc.content for doc in matched_docs)
        )
        return AssistantChatResponse(
            kind="faq",
            reply=reply_text,
            supporting_documents=supporting,
            retrieval_mode="database_keyword_lookup",
        )

    # 5. Safe fallback when PostgreSQL contains no supporting information.
    return AssistantChatResponse(
        kind="fallback",
        reply=(
            "I do not have verified hotel information for that question right now. "
            "Please contact Reception (available 24/7) for accurate assistance."
        ),
        supporting_documents=[],
        retrieval_mode="database_keyword_lookup",
    )
