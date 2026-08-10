"""Scrapy discovery adapter with optional Scrapy-Playwright request metadata."""

from typing import Any, ClassVar

from civicconnectors.config import ConnectorConfig

try:
    import scrapy
except ImportError:  # pragma: no cover - exercised only when crawl extras are omitted
    scrapy = None  # type: ignore[assignment]


if scrapy is not None:

    class ConnectorDiscoverySpider(scrapy.Spider):  # type: ignore[misc]
        """Fetch configured discovery pages; downstream code owns document archival."""

        name = "open_civic_connector_discovery"
        custom_settings: ClassVar[dict[str, object]] = {"RETRY_TIMES": 3, "ROBOTSTXT_OBEY": True}

        def __init__(self, config: ConnectorConfig, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            self.config = config
            self.allowed_domains = config.crawl.allowed_domains

        def start_requests(self):
            for kind, source in self.config.sources.items():
                meta = {"source_kind": kind}
                if source.javascript:
                    meta["playwright"] = True
                yield scrapy.Request(str(source.url), meta=meta, callback=self.parse)

        def parse(self, response):
            yield {"url": response.url, "kind": response.meta["source_kind"], "status": response.status}

else:

    class ConnectorDiscoverySpider:  # pragma: no cover
        def __init__(self, *_: Any, **__: Any) -> None:
            raise RuntimeError("Install civicdata with the 'crawl' extra to use Scrapy.")
