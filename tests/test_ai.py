from pathlib import Path

import pytest
from civicai.extractor import (
    AIExtractionDisabled,
    AIExtractor,
    AIProvider,
    AISettings,
    InvalidAIOutput,
)
from civicdata import models  # noqa: F401
from civicdata.db import Base
from civicdata.ingestion import ingest_document
from civicdata.models import AIExtraction, Vote
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


class FixtureProvider(AIProvider):
    provider_name = "fixture-local"
    model_name = "fixture-model"

    def __init__(self, output: dict) -> None:
        self.output = output

    def extract(self, text: str, *, prompt_version: str) -> dict:
        return self.output


def document_version(session: Session, root: Path):
    return ingest_document(
        session,
        source_url="https://fixtures.example.gov/ai",
        title="AI fixture",
        content=b"minutes",
        mime_type="text/plain",
        archive_root=root,
    )


def test_ai_candidate_is_audited_but_does_not_write_civic_facts(tmp_path: Path) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        version = document_version(session, tmp_path)
        output = AIExtractor(
            FixtureProvider({"people": ["Jordan Lee"], "votes": [{"person_name": "Jordan Lee", "value": "yes"}]}),
            AISettings(enabled=True),
        ).extract(session, document_version_id=version.id, text="minutes", prompt_version="v1")
        assert output.votes[0].value == "yes"
        assert session.query(AIExtraction).one().validation_status == "candidate"
        assert session.query(Vote).count() == 0


def test_invalid_or_disabled_ai_never_becomes_a_record(tmp_path: Path) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        version = document_version(session, tmp_path)
        disabled = AIExtractor(FixtureProvider({}), AISettings(enabled=False))
        with pytest.raises(AIExtractionDisabled):
            disabled.extract(session, document_version_id=version.id, text="minutes", prompt_version="v1")
        invalid = AIExtractor(FixtureProvider({"votes": [{"value": "yes"}]}), AISettings(enabled=True))
        with pytest.raises(InvalidAIOutput):
            invalid.extract(session, document_version_id=version.id, text="minutes", prompt_version="v1")
        assert session.query(AIExtraction).one().validation_status == "invalid"
