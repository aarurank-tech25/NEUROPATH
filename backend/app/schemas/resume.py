from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CareerListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    slug: str
    title: str
    domain: str
    experience_level: str | None = None
    growth_outlook: str | None = None
    description: str | None = None
    required_skill_count: int = 0


class SkillItemInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str | None = Field(default=None, max_length=80)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            raise ValueError("Skill name cannot be empty.")
        return cleaned


class ResumeSkillsConfirmRequest(BaseModel):
    skills: list[SkillItemInput] = Field(default_factory=list, max_length=80)


class ResumeMatchRequest(BaseModel):
    career_id: UUID


class ResumeSummaryItem(BaseModel):
    id: UUID
    title: str
    original_filename: str
    content_type: str | None = None
    file_size_bytes: int | None = None
    parse_status: str
    extraction_method: str | None = None
    is_scanned: bool
    page_count: int | None = None
    word_count: int | None = None
    quality_score: Decimal | None = None
    target_career_id: UUID | None = None
    target_career_title: str | None = None
    match_score: float | None = None
    is_primary: bool
    analyzed_at: datetime | None = None
    created_at: datetime


class ResumeDetailResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    original_filename: str
    content_type: str | None = None
    file_size_bytes: int | None = None
    parse_status: str
    extraction_method: str | None = None
    is_scanned: bool
    page_count: int | None = None
    word_count: int | None = None
    quality_score: Decimal | None = None
    target_career_id: UUID | None = None
    is_primary: bool
    error_message: str | None = None
    raw_text: str | None = None
    parsed_data: dict[str, Any] | None = None
    confirmed_skills: list[dict[str, Any]] | None = None
    analysis_results: dict[str, Any] | None = None
    career_match: dict[str, Any] | None = None
    analyzed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
