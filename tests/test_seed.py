from civicdata import models  # noqa: F401
from civicdata.db import Base
from civicdata.models import CivicEntitySource, Document, Source, Vote
from civicdata.seed import seed_phase_one
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


def test_phase_one_seed_is_idempotent_and_source_linked() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed_phase_one(session)
        seed_phase_one(session)
        assert session.query(Source).count() == 1
        assert session.query(Document).count() == 1
        assert session.query(Vote).count() == 2
        attribution = session.query(CivicEntitySource).one()
        assert attribution.document_id is not None
