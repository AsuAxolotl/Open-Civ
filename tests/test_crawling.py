from collections.abc import Iterable
from pathlib import Path

from civicconnectors.athens_ga import AthensClarkeConnector
from civicconnectors.base import DiscoveredDocument, GovernmentConnector
from civicconnectors.config import load_connector_config
from civicdata import models  # noqa: F401
from civicdata.crawling import CrawlService, FetchResponse
from civicdata.db import Base
from civicdata.models import CrawlLog, CrawlRun, DocumentVersion
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


class FixtureConnector(GovernmentConnector):
    slug = "fixture-city"

    def __init__(self, documents: list[DiscoveredDocument]) -> None:
        self.documents = documents

    def discover_documents(self) -> Iterable[DiscoveredDocument]:
        return self.documents


class ScriptedFetcher:
    def __init__(self, responses: dict[str, list[FetchResponse | OSError]]) -> None:
        self.responses = responses
        self.calls: list[str] = []

    def fetch(self, url: str) -> FetchResponse:
        self.calls.append(url)
        response = self.responses[url].pop(0)
        if isinstance(response, OSError):
            raise response
        return response


def response(content: bytes) -> FetchResponse:
    return FetchResponse(content=content, mime_type="text/plain", status_code=200, headers={})


def test_crawl_deduplicates_retries_and_records_logs(tmp_path: Path) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    url = "https://fixtures.example.gov/minutes"
    connector = FixtureConnector([
        DiscoveredDocument(url=url, kind="meetings", title="Minutes"),
        DiscoveredDocument(url=url, kind="meetings", title="Minutes"),
    ])
    fetcher = ScriptedFetcher({url: [OSError("temporary"), response(b"minutes")]})
    with Session(engine) as session:
        run = CrawlService(session, tmp_path, retry_attempts=2).run(connector, fetcher)
        assert run.discovered_count == 1
        assert run.ingested_count == 1
        assert fetcher.calls == [url, url]
        log = session.query(CrawlLog).one()
        assert log.status == "ingested"
        assert log.attempts == 2


def test_changed_crawl_response_creates_document_version(tmp_path: Path) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    url = "https://fixtures.example.gov/agenda"
    connector = FixtureConnector([DiscoveredDocument(url=url, kind="meetings", title="Agenda")])
    with Session(engine) as session:
        CrawlService(session, tmp_path).run(connector, ScriptedFetcher({url: [response(b"first")]}))
        CrawlService(session, tmp_path).run(connector, ScriptedFetcher({url: [response(b"changed")]}))
        assert session.query(DocumentVersion).count() == 2
        assert session.query(CrawlRun).count() == 2


def test_failed_crawl_is_auditable(tmp_path: Path) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    url = "https://fixtures.example.gov/unavailable"
    connector = FixtureConnector([DiscoveredDocument(url=url, kind="meetings")])
    with Session(engine) as session:
        run = CrawlService(session, tmp_path, retry_attempts=2).run(
            connector, ScriptedFetcher({url: [OSError("one"), OSError("two")]})
        )
        assert run.status == "completed_with_errors"
        assert session.query(CrawlLog).one().status == "failed"


def test_athens_index_discovery_uses_standard_document_provenance(tmp_path: Path) -> None:
    config = load_connector_config(Path("connectors/athens_ga/athens_clarke_ga.yaml"))
    connector = AthensClarkeConnector(config)
    index_url = "https://www.accgov.com/AgendaCenter"
    agenda_url = "https://www.accgov.com/AgendaCenter/ViewFile/Agenda/_08042026-2914"
    fixture = Path("tests/fixtures/athens_agenda_center.html").read_bytes()
    fetcher = ScriptedFetcher({
        index_url: [FetchResponse(fixture, "text/html", 200, {})],
        agenda_url: [response(b"official agenda")],
        "https://www.accgov.com/AgendaCenter/ViewFile/Minutes/_01062026-2844": [response(b"official minutes")],
        "https://www.accgov.com/AgendaCenter/ViewFile/Media/_08042026-2914": [response(b"official media")],
        "https://www.accgov.com/2909/Agendas": [response(b"official index")],
        "https://www.accgov.com/168/Commission-Information-Biographies": [response(b"official people")],
        "https://www.accgov.com/290/Boards-Authorities": [response(b"official boards")],
        "https://www.accgov.com/317/Mayor-Commission-Committees": [response(b"official committees")],
        "https://www.accgov.com/857/Resources": [response(b"official code resources")],
    })
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        run = CrawlService(session, tmp_path, enforce_rate_limit=False).run(connector, fetcher)
        assert run.discovered_count == 9
        assert run.ingested_count == 9
        assert session.query(DocumentVersion).count() == 9
