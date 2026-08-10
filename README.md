# Open Civic

Open Civic is a self-hostable civic-records platform. This repository currently implements Phase 1: core domain data, API/CLI foundations, database migrations, and local Docker development.

## Quick start

```sh
cp .env.example .env
docker compose up --build
```

The API is available at `http://localhost:8000/docs`. The Phase 1 seed dataset can be loaded with
`docker compose exec api civicdata seed`.

## Connect a government website

Start with an official public-records, agenda, meeting, or legislation page. The guided command
saves a small connector configuration without contacting the site:

```sh
docker compose exec api civicdata connect https://www.example.gov/meetings \
  --name "Example City" --state "Georgia"
```

It prints the exact validation and crawl commands to run next. Review a site's public access and
crawl policy before crawling. See [docs/connector-development.md](docs/connector-development.md).

See [ARCHITECTURE.md](ARCHITECTURE.md), [DEVELOPMENT.md](DEVELOPMENT.md), and [docs/local-deployment.md](docs/local-deployment.md).
