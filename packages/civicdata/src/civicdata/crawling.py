"""Deterministic, auditable crawl orchestration over connector discovery results."""

import time
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol
from urllib.request import Request, urlopen

from civicconnectors.base import DiscoveredDocument, GovernmentConnector
from sqlalchemy.orm import Session

from civicdata.ingestion import ingest_document
from civicdata.models import CrawlLog, CrawlRun


@dataclass(frozen=True)
class FetchResponse:
    content: bytes
    mime_type: str
    status_code: int
    headers: Mapping[str, str]


class Fetcher(Protocol):
    def fetch(self, url: str) -> FetchResponse: ...


class UrlLibFetcher:
    """Small synchronous fetcher for manual crawls; Scrapy is the scheduled crawler adapter."""

    def fetch(self, url: str) -> FetchResponse:
        request = Request(url, headers={"User-Agent": "Open-Civic/0.1 (+self-hosted)"})
        with urlopen(request, timeout=30) as response:
            return FetchResponse(
                content=response.read(),
                mime_type=response.headers.get_content_type(),
                status_code=response.status,
                headers=dict(response.headers.items()),
            )


class CrawlService:
    def __init__(
        self,
        session: Session,
        archive_root: Path,
        retry_attempts: int = 3,
        *,
        enforce_rate_limit: bool = True,
    ) -> None:
        self.session = session
        self.archive_root = archive_root
        self.retry_attempts = retry_attempts
        self.enforce_rate_limit = enforce_rate_limit
        self._last_request_at: float | None = None

    def run(self, connector: GovernmentConnector, fetcher: Fetcher) -> CrawlRun:
        run = CrawlRun(connector_slug=connector.slug)
        self.session.add(run)
        self.session.flush()
        pending = self._unique_discoveries(connector.discover_documents())
        seen = {item.url for item in pending}
        for item in pending:
            discoveries = self._crawl_one(run, item, fetcher, connector)
            for discovered in self._unique_discoveries(discoveries):
                if discovered.url not in seen:
                    pending.append(discovered)
                    seen.add(discovered.url)

        run.discovered_count = len(pending)

        run.status = "completed" if run.failed_count == 0 else "completed_with_errors"
        run.finished_at = datetime.now(UTC)
        self.session.commit()
        return run

    @staticmethod
    def _unique_discoveries(items: Iterable[DiscoveredDocument]) -> list[DiscoveredDocument]:
        unique: dict[str, DiscoveredDocument] = {}
        for item in items:
            unique.setdefault(item.url, item)
        return list(unique.values())

    def _crawl_one(
        self, run: CrawlRun, item: DiscoveredDocument, fetcher: Fetcher, connector: GovernmentConnector
    ) -> Iterable[DiscoveredDocument]:
        last_error: Exception | None = None
        for attempt in range(1, self.retry_attempts + 1):
            try:
                self._wait_for_rate_limit(connector)
                response = fetcher.fetch(item.url)
                if response.status_code >= 500:
                    raise OSError(f"Transient HTTP {response.status_code}")
                ingest_document(
                    self.session,
                    source_url=item.url,
                    title=item.title or item.url,
                    content=response.content,
                    mime_type=response.mime_type,
                    archive_root=self.archive_root,
                    http_metadata=dict(response.headers),
                )
                self.session.add(
                    CrawlLog(
                        crawl_run_id=run.id,
                        url=item.url,
                        status="ingested",
                        attempts=attempt,
                        http_status=response.status_code,
                    )
                )
                run.ingested_count += 1
                return connector.discover_from_response(item, response.content, response.mime_type)
            except OSError as error:
                last_error = error

        self.session.add(
            CrawlLog(
                crawl_run_id=run.id,
                url=item.url,
                status="failed",
                attempts=self.retry_attempts,
                error=str(last_error),
            )
        )
        run.failed_count += 1
        return ()

    def _wait_for_rate_limit(self, connector: GovernmentConnector) -> None:
        """Apply a connector's configured rate across retries and discovered URLs."""
        if not self.enforce_rate_limit:
            return
        config = getattr(connector, "config", None)
        crawl = getattr(config, "crawl", None)
        rate = getattr(crawl, "rate_limit_per_second", None)
        if not rate:
            return
        interval = 1 / rate
        now = time.monotonic()
        if self._last_request_at is not None:
            time.sleep(max(0, interval - (now - self._last_request_at)))
        self._last_request_at = time.monotonic()
