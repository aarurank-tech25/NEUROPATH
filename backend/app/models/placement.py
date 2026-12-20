from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.career import Career
    from app.models.resume import Resume
    from app.models.user import User


class CompanyProfile(TimestampMixin, Base):
    __tablename__ = "company_profiles"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    industry: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_type: Mapped[str] = mapped_column(
        String(40),
        default="sample",
        server_default="sample",
        nullable=False,
    )  # official_verified | community | sample
    interview_rounds: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    technical_topics: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    hr_questions: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    assessment_tips: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    jobs: Mapped[list[JobListing]] = relationship("JobListing", back_populates="company")


class JobListing(TimestampMixin, Base):
    __tablename__ = "job_listings"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    company_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("company_profiles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    career_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("careers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    company_name: Mapped[str] = mapped_column(String(180), nullable=False)
    listing_type: Mapped[str] = mapped_column(String(32), default="full_time", server_default="full_time", nullable=False)  # full_time | internship
    role_category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    location: Mapped[str] = mapped_column(String(150), index=True, nullable=False)
    work_mode: Mapped[str] = mapped_column(String(40), default="Hybrid", server_default="Hybrid", nullable=False)
    experience_level: Mapped[str] = mapped_column(String(60), default="Entry Level", server_default="Entry Level", nullable=False)
    min_cgpa: Mapped[Decimal | None] = mapped_column(Numeric(4, 2), nullable=True)
    salary_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="INR", server_default="INR", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    required_skills: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    preferred_skills: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    eligibility: Mapped[str | None] = mapped_column(String(300), nullable=True)
    application_deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    apply_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_type: Mapped[str] = mapped_column(
        String(40),
        default="sample",
        server_default="sample",
        nullable=False,
    )  # verified_external | manual | sample
    source_label: Mapped[str] = mapped_column(
        String(120),
        default="NEUROPATH Sample Listing (Demo)",
        server_default="NEUROPATH Sample Listing (Demo)",
        nullable=False,
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)

    company: Mapped[CompanyProfile | None] = relationship("CompanyProfile", back_populates="jobs")
    career: Mapped[Career | None] = relationship("Career")


class JobApplication(TimestampMixin, Base):
    __tablename__ = "job_applications"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("job_listings.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    company_name: Mapped[str] = mapped_column(String(180), nullable=False)
    role_title: Mapped[str] = mapped_column(String(200), nullable=False)
    stage: Mapped[str] = mapped_column(
        String(32),
        default="interested",
        server_default="interested",
        nullable=False,
        index=True,
    )  # interested | applied | assessment | interview | shortlisted | selected | rejected | withdrawn
    applied_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    follow_up_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    stage_history: Mapped[list[dict[str, str]]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)

    user: Mapped[User] = relationship("User")
    job: Mapped[JobListing | None] = relationship("JobListing")


class InterviewSchedule(TimestampMixin, Base):
    __tablename__ = "interview_schedules"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    application_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("job_applications.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    company_name: Mapped[str] = mapped_column(String(180), nullable=False)
    role_title: Mapped[str] = mapped_column(String(200), nullable=False)
    round_name: Mapped[str] = mapped_column(String(120), nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=45, server_default="45", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="scheduled", server_default="scheduled", nullable=False)  # scheduled | completed | cancelled | rescheduled
    meeting_link: Mapped[str | None] = mapped_column(String(500), nullable=True)
    checklist: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class AtsAnalysis(TimestampMixin, Base):
    __tablename__ = "ats_analyses"
    __table_args__ = (
        CheckConstraint("compatibility_score >= 0 AND compatibility_score <= 100", name="ats_score_range"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    resume_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_title: Mapped[str] = mapped_column(String(200), nullable=False)
    job_description: Mapped[str] = mapped_column(Text, nullable=False)
    compatibility_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    keyword_coverage_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    matched_keywords: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    missing_keywords: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    suggestions: Mapped[list[dict[str, str]]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    section_checks: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, server_default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    resume: Mapped[Resume] = relationship("Resume")


class MockInterviewSession(TimestampMixin, Base):
    __tablename__ = "mock_interview_sessions"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    mode: Mapped[str] = mapped_column(String(40), nullable=False)  # hr | technical | behavioral | company | role
    target_role: Mapped[str] = mapped_column(String(180), nullable=False)
    company_name: Mapped[str | None] = mapped_column(String(180), nullable=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=20, server_default="20", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="in_progress", server_default="in_progress", nullable=False)  # in_progress | completed
    overall_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    evaluation_summary: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    questions: Mapped[list[MockInterviewQuestion]] = relationship(
        "MockInterviewQuestion",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="MockInterviewQuestion.question_order",
    )


class MockInterviewQuestion(TimestampMixin, Base):
    __tablename__ = "mock_interview_questions"
    __table_args__ = (
        UniqueConstraint("session_id", "question_order", name="uq_mock_q_session_order"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("mock_interview_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_order: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    follow_up_hint: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_keywords: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    answer_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    feedback: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    session: Mapped[MockInterviewSession] = relationship("MockInterviewSession", back_populates="questions")


class TechAssessment(TimestampMixin, Base):
    __tablename__ = "tech_assessments"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(140), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)  # dsa | sql | fundamentals | coding
    difficulty: Mapped[str] = mapped_column(String(40), default="intermediate", server_default="intermediate", nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=30, server_default="30", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    questions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)


class TechAssessmentAttempt(TimestampMixin, Base):
    __tablename__ = "tech_assessment_attempts"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    assessment_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("tech_assessments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    score_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    earned_points: Mapped[int] = mapped_column(Integer, nullable=False)
    total_points: Mapped[int] = mapped_column(Integer, nullable=False)
    answers: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, server_default="{}", nullable=False)
    breakdown: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    assessment: Mapped[TechAssessment] = relationship("TechAssessment")
