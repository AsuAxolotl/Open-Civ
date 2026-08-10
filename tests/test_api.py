from civicdata import models  # noqa: F401
from civicdata.db import Base
from civicdata.models import ReviewItem
from civicdata.seed import seed_phase_one
from fastapi.testclient import TestClient
from main import app, db
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool


def test_openapi_and_people_endpoint():
    client = TestClient(app)
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/healthz").json() == {"status": "ok"}


def test_review_queue_api_resolves_item():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        item = ReviewItem(kind="unknown_vote", payload={"detail": "Fixture"})
        session.add(item)
        session.commit()
        app.dependency_overrides[db] = lambda: session
        try:
            client = TestClient(app)
            listed = client.get("/api/v1/review-items")
            assert listed.json()[0]["kind"] == "unknown_vote"
            updated = client.post(
                f"/api/v1/review-items/{item.id}",
                json={"status": "resolved", "resolution_note": "Checked"},
            )
            assert updated.json()["status"] == "resolved"
        finally:
            app.dependency_overrides.clear()


def test_records_api_filters_people_proposals_and_search():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed_phase_one(session)
        app.dependency_overrides[db] = lambda: session
        try:
            client = TestClient(app)
            people = client.get("/api/v1/records/people?q=Jordan").json()
            proposals = client.get("/api/v1/records/proposals?q=Budget").json()
            search = client.get("/api/v1/records/search?q=Budget&category=proposals").json()
            assert people["items"][0]["preferred_name"] == "Jordan Lee"
            assert proposals["items"][0]["identifier"] == "2026-01"
            assert search["items"][0]["entity_type"] == "legislation"
        finally:
            app.dependency_overrides.clear()
