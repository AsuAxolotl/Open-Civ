"""Strict structured AI extraction that produces candidates, never direct civic writes."""

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from civicdata.models import AIExtraction
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.orm import Session


class CandidateVote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    person_name: str = Field(min_length=1)
    value: str = Field(min_length=1)


class StructuredExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    people: list[str] = []
    votes: list[CandidateVote] = []
    motions: list[str] = []
    legislation: list[str] = []


class AIProvider(ABC):
    provider_name: str
    model_name: str

    @abstractmethod
    def extract(self, text: str, *, prompt_version: str) -> dict[str, Any]: ...


@dataclass(frozen=True)
class AISettings:
    enabled: bool = os.getenv("AI_ENABLED", "false").lower() == "true"


class AIExtractionDisabled(RuntimeError):
    pass


class InvalidAIOutput(ValueError):
    pass


class AIExtractor:
    def __init__(self, provider: AIProvider, settings: AISettings | None = None) -> None:
        self.provider = provider
        self.settings = settings or AISettings()

    def extract(
        self, session: Session, *, document_version_id: UUID, text: str, prompt_version: str
    ) -> StructuredExtraction:
        if not self.settings.enabled:
            raise AIExtractionDisabled("AI extraction is disabled by configuration")
        raw = self.provider.extract(text, prompt_version=prompt_version)
        try:
            structured = StructuredExtraction.model_validate(raw)
        except ValidationError as error:
            session.add(
                AIExtraction(
                    document_version_id=document_version_id,
                    provider=self.provider.provider_name,
                    model=self.provider.model_name,
                    prompt_version=prompt_version,
                    schema_version="1",
                    extracted_at=datetime.now(UTC),
                    raw_output=raw,
                    validation_status="invalid",
                    validation_error=str(error),
                )
            )
            session.commit()
            raise InvalidAIOutput("Provider output failed the structured schema") from error
        session.add(
            AIExtraction(
                document_version_id=document_version_id,
                provider=self.provider.provider_name,
                model=self.provider.model_name,
                prompt_version=prompt_version,
                schema_version="1",
                extracted_at=datetime.now(UTC),
                raw_output=structured.model_dump(mode="json"),
                validation_status="candidate",
            )
        )
        session.commit()
        return structured
