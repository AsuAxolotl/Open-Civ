"""Strict YAML configuration for no-code government connectors."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class CityConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1)
    state: str = Field(min_length=1)
    country: str = Field(min_length=1)


class SourceConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: HttpUrl
    title: str | None = None
    javascript: bool = False


class CrawlConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    allowed_domains: list[str] = Field(min_length=1)
    rate_limit_per_second: float = Field(default=1.0, gt=0)

    @field_validator("allowed_domains")
    @classmethod
    def domains_are_plain_hostnames(cls, values: list[str]) -> list[str]:
        if any("/" in domain or " " in domain for domain in values):
            raise ValueError("allowed_domains must contain hostnames only")
        return values


class ConnectorConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    city: CityConfig
    sources: dict[str, SourceConfig] = Field(min_length=1)
    crawl: CrawlConfig


def load_connector_config(path: Path) -> ConnectorConfig:
    """Load and validate one human-editable connector YAML file."""
    if not path.is_file():
        raise FileNotFoundError(f"Connector configuration does not exist: {path}")
    raw = yaml.safe_load(path.read_text())
    if not isinstance(raw, dict):
        raise TypeError("Connector configuration must be a YAML mapping")
    return ConnectorConfig.model_validate(raw)
