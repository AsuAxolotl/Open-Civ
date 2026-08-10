# Record query commands and API

Open Civic exposes read-only, JSON-oriented record queries for websites, bots, newsletters, and
other integrations. They use the normal validated civic records and do not expose database
credentials or bypass provenance.

## CLI

Commands emit one JSON object per line, which makes them easy to pipe into a website builder or
social posting workflow.

```sh
civicdata records people --query "Jordan"
civicdata records proposals --query "budget"
civicdata records meetings --limit 10
civicdata records votes
civicdata records search "budget" --category proposals --category meetings
```

Available categories are `people`, `meetings`, `proposals` (legislation, ordinances, and
resolutions), `votes`, `motions`, `documents`, `committees`, `boards`, `organizations`, and
`offices`.

## HTTP API

The same data is available as paginated JSON at these public API routes:

```text
GET /api/v1/records/people?q=Jordan&limit=20&offset=0
GET /api/v1/records/proposals?q=budget
GET /api/v1/records/search?q=budget&category=proposals&category=meetings
```

Each item includes its stable ID, entity type, canonical name, metadata, and applicable fields such
as proposal identifier, meeting time, vote value, and linked record IDs. Use
`GET /api/v1/provenance/{entity_id}` to obtain the source citations before publishing a claim.
