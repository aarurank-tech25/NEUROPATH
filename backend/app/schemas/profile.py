from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _clean_string_list(
    value: list[str] | None,
    *,
    max_items: int = 30,
    max_len: int = 80,
) -> list[str] | None:
    if value is None:
        return None
    seen: set[str] = set()
    cleaned: list[str] = []
    for item in value:
        normalized = " ".join(str(item).strip().split())
        if not normalized:
            continue
        if len(normalized) > max_len:
            raise ValueError(f"Each item must be {max_len} characters or fewer.")
        key = normalized.lower()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(normalized)
        if len(cleaned) >= max_items:
            break
    return cleaned


def _validate_optional_url(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
        raise ValueError("URLs must start with http:// or https://.")
    return cleaned


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    headline: str | None = Field(default=None, max_length=200)
    bio: str | None = Field(default=None, max_length=2000)
    current_role: str | None = Field(default=None, max_length=150)
    target_role: str | None = Field(default=None, max_length=150)
    experience_years: int | None = Field(default=None, ge=0, le=60)
    education_level: str | None = Field(default=None, max_length=100)
    location: str | None = Field(default=None, max_length=150)
    linkedin_url: str | None = Field(default=None, max_length=500)
    portfolio_url: str | None = Field(default=None, max_length=500)

    # Education details
    degree: str | None = Field(default=None, max_length=120)
    department: str | None = Field(default=None, max_length=150)
    college: str | None = Field(default=None, max_length=200)
    graduation_year: int | None = Field(default=None, ge=1970, le=2040)
    cgpa: Decimal | None = Field(default=None, ge=Decimal("0.00"), le=Decimal("10.00"))

    # Soft skills, interests, career goals & preferred domains
    soft_skills: list[str] | None = None
    interests: list[str] | None = None
    career_goals: str | None = Field(default=None, max_length=2000)
    preferred_domains: list[str] | None = None
    work_style: str | None = Field(default=None, max_length=80)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned

    @field_validator("linkedin_url", "portfolio_url")
    @classmethod
    def check_urls(cls, value: str | None) -> str | None:
        return _validate_optional_url(value)

    @field_validator("soft_skills", "interests", "preferred_domains")
    @classmethod
    def clean_lists(cls, value: list[str] | None) -> list[str] | None:
        return _clean_string_list(value)

    @field_validator("cgpa")
    @classmethod
    def round_cgpa(cls, value: Decimal | None) -> Decimal | None:
        if value is None:
            return None
        return value.quantize(Decimal("0.01"))


class SkillCatalogItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    category: str


class UserSkillCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(default="Programming", min_length=1, max_length=80)
    proficiency_level: int = Field(ge=1, le=5)
    years_experience: Decimal | None = Field(default=None, ge=Decimal("0.0"), le=Decimal("50.0"))

    @field_validator("name", "category")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned

    @field_validator("years_experience")
    @classmethod
    def round_years(cls, value: Decimal | None) -> Decimal | None:
        if value is None:
            return None
        return value.quantize(Decimal("0.1"))


class UserSkillUpdateRequest(BaseModel):
    proficiency_level: int | None = Field(default=None, ge=1, le=5)
    years_experience: Decimal | None = Field(default=None, ge=Decimal("0.0"), le=Decimal("50.0"))
    category: str | None = Field(default=None, min_length=1, max_length=80)

    @field_validator("years_experience")
    @classmethod
    def round_years(cls, value: Decimal | None) -> Decimal | None:
        if value is None:
            return None
        return value.quantize(Decimal("0.1"))


class UserSkillResponse(BaseModel):
    id: UUID
    skill_id: UUID
    name: str
    category: str
    proficiency_level: int
    years_experience: Decimal | None = None
    source: str
    created_at: datetime
    updated_at: datetime


ExperienceType = Literal[
    "internship",
    "full_time",
    "part_time",
    "freelance",
    "research",
    "project",
]


class ExperienceCreateRequest(BaseModel):
    entry_type: ExperienceType = "internship"
    organization: str = Field(min_length=2, max_length=180)
    role_title: str = Field(min_length=2, max_length=150)
    location: str | None = Field(default=None, max_length=150)
    start_date: date
    end_date: date | None = None
    is_current: bool = False
    description: str | None = Field(default=None, max_length=2000)
    highlights: list[str] | None = None

    @field_validator("organization", "role_title")
    @classmethod
    def clean_required(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Must be at least 2 characters.")
        return cleaned

    @field_validator("highlights")
    @classmethod
    def clean_highlights(cls, value: list[str] | None) -> list[str] | None:
        return _clean_string_list(value, max_items=15, max_len=160)

    @model_validator(mode="after")
    def validate_dates(self) -> "ExperienceCreateRequest":
        if self.is_current:
            self.end_date = None
        elif self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("End date cannot be earlier than start date.")
        return self


class ExperienceUpdateRequest(BaseModel):
    entry_type: ExperienceType | None = None
    organization: str | None = Field(default=None, min_length=2, max_length=180)
    role_title: str | None = Field(default=None, min_length=2, max_length=150)
    location: str | None = Field(default=None, max_length=150)
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None
    description: str | None = Field(default=None, max_length=2000)
    highlights: list[str] | None = None

    @field_validator("organization", "role_title")
    @classmethod
    def clean_optional_required(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Must be at least 2 characters.")
        return cleaned

    @field_validator("highlights")
    @classmethod
    def clean_highlights(cls, value: list[str] | None) -> list[str] | None:
        return _clean_string_list(value, max_items=15, max_len=160)


class ExperienceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    entry_type: str
    organization: str
    role_title: str
    location: str | None = None
    start_date: date
    end_date: date | None = None
    is_current: bool
    description: str | None = None
    highlights: list[str] | None = None
    created_at: datetime
    updated_at: datetime


class AssessmentStepSaveRequest(BaseModel):
    step_number: int = Field(ge=1, le=5)
    data: dict[str, Any]
    mark_completed: bool = True
    next_step: int | None = Field(default=None, ge=1, le=5)


class AssessmentSubmitRequest(BaseModel):
    sync_empty_profile_fields: bool = False


class AssessmentSummary(BaseModel):
    exists: bool
    status: str
    current_step: int
    completed_steps: list[int]
    progress_percent: int
    submitted_at: datetime | None = None


class AssessmentResponse(BaseModel):
    exists: bool
    id: UUID | None = None
    user_id: UUID
    status: str
    current_step: int
    completed_steps: list[int]
    progress_percent: int
    answers: dict[str, Any]
    submitted_at: datetime | None = None
    updated_at: datetime | None = None


class FullProfileResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    profile: dict[str, Any]
    skills: list[UserSkillResponse]
    experiences: list[ExperienceResponse]
    assessment: AssessmentSummary
    completion_percent: int
    missing_sections: list[str]
