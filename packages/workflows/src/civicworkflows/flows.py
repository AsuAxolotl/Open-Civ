"""Prefect flows composed from independently retryable civic pipeline tasks."""

from collections.abc import Mapping
from pathlib import Path
from uuid import UUID

from civicconnectors.base import GovernmentConnector
from civicdata.archive import FilesystemRawStore
from civicdata.crawling import CrawlService, Fetcher
from civicdata.ingestion import ingest_document
from civicdata.models import DocumentVersion
from civicdata.validation import ValidationFinding, validate_records
from civicextraction.rules import ParsedDocument, RuleBasedExtractor
from prefect import flow, task
from sqlalchemy.orm import Session


@task(retries=2, retry_delay_seconds=1)
def crawl_task(
    session: Session, connector: GovernmentConnector, fetcher: Fetcher, archive_root: Path
) -> str:
    return str(CrawlService(session, archive_root).run(connector, fetcher).id)


@task(retries=2, retry_delay_seconds=1)
def ingest_task(
    session: Session,
    source_url: str,
    title: str,
    content: bytes,
    mime_type: str,
    archive_root: Path,
    http_metadata: Mapping[str, str] | None = None,
) -> str:
    version = ingest_document(
        session,
        source_url=source_url,
        title=title,
        content=content,
        mime_type=mime_type,
        archive_root=archive_root,
        http_metadata=http_metadata,
    )
    return str(version.id)


@task(retries=1, retry_delay_seconds=1)
def extract_task(text: str) -> ParsedDocument:
    return RuleBasedExtractor().extract(text)


@task(retries=1, retry_delay_seconds=1)
def validate_task(session: Session) -> list[ValidationFinding]:
    return validate_records(session)


@task
def index_task(entity_ids: list[UUID]) -> int:
    """Stable indexing seam; Phase 12 supplies the concrete search provider."""
    return len(entity_ids)


@task(retries=1, retry_delay_seconds=1)
def reprocess_task(session: Session, version_id: UUID, archive_root: Path) -> ParsedDocument:
    """Re-extract an archived version without crawling or redownloading it."""
    version = session.get(DocumentVersion, version_id)
    if version is None:
        raise ValueError(f"Unknown document version: {version_id}")
    content = FilesystemRawStore(archive_root).read(version.storage_key)
    return RuleBasedExtractor().extract(content.decode("utf-8", errors="replace"))


@flow(name="open-civic-document-pipeline")
def document_pipeline_flow(
    session: Session,
    source_url: str,
    title: str,
    content: bytes,
    mime_type: str,
    archive_root: Path,
) -> tuple[str, ParsedDocument, list[ValidationFinding]]:
    version_id = ingest_task(session, source_url, title, content, mime_type, archive_root)
    parsed = extract_task(content.decode("utf-8", errors="replace"))
    findings = validate_task(session)
    return version_id, parsed, findings


@flow(name="open-civic-reprocess")
def reprocess_flow(session: Session, version_id: UUID, archive_root: Path) -> ParsedDocument:
    return reprocess_task(session, version_id, archive_root)
