from pathlib import Path

import pytest
from civicconnectors.athens_ga import AthensClarkeConnector
from civicconnectors.config import ConnectorConfig, load_connector_config
from civicconnectors.configured import ConfiguredConnector
from civicconnectors.registry import ConnectorRegistry
from civicconnectors.scrapy_integration import ConnectorDiscoverySpider
from civicdata.cli import app
from typer.testing import CliRunner


def test_example_connector_is_configuration_driven() -> None:
    config = load_connector_config(Path("connectors/examples/example_city.yaml"))
    connector = ConfiguredConnector(config)
    documents = list(connector.discover_documents())
    assert connector.slug == "example-city"
    assert {item.kind for item in documents} == {"meetings", "legislation"}
    assert all(item.url.startswith("https://records.example.gov/") for item in documents)


def test_registry_rejects_duplicate_connector() -> None:
    connector = ConfiguredConnector(load_connector_config(Path("connectors/examples/example_city.yaml")))
    registry = ConnectorRegistry()
    registry.register(connector)
    with pytest.raises(ValueError, match="already registered"):
        registry.register(connector)


def test_connector_cli_validation_and_listing() -> None:
    runner = CliRunner()
    validation = runner.invoke(app, ["connector", "validate", "connectors/examples/example_city.yaml"])
    listing = runner.invoke(app, ["connector", "list", "--config-dir", "connectors/examples"])
    assert validation.exit_code == 0
    assert "example-city" in validation.output
    assert listing.exit_code == 0
    assert listing.output.strip() == "example-city"


def test_connect_command_creates_a_validated_connector_without_contacting_site(tmp_path: Path) -> None:
    result = CliRunner().invoke(
        app,
        [
            "connect",
            "https://records.fixture.gov/meetings",
            "--name",
            "Fixture City",
            "--state",
            "Georgia",
            "--output-dir",
            str(tmp_path),
        ],
    )
    destination = tmp_path / "fixture-city-georgia" / "fixture-city-georgia.yaml"
    assert result.exit_code == 0
    assert "Next: civicdata connector validate" in result.output
    config = load_connector_config(destination)
    assert config.crawl.allowed_domains == ["records.fixture.gov"]
    assert str(config.sources["public_records"].url) == "https://records.fixture.gov/meetings"


def test_crawl_cli_is_available_without_contacting_a_site() -> None:
    result = CliRunner().invoke(app, ["crawl", "--help"])
    assert result.exit_code == 0
    assert "Manually crawl" in result.output


def test_scrapy_adapter_marks_javascript_sources_for_playwright() -> None:
    config = ConnectorConfig.model_validate(
        {
            "slug": "fixture-city",
            "city": {"name": "Fixture", "state": "Georgia", "country": "United States"},
            "sources": {"meetings": {"url": "https://fixture.example.gov/meetings", "javascript": True}},
            "crawl": {"allowed_domains": ["fixture.example.gov"]},
        }
    )
    request = next(iter(ConnectorDiscoverySpider(config).start_requests()))
    assert request.meta["playwright"] is True
    assert request.meta["source_kind"] == "meetings"


def test_athens_connector_discovers_only_official_agenda_center_records() -> None:
    config = load_connector_config(Path("connectors/athens_ga/athens_clarke_ga.yaml"))
    connector = AthensClarkeConnector(config)
    fixture = Path("tests/fixtures/athens_agenda_center.html").read_text()

    records = connector.discover_agenda_center_records("https://www.accgov.com/AgendaCenter", fixture)

    assert connector.slug == "athens-clarke-ga"
    assert [(record.kind, record.url) for record in records] == [
        ("agenda", "https://www.accgov.com/AgendaCenter/ViewFile/Agenda/_08042026-2914"),
        ("minutes", "https://www.accgov.com/AgendaCenter/ViewFile/Minutes/_01062026-2844"),
        ("meeting_media", "https://www.accgov.com/AgendaCenter/ViewFile/Media/_08042026-2914"),
    ]
