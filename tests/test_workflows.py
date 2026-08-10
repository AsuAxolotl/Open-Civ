from pathlib import Path

from civicdata import models  # noqa: F401
from civicdata.db import Base
from civicworkflows.flows import (
    extract_task,
    index_task,
    ingest_task,
    reprocess_task,
    validate_task,
)
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


def test_prefect_tasks_are_independently_callable_and_retryable(tmp_path: Path) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        version_id = ingest_task.fn(
            session,
            "https://fixtures.example.gov/workflow-minutes",
            "Workflow minutes",
            b"Council Member | Vote\nJordan Lee | Yes\n",
            "text/plain",
            tmp_path,
        )
        parsed = reprocess_task.fn(session, __import__("uuid").UUID(version_id), tmp_path)
        assert parsed.votes[0].value == "yes"
        assert extract_task.fn("1. Call to order").agenda_items == ["Call to order"]
        assert index_task.fn([]) == 0
        assert validate_task.fn(session) == []
    assert ingest_task.retries == 2
    assert reprocess_task.retries == 1
