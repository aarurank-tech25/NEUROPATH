from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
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
    from app.models.recommendation import Recommendation
    from app.models.roadmap import Roadmap
    from app.models.skill import Skill


class Career(TimestampMixin, Base):
    __tablename__ = "careers"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    experience_level: Mapped[str | None] = mapped_column(String(60), nullable=True)
    growth_outlook: Mapped[str | None] = mapped_column(String(80), nullable=True)
    salary_range_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_range_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="USD", server_default="USD", nullable=False)

    career_skills: Mapped[list[CareerSkill]] = relationship(
        "CareerSkill",
        back_populates="career",
        cascade="all, delete-orphan",
    )
    recommendations: Mapped[list[Recommendation]] = relationship(
        "Recommendation",
        back_populates="career",
        cascade="all, delete-orphan",
    )
    roadmaps: Mapped[list[Roadmap]] = relationship("Roadmap", back_populates="career")


class CareerSkill(TimestampMixin, Base):
    __tablename__ = "career_skills"
    __table_args__ = (
        UniqueConstraint("career_id", "skill_id", name="uq_career_skills_career_skill"),
        CheckConstraint(
            "required_level >= 1 AND required_level <= 5",
            name="required_level_range",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    career_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("careers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    importance_weight: Mapped[Decimal] = mapped_column(
        Numeric(3, 2),
        default=Decimal("1.00"),
        server_default="1.00",
        nullable=False,
    )
    required_level: Mapped[int] = mapped_column(SmallInteger, default=3, server_default="3", nullable=False)
    is_core: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)

    career: Mapped[Career] = relationship("Career", back_populates="career_skills")
    skill: Mapped[Skill] = relationship("Skill", back_populates="career_skills")
