from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    headline: str | None = None
    bio: str | None = None
    current_role: str | None = None
    target_role: str | None = None
    experience_years: int | None = None
    education_level: str | None = None
    location: str | None = None
    linkedin_url: str | None = None
    portfolio_url: str | None = None
    onboarding_completed: bool

    # Phase 2 fields
    degree: str | None = None
    department: str | None = None
    college: str | None = None
    graduation_year: int | None = None
    cgpa: Decimal | None = None
    soft_skills: list[str] | None = None
    interests: list[str] | None = None
    career_goals: str | None = None
    preferred_domains: list[str] | None = None
    work_style: str | None = None

    created_at: datetime
    updated_at: datetime


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str
    is_active: bool
    is_verified: bool
    last_login_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    profile: ProfileResponse | None = None


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def normalize_full_name(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
            raise ValueError("Password must include at least one letter and one number.")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class MessageResponse(BaseModel):
    message: str


class DashboardCounts(BaseModel):
    skills: int
    experiences: int
    resumes: int
    recommendations: int
    roadmaps: int
    available_careers: int


class DashboardAssessmentSummary(BaseModel):
    exists: bool
    status: str
    current_step: int
    progress_percent: int
    submitted_at: datetime | None = None


class DashboardTopRecommendation(BaseModel):
    career_title: str
    domain: str
    match_score: float
    readiness_level: str
    missing_skills_count: int


class DashboardOverviewResponse(BaseModel):
    user: UserResponse
    counts: DashboardCounts
    profile_completion_percent: int
    missing_sections: list[str]
    assessment: DashboardAssessmentSummary
    top_recommendation: DashboardTopRecommendation | None = None
    database_connected: bool
