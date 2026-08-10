"""Explicit in-process registry; future package discovery can build on this seam."""

from civicconnectors.base import GovernmentConnector


class ConnectorRegistry:
    def __init__(self) -> None:
        self._connectors: dict[str, GovernmentConnector] = {}

    def register(self, connector: GovernmentConnector) -> None:
        if connector.slug in self._connectors:
            raise ValueError(f"Connector already registered: {connector.slug}")
        self._connectors[connector.slug] = connector

    def get(self, slug: str) -> GovernmentConnector:
        try:
            return self._connectors[slug]
        except KeyError as error:
            raise KeyError(f"Unknown connector: {slug}") from error

    def list(self) -> list[str]:
        return sorted(self._connectors)
