from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class FactorDetail(BaseModel):
    label: str
    weight_percent: int
    score: float
    contribution: float
    note: str


class RecommendationItemResponse(BaseModel):
    id: UUID | None = None
    run_id: UUID | None = None
    rank: int
    career_id: UUID
    career_slug: str
    career_title: str
    domain: str
    experience_level: str | None = None
    growth_outlook: str | None = None
    description: str | None = None
    match_score: float
    readiness_level: str
    rationale: str
    why_matches: list[str]
    factor_breakdown: dict[str, FactorDetail]
    matching_skills: list[dict[str, Any]]
    missing_skills: list[dict[str, Any]]
    relevant_projects: list[dict[str, Any]]
    suggested_next_steps: list[str]
    estimated_learning_hours: int
    learning_effort: str
    education_requirement: str
    required_proficiency_avg: float
    model_version: str
    status: str = "active"
    generated_at: datetime | None = None


class RecommendationRunResponse(BaseModel):
    has_recommendations: bool
    run_id: UUID | None = None
    generated_at: datetime | None = None
    model_version: str
    data_sources_used: list[str] = Field(default_factory=list)
    recommendations: list[RecommendationItemResponse] = Field(default_factory=list)


class RecommendationHistoryRun(BaseModel):
    run_id: UUID
    generated_at: datetime
    status: str
    top_career_title: str
    top_match_score: float
    items: list[RecommendationItemResponse]


class CareerCompareResponse(BaseModel):
    career_a: RecommendationItemResponse
    career_b: RecommendationItemResponse
    shared_required_skills: list[str]
    unique_to_a: list[str]
    unique_to_b: list[str]
    score_difference: float
    recommended_choice: str


class HypotheticalSkillInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    proficiency_level: int = Field(ge=1, le=5)
    category: str | None = Field(default=None, max_length=80)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            raise ValueError("Skill name cannot be empty.")
        return cleaned


class WhatIfSimulateRequest(BaseModel):
    hypothetical_skills: list[HypotheticalSkillInput] = Field(default_factory=list, max_length=40)


class WhatIfCareerDelta(BaseModel):
    career_id: UUID
    career_title: str
    domain: str
    baseline_score: float
    simulated_score: float
    delta: float
    baseline_readiness: str
    simulated_readiness: str
    baseline_missing_count: int
    simulated_missing_count: int
    newly_matched_skills: list[str]


class WhatIfSimulateResponse(BaseModel):
    simulated_skills_applied: list[HypotheticalSkillInput]
    comparisons: list[WhatIfCareerDelta]
    persisted: bool = False
