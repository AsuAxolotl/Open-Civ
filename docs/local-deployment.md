# Local deployment

Copy `.env.example` to `.env`, then run `docker compose up --build`. AI is disabled by default and is not needed for crawling, records, API, or the website. Run `civicdata init` once for a fresh database, or use Alembic as migrations are added.
