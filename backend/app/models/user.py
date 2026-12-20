from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.assessment import CareerAssessment
    from app.models.experience import Experience
    from app.models.profile import Profile
    from app.models.recommendation import Recommendation
    from app.models.resume import Resume
    from app.models.roadmap import Roadmap
    from app.models.skill import UserSkill


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="student", server_default="student", nullable=False)
    token_version: Mapped[int] = mapped_column(Integer, default=1, server_default="1", nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    profile: Mapped[Profile | None] = relationship(
        "Profile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    user_skills: Mapped[list[UserSkill]] = relationship(
        "UserSkill",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    resumes: Mapped[list[Resume]] = relationship(
        "Resume",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    recommendations: Mapped[list[Recommendation]] = relationship(
        "Recommendation",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    roadmaps: Mapped[list[Roadmap]] = relationship(
        "Roadmap",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    experiences: Mapped[list[Experience]] = relationship(
        "Experience",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="Experience.start_date.desc()",
    )
    career_assessment: Mapped[CareerAssessment | None] = relationship(
        "CareerAssessment",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
