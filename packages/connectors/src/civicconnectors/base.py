"""Connector capability interfaces; discovery never downloads material itself."""

from abc import ABC
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class DiscoveredDocument:
    url: str
    kind: str
    title: str | None = None


class GovernmentConnector(ABC):
    """A government publishing-system adapter with optional discovery capabilities."""

    slug: str

    def discover_documents(self) -> Iterable[DiscoveredDocument]:
        return ()

    def discover_meetings(self) -> Iterable[DiscoveredDocument]:
        return ()

    def discover_legislation(self) -> Iterable[DiscoveredDocument]:
        return ()

    def discover_people(self) -> Iterable[DiscoveredDocument]:
        return ()

    def discover_from_response(
        self, item: DiscoveredDocument, content: bytes, mime_type: str
    ) -> Iterable[DiscoveredDocument]:
        """Discover record URLs from an already-fetched public index page.

        The crawler archives the index page first, then archives any returned URLs
        through the same source and document-version models.  The default keeps
        configuration-only connectors single-level.
        """
        return ()
