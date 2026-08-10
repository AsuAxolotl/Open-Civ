"""Persist deterministic extraction output only with source-location evidence."""

from uuid import UUID

from civicdata.models import Evidence, Person, SourceLocation, Vote
from sqlalchemy.orm import Session

from civicextraction.rules import ParsedVote


def persist_votes(
    session: Session,
    *,
    votes: list[ParsedVote],
    motion_id: UUID,
    source_location_id: UUID,
    parser_version: str,
) -> list[Vote]:
    """Create votes and source-grounded evidence. Callers supply a known motion and location."""
    if session.get(SourceLocation, source_location_id) is None:
        raise ValueError("A valid source location is required for extracted facts")
    persisted: list[Vote] = []
    for parsed in votes:
        person = session.query(Person).filter_by(canonical_name=parsed.person_name).one_or_none()
        if person is None:
            person = Person(
                entity_type="person", canonical_name=parsed.person_name, preferred_name=parsed.person_name
            )
            session.add(person)
            session.flush()
        vote = Vote(
            entity_type="vote",
            canonical_name=f"{person.canonical_name} vote on motion {motion_id}",
            motion_id=motion_id,
            person_id=person.id,
            value=parsed.value,
        )
        session.add(vote)
        session.flush()
        session.add(
            Evidence(
                entity_id=vote.id,
                source_location_id=source_location_id,
                claim=f"{person.canonical_name} voted {parsed.value.upper()}.",
                extraction_method="rule_parser",
                parser_version=parser_version,
                confidence=1.0,
                validation_status="unverified",
            )
        )
        persisted.append(vote)
    session.commit()
    return persisted
