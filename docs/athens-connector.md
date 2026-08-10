# Athens-Clarke County connector

The Athens connector is isolated in `connectors/athens_ga/` and
`civicconnectors.athens_ga`; no Athens-specific columns or tables are added to the core domain.

It begins with official Athens-Clarke County public pages for the Agenda Center, Mayor and
Commission records, elected officials, boards, committees, and municipal-code resources.  On the
Agenda Center index, it follows only same-domain direct `AgendaCenter/ViewFile/{Agenda,Minutes,Media}`
links.  Each index page and each discovered record is archived through the standard Source,
Document, DocumentVersion, SourceLocation, and Evidence-capable provenance pipeline.

The connector is deliberately limited to `accgov.com` and `www.accgov.com`, with a configured rate
limit of 0.5 requests/second, which the normal manual crawler enforces across retries and discovered
URLs. The Scrapy adapter obeys `robots.txt`; use its scheduled path for production operation.
Fixture tests exercise a saved representative Agenda Center page so CI never depends on the live
county website.

Validate and run it locally:

```sh
civicdata connector validate connectors/athens_ga/athens_clarke_ga.yaml
civicdata crawl connectors/athens_ga/athens_clarke_ga.yaml
```
