from pathlib import Path

from civicdata import models  # noqa: F401
from civicdata.archive import FilesystemRawStore
from civicdata.db import Base
from civicdata.ingestion import ingest_document
from civicdata.models import DocumentVersion, SourceLocation
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


def test_ingest_archives_bytes_and_deduplicates_versions(tmp_path: Path) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    content = (Path(__file__).parent / "fixtures" / "meeting_minutes.txt").read_bytes()
    with Session(engine) as session:
        first = ingest_document(
            session,
            source_url="https://example.gov/minutes/2026-01-15",
            title="January 15 meeting minutes",
            content=content,
            mime_type="text/plain",
            archive_root=tmp_path / "archive",
            http_metadata={"etag": "example-etag"},
        )
        second = ingest_document(
            session,
            source_url="https://example.gov/minutes/2026-01-15",
            title="January 15 meeting minutes",
            content=content,
            mime_type="text/plain",
            archive_root=tmp_path / "archive",
        )
        assert first.id == second.id
        assert session.query(DocumentVersion).count() == 1
        assert session.query(SourceLocation).count() == 1
        assert FilesystemRawStore(tmp_path / "archive").read(first.storage_key) == content


def test_changed_document_creates_another_version(tmp_path: Path) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        initial = ingest_document(
            session, source_url="https://example.gov/a", title="Minutes", content=b"original",
            mime_type="text/plain", archive_root=tmp_path,
        )
        changed = ingest_document(
            session, source_url="https://example.gov/a", title="Minutes", content=b"revised",
            mime_type="text/plain", archive_root=tmp_path,
        )
        assert initial.sha256 != changed.sha256
        assert session.query(DocumentVersion).count() == 2
