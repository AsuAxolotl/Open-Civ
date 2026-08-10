"""Athens-Clarke County adapter for the official CivicEngage Agenda Center."""

from collections.abc import Iterable
from html.parser import HTMLParser
from typing import ClassVar
from urllib.parse import urljoin, urlparse

from civicconnectors.base import DiscoveredDocument
from civicconnectors.config import ConnectorConfig
from civicconnectors.configured import ConfiguredConnector


class _AgendaCenterLinks(HTMLParser):
    def __init__(self, page_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.page_url = page_url
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href:
            self.links.append((urljoin(self.page_url, self._href), " ".join(self._text).strip()))
            self._href = None
            self._text = []


class AthensClarkeConnector(ConfiguredConnector):
    """Discover official agenda, minutes, and media records linked by Agenda Center.

    This class deliberately knows only Athens' publishing pattern.  It returns
    ordinary ``DiscoveredDocument`` values, so archival and provenance stay in
    the shared ingestion pipeline.
    """

    slug = "athens-clarke-ga"
    _record_kinds: ClassVar[dict[str, str]] = {
        "agenda": "agenda",
        "minutes": "minutes",
        "media": "meeting_media",
    }

    def __init__(self, config: ConnectorConfig) -> None:
        if config.slug != self.slug:
            raise ValueError(f"AthensClarkeConnector requires slug '{self.slug}'")
        super().__init__(config)

    def discover_from_response(
        self, item: DiscoveredDocument, content: bytes, mime_type: str
    ) -> Iterable[DiscoveredDocument]:
        if item.kind != "agenda_center" or "html" not in mime_type.lower():
            return ()
        return self.discover_agenda_center_records(item.url, content.decode("utf-8", errors="replace"))

    def discover_agenda_center_records(
        self, page_url: str, html: str
    ) -> tuple[DiscoveredDocument, ...]:
        """Parse only official direct record links from a saved Agenda Center page."""
        parser = _AgendaCenterLinks(page_url)
        parser.feed(html)
        allowed_hosts = set(self.config.crawl.allowed_domains)
        records: dict[str, DiscoveredDocument] = {}
        for url, title in parser.links:
            parsed = urlparse(url)
            if parsed.hostname not in allowed_hosts:
                continue
            marker = "/agendacenter/viewfile/"
            path = parsed.path.lower()
            if marker not in path:
                continue
            record_type = path.split(marker, 1)[1].split("/", 1)[0]
            kind = self._record_kinds.get(record_type)
            if kind:
                records.setdefault(url, DiscoveredDocument(url=url, kind=kind, title=title or None))
        return tuple(records.values())
