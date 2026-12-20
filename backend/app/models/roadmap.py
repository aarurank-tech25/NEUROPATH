from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.career import Career
    from app.models.skill import Skill
    from app.models.user import User


class Roadmap(TimestampMixin, Base):
    __tablename__ = "roadmaps"
    __table_args__ = (
        CheckConstraint(
            "progress_percent >= 0 AND progress_percent <= 100",
            name="progress_percent_range",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    career_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("careers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_duration_weeks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active", server_default="active", nullable=False)
    progress_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        default=Decimal("0.00"),
        server_default="0.00",
        nullable=False,
    )

    user: Mapped[User] = relationship("User", back_populates="roadmaps")
    career: Mapped[Career | None] = relationship("Career", back_populates="roadmaps")
    steps: Mapped[list[RoadmapStep]] = relationship(
        "RoadmapStep",
        back_populates="roadmap",
        cascade="all, delete-orphan",
        order_by="RoadmapStep.step_order",
    )


class RoadmapStep(TimestampMixin, Base):
    __tablename__ = "roadmap_steps"
    __table_args__ = (
        UniqueConstraint("roadmap_id", "step_order", name="uq_roadmap_steps_order"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    roadmap_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("roadmaps.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    resource_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    estimated_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    phase_level: Mapped[str] = mapped_column(String(40), default="foundation", server_default="foundation", nullable=False)
    milestone_type: Mapped[str] = mapped_column(String(40), default="skill", server_default="skill", nullable=False)
    proficiency_gap: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    priority_label: Mapped[str] = mapped_column(String(24), default="core", server_default="core", nullable=False)
    is_completed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    roadmap: Mapped[Roadmap] = relationship("Roadmap", back_populates="steps")
    skill: Mapped[Skill | None] = relationship("Skill")
