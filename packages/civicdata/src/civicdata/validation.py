"""Explicit validation that routes uncertainty into the human review queue."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from civicdata.models import Evidence, Motion, ReviewItem, Service, Vote


@dataclass(frozen=True)
class ValidationFinding:
    kind: str
    entity_id: UUID | None
    detail: str


def validate_records(session: Session) -> list[ValidationFinding]:
    findings: list[ValidationFinding] = []
    valid_votes = {"yes", "no", "abstain", "passed", "failed"}
    for vote in session.query(Vote).all():
        if session.get(Motion, vote.motion_id) is None:
            findings.append(ValidationFinding("unknown_motion", vote.id, "Vote references no motion."))
        if vote.value.lower() not in valid_votes:
            findings.append(ValidationFinding("unknown_vote", vote.id, f"Unrecognized vote: {vote.value}"))
    for service in session.query(Service).all():
        if service.starts_on and service.ends_on and service.starts_on > service.ends_on:
            findings.append(ValidationFinding("invalid_service_period", None, "Service end precedes start."))
    for evidence in session.query(Evidence).all():
        if evidence.source_location_id is None:
            findings.append(ValidationFinding("missing_provenance", evidence.entity_id, "Evidence has no source location."))
    for finding in findings:
        _enqueue(session, finding)
    session.commit()
    return findings


def _enqueue(session: Session, finding: ValidationFinding) -> None:
    exists = session.query(ReviewItem).filter_by(kind=finding.kind, entity_id=finding.entity_id, status="open").first()
    if exists is None:
        session.add(ReviewItem(kind=finding.kind, entity_id=finding.entity_id, payload={"detail": finding.detail}))
