"""Read-only, integration-friendly access to public civic records."""

from collections.abc import Iterable
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import or_
from sqlalchemy.orm import Session

from civicdata.models import (
    AgendaItem,
    Board,
    CivicEntity,
    Committee,
    Document,
    Legislation,
    Meeting,
    Motion,
    Office,
    Organization,
    Person,
    Vote,
)

RECORD_CATEGORIES: dict[str, tuple[str, ...]] = {
    "people": ("person",),
    "meetings": ("meeting",),
    "proposals": ("legislation", "ordinance", "resolution"),
    "votes": ("vote",),
    "motions": ("motion",),
    "documents": ("document",),
    "committees": ("committee",),
    "boards": ("board",),
    "organizations": ("organization",),
    "offices": ("office",),
}

ENTITY_MODELS = {
    "person": Person,
    "meeting": Meeting,
    "legislation": Legislation,
    "ordinance": Legislation,
    "resolution": Legislation,
    "vote": Vote,
    "motion": Motion,
    "document": Document,
    "committee": Committee,
    "board": Board,
    "organization": Organization,
    "office": Office,
    "agenda_item": AgendaItem,
}


def records_for(
    session: Session,
    category: str,
    *,
    query: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[CivicEntity]:
    """Return a bounded, name-searchable public-record category."""
    entity_types = RECORD_CATEGORIES.get(category)
    if entity_types is None:
        raise ValueError(f"Unknown record category: {category}")
    statement = session.query(CivicEntity).filter(CivicEntity.entity_type.in_(entity_types))
    if query and query.strip():
        pattern = f"%{query.strip()}%"
        statement = statement.filter(CivicEntity.canonical_name.ilike(pattern))
    return statement.order_by(CivicEntity.canonical_name).offset(offset).limit(limit).all()


def search_records(
    session: Session,
    query: str,
    *,
    categories: Iterable[str] | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[CivicEntity]:
    """Search public entity names across selected integration categories."""
    selected = tuple(categories or RECORD_CATEGORIES.keys())
    entity_types = tuple(
        entity_type for category in selected for entity_type in RECORD_CATEGORIES.get(category, ())
    )
    if not entity_types:
        raise ValueError("At least one known record category is required")
    pattern = f"%{query.strip()}%"
    return (
        session.query(CivicEntity)
        .filter(CivicEntity.entity_type.in_(entity_types))
        .filter(or_(CivicEntity.canonical_name.ilike(pattern), CivicEntity.external_id.ilike(pattern)))
        .order_by(CivicEntity.canonical_name)
        .offset(offset)
        .limit(limit)
        .all()
    )


def record_payload(entity: CivicEntity, session: Session | None = None) -> dict[str, object]:
    """Serialize stable common fields plus safely available domain attributes."""
    payload: dict[str, object] = {
        "id": str(entity.id),
        "entity_type": entity.entity_type,
        "canonical_name": entity.canonical_name,
        "metadata": entity.metadata_ or {},
    }
    detail = session.get(ENTITY_MODELS[entity.entity_type], entity.id) if session else entity
    for attribute in (
        "preferred_name",
        "scheduled_at",
        "identifier",
        "kind",
        "ordinal",
        "value",
        "meeting_id",
        "motion_id",
        "person_id",
        "source_id",
    ):
        value = getattr(detail, attribute, None)
        if isinstance(value, UUID):
            value = str(value)
        if isinstance(value, (datetime, date)):
            value = value.isoformat()
        if value is not None:
            payload[attribute] = value
    return payload
