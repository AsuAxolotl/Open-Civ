"""Phase 1 normalized core civic domain schema."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, ClassVar
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from civicdata.db import Base


def uid() -> Mapped[UUID]:
    return mapped_column(primary_key=True, default=uuid4)


class Timestamped:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CivicEntity(Base, Timestamped):
    __tablename__ = "civic_entities"
    id: Mapped[UUID] = uid()
    entity_type: Mapped[str] = mapped_column(String(64), index=True)
    canonical_name: Mapped[str] = mapped_column(String(512), index=True)
    external_id: Mapped[str | None] = mapped_column(String(255), index=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column("metadata", JSON, default=dict)
    __table_args__ = (UniqueConstraint("entity_type", "canonical_name", "external_id"),)


class Person(CivicEntity):
    __tablename__ = "people"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)
    preferred_name: Mapped[str | None] = mapped_column(String(255))


class Organization(CivicEntity):
    __tablename__ = "organizations"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)


class Office(CivicEntity):
    __tablename__ = "offices"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)


class Committee(CivicEntity):
    __tablename__ = "committees"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)


class Board(CivicEntity):
    __tablename__ = "boards"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)


class Meeting(CivicEntity):
    __tablename__ = "meetings"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)


class MeetingOccurrence(Base, Timestamped):
    __tablename__ = "meeting_occurrences"
    id: Mapped[UUID] = uid()
    meeting_id: Mapped[UUID] = mapped_column(ForeignKey("meetings.id"), index=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    status: Mapped[str] = mapped_column(String(32), default="scheduled")


class Agenda(CivicEntity):
    __tablename__ = "agendas"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)
    meeting_id: Mapped[UUID | None] = mapped_column(ForeignKey("meetings.id"))


class AgendaItem(CivicEntity):
    __tablename__ = "agenda_items"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)
    meeting_id: Mapped[UUID | None] = mapped_column(ForeignKey("meetings.id"), index=True)
    ordinal: Mapped[str | None] = mapped_column(String(64))


class Legislation(CivicEntity):
    __tablename__ = "legislation"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)
    identifier: Mapped[str | None] = mapped_column(String(128), index=True)
    kind: Mapped[str] = mapped_column(String(32), default="legislation")


class Ordinance(Legislation):
    __tablename__ = "ordinances"
    id: Mapped[UUID] = mapped_column(ForeignKey("legislation.id"), primary_key=True)


class Resolution(Legislation):
    __tablename__ = "resolutions"
    id: Mapped[UUID] = mapped_column(ForeignKey("legislation.id"), primary_key=True)


class Appointment(CivicEntity):
    __tablename__ = "appointments"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)
    person_id: Mapped[UUID | None] = mapped_column(ForeignKey("people.id"), index=True)
    role_entity_id: Mapped[UUID | None] = mapped_column(ForeignKey("civic_entities.id"))
    __mapper_args__: ClassVar[dict[str, Any]] = {"inherit_condition": id == CivicEntity.id}


class Election(CivicEntity):
    __tablename__ = "elections"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)
    election_date: Mapped[date | None] = mapped_column(Date)


class Motion(CivicEntity):
    __tablename__ = "motions"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)
    meeting_id: Mapped[UUID] = mapped_column(ForeignKey("meetings.id"), index=True)


class Vote(CivicEntity):
    __tablename__ = "votes"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)
    motion_id: Mapped[UUID] = mapped_column(ForeignKey("motions.id"), index=True)
    person_id: Mapped[UUID | None] = mapped_column(ForeignKey("people.id"), index=True)
    value: Mapped[str] = mapped_column(String(32))


class Service(Base, Timestamped):
    __tablename__ = "services"
    id: Mapped[UUID] = uid()
    person_id: Mapped[UUID] = mapped_column(ForeignKey("people.id"), index=True)
    role_entity_id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), index=True)
    relationship: Mapped[str] = mapped_column(String(32))
    starts_on: Mapped[date | None] = mapped_column(Date)
    ends_on: Mapped[date | None] = mapped_column(Date)
    __table_args__ = (
        CheckConstraint("relationship IN ('holds', 'serves_on')", name="valid_service_relationship"),
    )


class Source(Base, Timestamped):
    """An official public publishing location."""

    __tablename__ = "sources"
    id: Mapped[UUID] = uid()
    url: Mapped[str] = mapped_column(Text, unique=True)
    title: Mapped[str] = mapped_column(String(512))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Document(CivicEntity):
    """A logical civic document whose versions are immutable archival records."""

    __tablename__ = "documents"
    id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), primary_key=True)
    source_id: Mapped[UUID] = mapped_column(ForeignKey("sources.id"), index=True)


class CivicEntitySource(Base, Timestamped):
    """Minimal direct source attribution for Phase 1 seed data."""

    __tablename__ = "civic_entity_sources"
    id: Mapped[UUID] = uid()
    entity_id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), index=True)
    source_id: Mapped[UUID] = mapped_column(ForeignKey("sources.id"), index=True)
    document_id: Mapped[UUID | None] = mapped_column(ForeignKey("documents.id"), index=True)
    claim: Mapped[str] = mapped_column(Text)
    __table_args__ = (UniqueConstraint("entity_id", "source_id", "claim"),)


class DocumentVersion(Base, Timestamped):
    """An immutable, content-addressed archived retrieval of a document."""

    __tablename__ = "document_versions"
    id: Mapped[UUID] = uid()
    document_id: Mapped[UUID] = mapped_column(ForeignKey("documents.id"), index=True)
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    storage_key: Mapped[str] = mapped_column(Text, unique=True)
    mime_type: Mapped[str] = mapped_column(String(255))
    size_bytes: Mapped[int] = mapped_column()
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    http_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    content_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    __table_args__ = (UniqueConstraint("document_id", "sha256"),)


class SourceLocation(Base, Timestamped):
    """A precise page, section, or media offset within a source version."""

    __tablename__ = "source_locations"
    id: Mapped[UUID] = uid()
    source_id: Mapped[UUID] = mapped_column(ForeignKey("sources.id"), index=True)
    document_version_id: Mapped[UUID | None] = mapped_column(ForeignKey("document_versions.id"))
    page_number: Mapped[int | None] = mapped_column()
    section: Mapped[str | None] = mapped_column(String(512))
    timestamp_seconds: Mapped[int | None] = mapped_column()


class Evidence(Base, Timestamped):
    """An auditable factual claim supporting a civic entity."""

    __tablename__ = "evidence"
    id: Mapped[UUID] = uid()
    entity_id: Mapped[UUID] = mapped_column(ForeignKey("civic_entities.id"), index=True)
    source_location_id: Mapped[UUID] = mapped_column(ForeignKey("source_locations.id"), index=True)
    claim: Mapped[str] = mapped_column(Text)
    extraction_method: Mapped[str] = mapped_column(String(64), default="manual")
    parser_version: Mapped[str | None] = mapped_column(String(64))
    confidence: Mapped[float | None] = mapped_column()
    validation_status: Mapped[str] = mapped_column(String(32), default="unverified")


class CrawlRun(Base, Timestamped):
    """One auditable connector crawl execution."""

    __tablename__ = "crawl_runs"
    id: Mapped[UUID] = uid()
    connector_slug: Mapped[str] = mapped_column(String(128), index=True)
    status: Mapped[str] = mapped_column(String(32), default="running")
    discovered_count: Mapped[int] = mapped_column(default=0)
    ingested_count: Mapped[int] = mapped_column(default=0)
    failed_count: Mapped[int] = mapped_column(default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CrawlLog(Base, Timestamped):
    """A per-URL crawl outcome, including attempts and a safe error summary."""

    __tablename__ = "crawl_logs"
    id: Mapped[UUID] = uid()
    crawl_run_id: Mapped[UUID] = mapped_column(ForeignKey("crawl_runs.id"), index=True)
    url: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32))
    attempts: Mapped[int] = mapped_column(default=1)
    error: Mapped[str | None] = mapped_column(Text)
    http_status: Mapped[int | None] = mapped_column()


class PersonAlias(Base, Timestamped):
    """A reviewed alternate public name for a person; aliases never imply fuzzy merges."""

    __tablename__ = "person_aliases"
    id: Mapped[UUID] = uid()
    person_id: Mapped[UUID] = mapped_column(ForeignKey("people.id"), index=True)
    alias: Mapped[str] = mapped_column(String(255), unique=True)
    status: Mapped[str] = mapped_column(String(32), default="approved")


class ReviewItem(Base, Timestamped):
    """Visible administrative work item for uncertain or invalid records."""

    __tablename__ = "review_items"
    id: Mapped[UUID] = uid()
    kind: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(32), default="open", index=True)
    entity_id: Mapped[UUID | None] = mapped_column(ForeignKey("civic_entities.id"), index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    resolution_note: Mapped[str | None] = mapped_column(Text)


class AIExtraction(Base, Timestamped):
    """Auditable untrusted structured candidate output from an AI provider."""

    __tablename__ = "ai_extractions"
    id: Mapped[UUID] = uid()
    document_version_id: Mapped[UUID] = mapped_column(ForeignKey("document_versions.id"), index=True)
    provider: Mapped[str] = mapped_column(String(128))
    model: Mapped[str] = mapped_column(String(255))
    prompt_version: Mapped[str] = mapped_column(String(64))
    schema_version: Mapped[str] = mapped_column(String(64))
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    raw_output: Mapped[dict[str, Any]] = mapped_column(JSON)
    validation_status: Mapped[str] = mapped_column(String(32))
    validation_error: Mapped[str | None] = mapped_column(Text)
