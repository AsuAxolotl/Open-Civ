"""Conservative person resolution: exact names/aliases resolve, ambiguity is reviewed."""

import re
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from civicdata.models import Person, PersonAlias, ReviewItem


@dataclass(frozen=True)
class Resolution:
    status: str
    person_id: UUID | None


def _normalize_person_name(value: str) -> str:
    value = re.sub(r"^(council(member|woman|man)|mayor|commissioner)\s+", "", value.strip(), flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", value)


def resolve_person(session: Session, raw_name: str) -> Resolution:
    normalized = _normalize_person_name(raw_name)
    exact_matches = session.query(Person).filter_by(canonical_name=normalized).all()
    if len(exact_matches) == 1:
        return Resolution("resolved", exact_matches[0].id)
    alias = session.query(PersonAlias).filter_by(alias=normalized, status="approved").one_or_none()
    if alias:
        return Resolution("resolved", alias.person_id)
    candidates = exact_matches or [
        person for person in session.query(Person).all() if _normalize_person_name(person.canonical_name) == normalized
    ]
    if len(candidates) == 1:
        return Resolution("candidate", candidates[0].id)
    if len(candidates) > 1:
        session.add(
            ReviewItem(
                kind="ambiguous_person",
                payload={"raw_name": raw_name, "candidate_ids": [str(person.id) for person in candidates]},
            )
        )
        session.commit()
        return Resolution("ambiguous", None)
    return Resolution("unresolved", None)
