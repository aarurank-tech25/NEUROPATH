from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.career import CareerSkill
    from app.models.user import User


class Skill(TimestampMixin, Base):
    __tablename__ = "skills"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    user_skills: Mapped[list[UserSkill]] = relationship(
        "UserSkill",
        back_populates="skill",
        cascade="all, delete-orphan",
    )
    career_skills: Mapped[list[CareerSkill]] = relationship(
        "CareerSkill",
        back_populates="skill",
        cascade="all, delete-orphan",
    )


class UserSkill(TimestampMixin, Base):
    __tablename__ = "user_skills"
    __table_args__ = (
        UniqueConstraint("user_id", "skill_id", name="uq_user_skills_user_skill"),
        CheckConstraint(
            "proficiency_level >= 1 AND proficiency_level <= 5",
            name="proficiency_range",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    proficiency_level: Mapped[int] = mapped_column(SmallInteger, default=3, nullable=False)
    years_experience: Mapped[Decimal | None] = mapped_column(Numeric(4, 1), nullable=True)
    source: Mapped[str] = mapped_column(String(50), default="manual", server_default="manual", nullable=False)

    user: Mapped[User] = relationship("User", back_populates="user_skills")
    skill: Mapped[Skill] = relationship("Skill", back_populates="user_skills")
