"""Discovery adapter for connector configurations that list stable public source URLs."""

from collections.abc import Iterable

from civicconnectors.base import DiscoveredDocument, GovernmentConnector
from civicconnectors.config import ConnectorConfig


class ConfiguredConnector(GovernmentConnector):
    def __init__(self, config: ConnectorConfig) -> None:
        self.config = config
        self.slug = config.slug

    def discover_documents(self) -> Iterable[DiscoveredDocument]:
        return tuple(
            DiscoveredDocument(url=str(source.url), kind=kind, title=source.title)
            for kind, source in self.config.sources.items()
        )

    def discover_meetings(self) -> Iterable[DiscoveredDocument]:
        source = self.config.sources.get("meetings")
        if source is None:
            return ()
        return (DiscoveredDocument(url=str(source.url), kind="meetings", title=source.title),)
