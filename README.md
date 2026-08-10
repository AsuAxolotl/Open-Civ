# Open Civic

Open Civic is a self-hostable, source-grounded civic-records platform. It stores public government
records with provenance and provides a simple API and command line for people, meetings, proposals,
votes, documents, and more.

## Quick start

```sh
cp .env.example .env
docker compose up --build
```

The API is available at `http://localhost:8000/docs`; the web interface runs at
`http://localhost:3000`. Load the demonstration data with:

```sh
docker compose exec api civicdata seed
```

## Connect a government website

Start with an official public-records, agenda, meeting, or legislation page. The guided command
saves a small connector configuration without contacting the site:

```sh
docker compose exec api civicdata connect https://www.example.gov/meetings \
  --name "Example City" --state "Georgia"
```

It prints the exact validation and crawl commands to run next. Review a site's public access and
crawl policy before crawling. See [docs/connector-development.md](docs/connector-development.md).

## Find civic information

Use focused commands for everyday work. Each result is JSON, making it easy to use with websites,
newsletters, or other tools:

```sh
civicdata records people --query "Jordan"
civicdata records proposals --query "budget"
civicdata records meetings --limit 10
civicdata records votes
civicdata records search "budget" --category proposals --category meetings
```

The same information is available over HTTP:

```text
GET /api/v1/records/people?q=Jordan
GET /api/v1/records/proposals?q=budget
GET /api/v1/records/search?q=budget&category=proposals
GET /api/v1/provenance/{entity_id}
```

See [docs/record-queries.md](docs/record-queries.md) for the full command and API reference.

## Common commands

```sh
# Check running services
docker compose ps
curl http://localhost:8000/healthz

# Validate a connector and then crawl it
civicdata connector validate connectors/athens_ga/athens_clarke_ga.yaml
civicdata crawl connectors/athens_ga/athens_clarke_ga.yaml

# Run tests locally
python3 -m pip install -e '.[dev]'
pytest
ruff check .
```

See [ARCHITECTURE.md](ARCHITECTURE.md), [DEVELOPMENT.md](DEVELOPMENT.md), and [docs/local-deployment.md](docs/local-deployment.md).
