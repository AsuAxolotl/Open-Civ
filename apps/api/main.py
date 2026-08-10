from uuid import UUID

from civicdata.db import session_scope
from civicdata.models import CivicEntity, Document, Evidence, ReviewItem, Source, SourceLocation
from civicdata.records import RECORD_CATEGORIES, record_payload, records_for, search_records
from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

app = FastAPI(title="Open Civic API", version="0.1.0")

def db():
    yield from session_scope()

class EntityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    entity_type: str
    canonical_name: str

class Page(BaseModel):
    items: list[EntityOut]
    limit: int
    offset: int


class RecordOut(BaseModel):
    id: UUID
    entity_type: str
    canonical_name: str
    metadata: dict
    preferred_name: str | None = None
    scheduled_at: str | None = None
    identifier: str | None = None
    kind: str | None = None
    ordinal: str | None = None
    value: str | None = None
    meeting_id: str | None = None
    motion_id: str | None = None
    person_id: str | None = None
    source_id: str | None = None


class RecordPage(BaseModel):
    items: list[RecordOut]
    limit: int
    offset: int


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    url: str
    title: str


class DocumentOut(EntityOut):
    source_id: UUID


class ReviewItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    kind: str
    status: str
    entity_id: UUID | None
    payload: dict
    resolution_note: str | None


class ReviewResolution(BaseModel):
    status: str
    resolution_note: str | None = None

def entities(entity_type: str):
    def route(
        q: str | None = Query(None, max_length=200),
        limit: int = Query(20, ge=1, le=100),
        offset: int = Query(0, ge=0),
        session: Session = Depends(db),
    ) -> Page:
        query = session.query(CivicEntity).filter_by(entity_type=entity_type)
        if q and q.strip():
            query = query.filter(CivicEntity.canonical_name.ilike(f"%{q.strip()}%"))
        rows = query.order_by(CivicEntity.canonical_name).offset(offset).limit(limit).all()
        return Page(items=rows, limit=limit, offset=offset)
    return route

for path, type_ in [("people", "person"), ("organizations", "organization"), ("offices", "office"), ("committees", "committee"), ("boards", "board"), ("meetings", "meeting"), ("agenda-items", "agenda_item"), ("legislation", "legislation"), ("ordinances", "ordinance"), ("resolutions", "resolution"), ("motions", "motion"), ("votes", "vote")]:
    app.add_api_route(f"/api/v1/{path}", entities(type_), methods=["GET"], response_model=Page, tags=[path])


@app.get("/api/v1/records/search", response_model=RecordPage, tags=["records"])
def search(
    q: str = Query(..., min_length=1, max_length=200),
    category: list[str] = Query(default=[]),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(db),
) -> RecordPage:
    invalid = set(category) - set(RECORD_CATEGORIES)
    if invalid:
        raise HTTPException(422, f"Unknown record category: {min(invalid)}")
    rows = search_records(session, q, categories=category or None, limit=limit, offset=offset)
    return RecordPage(items=[record_payload(row, session) for row in rows], limit=limit, offset=offset)


@app.get("/api/v1/records/{category}", response_model=RecordPage, tags=["records"])
def records(
    category: str,
    q: str | None = Query(None, max_length=200),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(db),
) -> RecordPage:
    try:
        rows = records_for(session, category, query=q, limit=limit, offset=offset)
    except ValueError as error:
        raise HTTPException(404, str(error)) from error
    return RecordPage(items=[record_payload(row, session) for row in rows], limit=limit, offset=offset)


@app.get("/api/v1/documents", response_model=list[DocumentOut])
def documents(session: Session = Depends(db)) -> list[Document]:
    return session.query(Document).order_by(Document.created_at.desc()).limit(100).all()


@app.get("/api/v1/sources", response_model=list[SourceOut])
def sources(session: Session = Depends(db)) -> list[Source]:
    return session.query(Source).order_by(Source.created_at.desc()).limit(100).all()


@app.get("/api/v1/provenance/{entity_id}")
def provenance(entity_id: UUID, session: Session = Depends(db)) -> list[dict]:
    rows = session.query(Evidence).filter_by(entity_id=entity_id).all()
    result = []
    for row in rows:
        location = session.get(SourceLocation, row.source_location_id)
        source = session.get(Source, location.source_id) if location else None
        result.append(
            {
                "id": str(row.id),
                "claim": row.claim,
                "validation_status": row.validation_status,
                "source_location_id": str(row.source_location_id),
                "source_url": source.url if source else None,
                "source_title": source.title if source else None,
                "page_number": location.page_number if location else None,
            }
        )
    return result


@app.get("/api/v1/review-items", response_model=list[ReviewItemOut])
def review_items(status: str = "open", session: Session = Depends(db)) -> list[ReviewItem]:
    return session.query(ReviewItem).filter_by(status=status).order_by(ReviewItem.created_at).limit(100).all()


@app.post("/api/v1/review-items/{item_id}", response_model=ReviewItemOut)
def resolve_review_item(
    item_id: UUID, update: ReviewResolution, session: Session = Depends(db)
) -> ReviewItem:
    item = session.get(ReviewItem, item_id)
    if item is None:
        raise HTTPException(404, "Review item not found")
    item.status = update.status
    item.resolution_note = update.resolution_note
    session.commit()
    session.refresh(item)
    return item

@app.get("/api/v1/people/{entity_id}", response_model=EntityOut)
@app.get("/api/v1/meetings/{entity_id}", response_model=EntityOut)
def entity(entity_id: UUID, session: Session = Depends(db)) -> CivicEntity:
    row = session.get(CivicEntity, entity_id)
    if row is None: raise HTTPException(404, "Civic entity not found")
    return row

@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
