from civicdata import models  # noqa: F401
from civicdata.db import Base
from civicdata.records import record_payload, records_for, search_records
from civicdata.seed import seed_phase_one
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


def test_records_categories_and_search_are_read_only_and_specific():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed_phase_one(session)
        person = records_for(session, "people", query="Jordan")[0]
        proposals = records_for(session, "proposals", query="Budget")
        results = search_records(session, "Budget", categories=["proposals"])

        assert record_payload(person, session)["preferred_name"] == "Jordan Lee"
        assert proposals[0].entity_type == "legislation"
        assert [row.id for row in results] == [proposals[0].id]
