"""Small deterministic dataset for a new local Open Civic installation."""

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from civicdata.models import (
    CivicEntitySource,
    Committee,
    Document,
    Legislation,
    Meeting,
    Motion,
    Office,
    Person,
    Service,
    Source,
    Vote,
)


def seed_phase_one(session: Session) -> None:
    """Insert the same demonstrative municipal records on every invocation."""
    source = session.query(Source).filter_by(url="https://example.gov/meetings/2026-01-15").one_or_none()
    if source is not None:
        return

    source = Source(
        url="https://example.gov/meetings/2026-01-15",
        title="Example City Council meeting minutes",
        published_at=datetime(2026, 1, 16, tzinfo=UTC),
    )
    person = Person(entity_type="person", canonical_name="Jordan Lee", preferred_name="Jordan Lee")
    office = Office(entity_type="office", canonical_name="City Council Member")
    committee = Committee(entity_type="committee", canonical_name="Finance Committee")
    meeting = Meeting(
        entity_type="meeting",
        canonical_name="City Council regular meeting — 2026-01-15",
        scheduled_at=datetime(2026, 1, 15, 18, tzinfo=UTC),
    )
    legislation = Legislation(
        entity_type="legislation", canonical_name="Budget Ordinance 2026-01", identifier="2026-01"
    )
    session.add_all([source, person, office, committee, meeting, legislation])
    session.flush()

    motion = Motion(
        entity_type="motion", canonical_name="Adopt Budget Ordinance 2026-01", meeting_id=meeting.id
    )
    document = Document(
        entity_type="document", canonical_name="January 15, 2026 meeting minutes", source_id=source.id
    )
    session.add_all([motion, document])
    session.flush()

    session.add_all(
        [
            Service(person_id=person.id, role_entity_id=office.id, relationship="holds"),
            Service(person_id=person.id, role_entity_id=committee.id, relationship="serves_on"),
            Vote(
                entity_type="vote",
                canonical_name="Jordan Lee vote on Budget Ordinance 2026-01",
                motion_id=motion.id,
                person_id=person.id,
                value="yes",
            ),
            Vote(
                entity_type="vote",
                canonical_name="Recorded vote total on Budget Ordinance 2026-01",
                motion_id=motion.id,
                value="passed",
            ),
            CivicEntitySource(
                entity_id=motion.id,
                source_id=source.id,
                document_id=document.id,
                claim="The council adopted Budget Ordinance 2026-01.",
            ),
        ]
    )
    session.commit()
