from uuid import uuid4

from civicdata import models  # noqa: F401
from civicdata.db import Base
from civicdata.models import Person, ReviewItem, Vote
from civicdata.resolution import resolve_person
from civicdata.validation import validate_records
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


def test_invalid_vote_creates_visible_review_item() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(
            Vote(
                entity_type="vote",
                canonical_name="Invalid fixture vote",
                motion_id=uuid4(),
                value="perhaps",
            )
        )
        session.commit()
        findings = validate_records(session)
        assert {finding.kind for finding in findings} == {"unknown_motion", "unknown_vote"}
        assert {item.kind for item in session.query(ReviewItem).all()} == {"unknown_motion", "unknown_vote"}


def test_ambiguous_person_identity_is_not_silently_merged() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(
            [
                Person(entity_type="person", canonical_name="John Smith", external_id="one"),
                Person(entity_type="person", canonical_name="John Smith", external_id="two"),
            ]
        )
        session.commit()
        resolution = resolve_person(session, "Councilmember John Smith")
        assert resolution.status == "ambiguous"
        assert session.query(ReviewItem).filter_by(kind="ambiguous_person").count() == 1
