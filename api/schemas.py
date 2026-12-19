
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ResearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task: str = Field(
        min_length=3,
        max_length=2000,
        description="The research question or task."
    )

    max_iterations: int | None = Field(
        default=None,
        ge=1,
        le=10,
        description="Optional maximum number of agent iterations."
    )

    @field_validator("task")
    @classmethod
    def validate_task(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Research task cannot be empty.")

        return value


class SourceResponse(BaseModel):
    source_id: int
    title: str
    url: str
    snippet: str
    extracted_content: str
    extraction_status: str
    extraction_error: str | None
    source_type: str
    created_at: str


class ResearchStatistics(BaseModel):
    searches: int = Field(ge=0)
    extraction_attempts: int = Field(ge=0)
    total_sources: int = Field(ge=0)
    successful_extractions: int = Field(ge=0)


class ResearchResponse(BaseModel):
    task: str
    report: str
    sources: list[SourceResponse]
    statistics: ResearchStatistics


class HealthResponse(BaseModel):
    status: Literal["healthy"]
    application: str
    version: str
