from pathlib import Path

import typer
from civicconnectors.athens_ga import AthensClarkeConnector
from civicconnectors.config import load_connector_config
from civicconnectors.configured import ConfiguredConnector

from civicdata.crawling import CrawlService, UrlLibFetcher
from civicdata.db import SessionLocal, create_all
from civicdata.ingestion import ingest_document
from civicdata.records import RECORD_CATEGORIES, record_payload, records_for, search_records
from civicdata.seed import seed_phase_one
from civicdata.validation import validate_records

app = typer.Typer(help="Operate an Open Civic installation.")
connector_app = typer.Typer(help="Inspect and validate government connectors.")
records_app = typer.Typer(help="Read public civic records for websites and integrations.")
app.add_typer(connector_app, name="connector")
app.add_typer(records_app, name="records")

@app.command()
def init() -> None:
    """Create the database schema for a new local installation."""
    create_all()
    typer.echo("Open Civic database initialized.")


@app.command()
def seed() -> None:
    """Load the small, idempotent Phase 1 demonstration dataset."""
    create_all()
    with SessionLocal() as session:
        seed_phase_one(session)
    typer.echo("Phase 1 demonstration data loaded.")


@app.command()
def ingest(
    path: Path,
    source_url: str = typer.Option(..., help="Public URL where the document was found."),
    title: str = typer.Option(..., help="Human-readable document title."),
    mime_type: str = typer.Option("application/octet-stream"),
    archive_root: Path = typer.Option(Path("data/raw")),
) -> None:
    """Archive a local public-record file and create its immutable version record."""
    if not path.is_file():
        raise typer.BadParameter("Path must be a readable file.")
    create_all()
    with SessionLocal() as session:
        version = ingest_document(
            session,
            source_url=source_url,
            title=title,
            content=path.read_bytes(),
            mime_type=mime_type,
            archive_root=archive_root,
        )
    typer.echo(f"Archived document version {version.id} ({version.sha256}).")


@connector_app.command("list")
def connector_list(
    config_dir: Path = typer.Option(Path("connectors"), help="Directory containing connector YAML files."),
) -> None:
    """List configuration-based connectors without connecting to a government website."""
    if not config_dir.is_dir():
        raise typer.BadParameter("Connector directory does not exist.")
    configurations = sorted(config_dir.rglob("*.yaml"))
    for path in configurations:
        typer.echo(load_connector_config(path).slug)


@connector_app.command("validate")
def connector_validate(path: Path) -> None:
    """Validate a connector configuration file."""
    try:
        config = load_connector_config(path)
    except (FileNotFoundError, TypeError, ValueError) as error:
        typer.echo(f"Invalid connector: {error}", err=True)
        raise typer.Exit(code=1) from error
    typer.echo(f"Connector '{config.slug}' is valid.")


@app.command()
def crawl(
    connector: Path,
    archive_root: Path = typer.Option(Path("data/raw")),
    retry_attempts: int = typer.Option(3, min=1, max=10),
) -> None:
    """Manually crawl a validated connector's public document-discovery URLs."""
    config = load_connector_config(connector)
    create_all()
    with SessionLocal() as session:
        connector_instance = (
            AthensClarkeConnector(config) if config.slug == "athens-clarke-ga" else ConfiguredConnector(config)
        )
        run = CrawlService(session, archive_root, retry_attempts).run(connector_instance, UrlLibFetcher())
    typer.echo(
        f"Crawl {run.id}: {run.ingested_count} ingested, {run.failed_count} failed "
        f"from {run.discovered_count} discovered URLs."
    )


@app.command()
def validate() -> None:
    """Run explicit data validation and place failures in the review queue."""
    create_all()
    with SessionLocal() as session:
        findings = validate_records(session)
    typer.echo(f"Validation complete: {len(findings)} review item(s) created or retained.")


def _print_records(rows: list, session) -> None:
    for row in rows:
        typer.echo(__import__("json").dumps(record_payload(row, session), sort_keys=True, default=str))


def _records_command(category: str):
    def command(
        query: str | None = typer.Option(None, "--query", "-q", help="Match a record name."),
        limit: int = typer.Option(20, min=1, max=100),
        offset: int = typer.Option(0, min=0),
    ) -> None:
        """Print newline-delimited JSON records for one public category."""
        create_all()
        with SessionLocal() as session:
            _print_records(records_for(session, category, query=query, limit=limit, offset=offset), session)

    return command


for _category in RECORD_CATEGORIES:
    records_app.command(_category)(_records_command(_category))


@records_app.command("search")
def records_search(
    query: str = typer.Argument(..., help="Text to match against public record names."),
    category: list[str] = typer.Option([], "--category", "-c", help="Limit search to a category."),
    limit: int = typer.Option(20, min=1, max=100),
    offset: int = typer.Option(0, min=0),
) -> None:
    """Print matching records as newline-delimited JSON."""
    invalid = set(category) - set(RECORD_CATEGORIES)
    if invalid:
        raise typer.BadParameter(f"Unknown record category: {min(invalid)}")
    create_all()
    with SessionLocal() as session:
        _print_records(
            search_records(session, query, categories=category or None, limit=limit, offset=offset), session
        )

@app.command()
def status() -> None:
    typer.echo("Open Civic is configured. Run `civicdata init` for a new database.")

@app.command()
def doctor() -> None:
    typer.echo("Database URL configured; optional services are disabled unless configured.")
