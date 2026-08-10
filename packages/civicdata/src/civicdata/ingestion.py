"""Independently testable Phase 2 document ingest stage."""

from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.orm import Session

from civicdata.archive import FilesystemRawStore
from civicdata.models import Document, DocumentVersion, Source, SourceLocation


def ingest_document(
    session: Session,
    *,
    source_url: str,
    title: str,
    content: bytes,
    mime_type: str,
    archive_root: Path,
    http_metadata: Mapping[str, str] | None = None,
    content_metadata: Mapping[str, str] | None = None,
) -> DocumentVersion:
    """Archive one retrieval and return an existing version for duplicate bytes."""
    source = session.query(Source).filter_by(url=source_url).one_or_none()
    if source is None:
        source = Source(url=source_url, title=title)
        session.add(source)
        session.flush()
    document = session.query(Document).filter_by(source_id=source.id).one_or_none()
    if document is None:
        document = Document(entity_type="document", canonical_name=title, source_id=source.id)
        session.add(document)
        session.flush()

    archived = FilesystemRawStore(archive_root).archive(content)
    existing = session.query(DocumentVersion).filter_by(document_id=document.id, sha256=archived.sha256).one_or_none()
    if existing is not None:
        return existing

    version = DocumentVersion(
        document_id=document.id,
        sha256=archived.sha256,
        storage_key=archived.storage_key,
        mime_type=mime_type,
        size_bytes=archived.size_bytes,
        retrieved_at=datetime.now(UTC),
        http_metadata=dict(http_metadata or {}),
        content_metadata=dict(content_metadata or {}),
    )
    session.add(version)
    session.flush()
    session.add(SourceLocation(source_id=source.id, document_version_id=version.id))
    session.commit()
    return version
