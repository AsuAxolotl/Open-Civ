# Crawling

Phase 4 begins with deterministic discovery from a connector. `CrawlService` removes duplicate URLs
within a run, retries transient failures, archives every successful response through Phase 2 ingestion,
and records a `CrawlRun` plus per-URL `CrawlLog` records. A changed response creates a new document
version; repeated bytes do not.

`ConnectorDiscoverySpider` provides the Scrapy entry point. Source configuration can opt into
Scrapy-Playwright with `javascript: true`; ordinary source pages remain normal Scrapy requests. CI uses
controlled fetchers and never contacts a live government site.
