from pathlib import Path

import pytest
from civicdata import models  # noqa: F401
from civicdata.db import Base
from civicdata.ingestion import ingest_document
from civicdata.models import Evidence, Meeting, Motion, SourceLocation, Vote
from civicextraction.persistence import persist_votes
from civicextraction.rules import RuleBasedExtractor
from civicextraction.text import extract_text, ocr_pdf
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

FIXTURES = Path(__file__).parent / "fixtures"


def test_rule_based_extraction_handles_vote_table_agenda_and_ordinance() -> None:
    parser = RuleBasedExtractor()
    votes = parser.extract((FIXTURES / "vote_table.html").read_text())
    agenda = parser.extract((FIXTURES / "agenda.txt").read_text())
    ordinance = parser.extract((FIXTURES / "ordinance.txt").read_text())
    assert [(vote.person_name, vote.value) for vote in votes.votes] == [
        ("Jordan Lee", "yes"),
        ("Casey Morgan", "no"),
    ]
    assert agenda.agenda_items == ["Call to order", "Adopt Budget Ordinance 2026-01"]
    assert ordinance.ordinance_ids == ["2026-01"]


def test_rule_extraction_persists_votes_with_provenance(tmp_path: Path) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        version = ingest_document(
            session,
            source_url="https://fixtures.example.gov/minutes",
            title="Fixture minutes",
            content=(FIXTURES / "vote_table.html").read_bytes(),
            mime_type="text/html",
            archive_root=tmp_path,
        )
        location = session.query(SourceLocation).filter_by(document_version_id=version.id).one()
        meeting = Meeting(entity_type="meeting", canonical_name="Fixture meeting")
        session.add(meeting)
        session.flush()
        motion = Motion(entity_type="motion", canonical_name="Fixture motion", meeting_id=meeting.id)
        session.add(motion)
        session.flush()
        parsed = RuleBasedExtractor().extract((FIXTURES / "vote_table.html").read_text())
        persist_votes(
            session,
            votes=parsed.votes,
            motion_id=motion.id,
            source_location_id=location.id,
            parser_version="0.1.0",
        )
        assert session.query(Vote).count() == 2
        evidence = session.query(Evidence).all()
        assert len(evidence) == 2
        assert all(record.extraction_method == "rule_parser" for record in evidence)


def test_text_extraction_and_ocr_dependency_boundary(tmp_path: Path) -> None:
    assert "council adopted" in extract_text(FIXTURES / "meeting_minutes.txt").lower()
    with pytest.raises(RuntimeError, match="OCRmyPDF"):
        ocr_pdf(tmp_path / "scanned.pdf", tmp_path / "output.pdf")
