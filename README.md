# Open Civic

Open Civic is a self-hostable civic-records platform. This repository currently implements Phase 1: core domain data, API/CLI foundations, database migrations, and local Docker development.

## Quick start

```sh
cp .env.example .env
docker compose up --build
```

The API is available at `http://localhost:8000/docs`. The Phase 1 seed dataset can be loaded with
`docker compose exec api civicdata seed`.

See [ARCHITECTURE.md](ARCHITECTURE.md), [DEVELOPMENT.md](DEVELOPMENT.md), and [docs/local-deployment.md](docs/local-deployment.md).
