# Development

## Phase 1 commands

Install development dependencies with `python3 -m pip install -e '.[dev]'`.

Run checks:

```sh
python3 -m pytest -q
python3 -m ruff check .
```

For Docker development, run `docker compose up --build`. The API container applies the initial
Alembic revision before starting. Load the idempotent demonstration dataset with
`docker compose exec api civicdata seed`.

Phase 1 ends at the core schema, basic API/CLI, migration, and seed records. Raw archives,
document versioning, connectors, and extraction begin in later phases.

The Phase 4 manual crawl command is `civicdata crawl connectors/examples/example_city.yaml`.
It contacts the configured public URLs, so use fixture connectors in tests and a real connector only
with authorization and appropriate crawl boundaries.
