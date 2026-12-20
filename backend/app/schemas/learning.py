from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class RoadmapGenerateRequest(BaseModel):
    career_id: UUID | None = None


class RoadmapStepUpdateRequest(BaseModel):
    is_completed: bool


class QuizSubmitRequest(BaseModel):
    answers: dict[str, list[UUID]] = Field(default_factory=dict)


class ProjectSubmitRequest(BaseModel):
    description: str = Field(min_length=10, max_length=3000)
    repository_url: str | None = Field(default=None, max_length=500)
    demo_url: str | None = Field(default=None, max_length=500)

    @field_validator("repository_url", "demo_url")
    @classmethod
    def check_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if not cleaned.startswith(("https://", "http://")):
            raise ValueError("URLs must start with http:// or https://.")
        return cleaned


class PlannerSettingsUpdateRequest(BaseModel):
    weekly_hours_target: int = Field(ge=1, le=80)
    daily_minutes_goal: int = Field(ge=15, le=480)
    preferred_days: list[str] = Field(min_length=1, max_length=7)


class LearningTaskCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=220)
    description: str | None = Field(default=None, max_length=1000)
    task_type: Literal["lesson", "quiz", "project", "study", "milestone"] = "study"
    scheduled_date: date
    estimated_minutes: int = Field(default=45, ge=5, le=480)
    roadmap_id: UUID | None = None


class LearningTaskUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=220)
    description: str | None = Field(default=None, max_length=1000)
    scheduled_date: date | None = None
    estimated_minutes: int | None = Field(default=None, ge=5, le=480)
    status: Literal["pending", "completed", "missed"] | None = None


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=1500)
    course_id: UUID | None = None
    lesson_id: UUID | None = None


class AdminCourseCreateRequest(BaseModel):
    slug: str = Field(min_length=2, max_length=140)
    title: str = Field(min_length=3, max_length=220)
    category: str = Field(min_length=2, max_length=100)
    difficulty: Literal["beginner", "intermediate", "advanced"] = "beginner"
    description: str = Field(min_length=10, max_length=3000)
    source_type: Literal["internal", "external_resource"] = "internal"
    provider_name: str = Field(default="NEUROPATH", max_length=120)
    external_url: str | None = Field(default=None, max_length=500)
    estimated_hours: int = Field(default=4, ge=1, le=200)
    skill_tags: list[str] = Field(default_factory=list)
    learning_objectives: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)


class GenericLearningResponse(BaseModel):
    data: dict[str, Any]
