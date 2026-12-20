from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class AtsAnalyzeRequest(BaseModel):
    resume_id: UUID
    job_title: str = Field(min_length=2, max_length=200)
    job_description: str = Field(min_length=20, max_length=15000)


class ApplicationCreateRequest(BaseModel):
    job_id: UUID | None = None
    company_name: str = Field(min_length=2, max_length=180)
    role_title: str = Field(min_length=2, max_length=200)
    stage: Literal[
        "interested", "applied", "assessment", "interview",
        "shortlisted", "selected", "rejected", "withdrawn",
    ] = "interested"
    applied_date: date | None = None
    follow_up_date: date | None = None
    notes: str | None = Field(default=None, max_length=2000)


class ApplicationUpdateRequest(BaseModel):
    stage: Literal[
        "interested", "applied", "assessment", "interview",
        "shortlisted", "selected", "rejected", "withdrawn",
    ] | None = None
    applied_date: date | None = None
    follow_up_date: date | None = None
    notes: str | None = Field(default=None, max_length=2000)


class InterviewScheduleCreateRequest(BaseModel):
    application_id: UUID | None = None
    company_name: str = Field(min_length=2, max_length=180)
    role_title: str = Field(min_length=2, max_length=200)
    round_name: str = Field(min_length=2, max_length=120)
    scheduled_at: datetime
    duration_minutes: int = Field(default=45, ge=15, le=240)
    meeting_link: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("meeting_link")
    @classmethod
    def check_url(cls, value: str | None) -> str | None:
        if not value or not value.strip():
            return None
        cleaned = value.strip()
        if not cleaned.startswith(("https://", "http://")):
            raise ValueError("Meeting link must start with http:// or https://.")
        return cleaned


class InterviewScheduleUpdateRequest(BaseModel):
    scheduled_at: datetime | None = None
    status: Literal["scheduled", "completed", "cancelled", "rescheduled"] | None = None
    notes: str | None = Field(default=None, max_length=2000)
    checklist: list[dict[str, Any]] | None = None


class MockInterviewCreateRequest(BaseModel):
    mode: Literal["hr", "technical", "behavioral", "company", "role"] = "technical"
    target_role: str = Field(min_length=2, max_length=180)
    company_name: str | None = Field(default=None, max_length=180)
    duration_minutes: int = Field(default=20, ge=10, le=90)


class MockInterviewAnswerRequest(BaseModel):
    question_id: UUID
    answer_text: str = Field(min_length=5, max_length=5000)


class TechAssessmentSubmitRequest(BaseModel):
    answers: dict[str, str] = Field(default_factory=dict)


class PlacementCoachRequest(BaseModel):
    message: str = Field(min_length=2, max_length=1500)
