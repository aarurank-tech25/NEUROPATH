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
    SmallInteger,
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
    from app.models.skill import Skill
    from app.models.user import User


class Course(TimestampMixin, Base):
    __tablename__ = "courses"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(140), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(40), index=True, nullable=False)  # beginner, intermediate, advanced
    source_type: Mapped[str] = mapped_column(
        String(40),
        default="internal",
        server_default="internal",
        nullable=False,
    )  # internal | external_resource
    provider_name: Mapped[str] = mapped_column(String(120), default="NEUROPATH", server_default="NEUROPATH", nullable=False)
    external_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    learning_objectives: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    prerequisites: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    skill_tags: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    estimated_hours: Mapped[int] = mapped_column(Integer, default=4, server_default="4", nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)
    career_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("careers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    career: Mapped[Career | None] = relationship("Career")
    modules: Mapped[list[CourseModule]] = relationship(
        "CourseModule",
        back_populates="course",
        cascade="all, delete-orphan",
        order_by="CourseModule.module_order",
    )
    enrollments: Mapped[list[CourseEnrollment]] = relationship(
        "CourseEnrollment",
        back_populates="course",
        cascade="all, delete-orphan",
    )


class CourseModule(TimestampMixin, Base):
    __tablename__ = "course_modules"
    __table_args__ = (
        UniqueConstraint("course_id", "module_order", name="uq_course_modules_order"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    course_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    module_order: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    course: Mapped[Course] = relationship("Course", back_populates="modules")
    lessons: Mapped[list[Lesson]] = relationship(
        "Lesson",
        back_populates="module",
        cascade="all, delete-orphan",
        order_by="Lesson.lesson_order",
    )


class Lesson(TimestampMixin, Base):
    __tablename__ = "lessons"
    __table_args__ = (
        UniqueConstraint("module_id", "lesson_order", name="uq_lessons_module_order"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    module_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("course_modules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    lesson_order: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    content_type: Mapped[str] = mapped_column(String(40), default="text", server_default="text", nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    code_example: Mapped[str | None] = mapped_column(Text, nullable=True)
    practical_exercise: Mapped[str | None] = mapped_column(Text, nullable=True)
    video_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reference_links: Mapped[list[dict[str, str]]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=20, server_default="20", nullable=False)
    xp_reward: Mapped[int] = mapped_column(Integer, default=25, server_default="25", nullable=False)

    module: Mapped[CourseModule] = relationship("CourseModule", back_populates="lessons")
    skill: Mapped[Skill | None] = relationship("Skill")


class CourseEnrollment(TimestampMixin, Base):
    __tablename__ = "course_enrollments"
    __table_args__ = (
        UniqueConstraint("user_id", "course_id", name="uq_course_enrollments_user_course"),
        CheckConstraint("progress_percent >= 0 AND progress_percent <= 100", name="enrollment_progress_range"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    course_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(32), default="enrolled", server_default="enrolled", nullable=False)  # enrolled | in_progress | completed
    progress_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), server_default="0.00", nullable=False)
    last_lesson_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("lessons.id", ondelete="SET NULL"),
        nullable=True,
    )
    enrolled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship("User")
    course: Mapped[Course] = relationship("Course", back_populates="enrollments")


class LessonProgress(TimestampMixin, Base):
    __tablename__ = "lesson_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_lesson_progress_user_lesson"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    lesson_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("lessons.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    is_completed: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Quiz(TimestampMixin, Base):
    __tablename__ = "quizzes"
    __table_args__ = (
        CheckConstraint("passing_score >= 0 AND passing_score <= 100", name="quiz_passing_score_range"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(140), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    course_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("courses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    skill_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    difficulty: Mapped[str] = mapped_column(String(40), default="beginner", server_default="beginner", nullable=False)
    passing_score: Mapped[int] = mapped_column(Integer, default=70, server_default="70", nullable=False)
    xp_reward: Mapped[int] = mapped_column(Integer, default=75, server_default="75", nullable=False)
    target_proficiency_level: Mapped[int] = mapped_column(SmallInteger, default=3, server_default="3", nullable=False)

    course: Mapped[Course | None] = relationship("Course")
    skill: Mapped[Skill | None] = relationship("Skill")
    questions: Mapped[list[QuizQuestion]] = relationship(
        "QuizQuestion",
        back_populates="quiz",
        cascade="all, delete-orphan",
        order_by="QuizQuestion.question_order",
    )


class QuizQuestion(TimestampMixin, Base):
    __tablename__ = "quiz_questions"
    __table_args__ = (
        UniqueConstraint("quiz_id", "question_order", name="uq_quiz_questions_order"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    quiz_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("quizzes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_order: Mapped[int] = mapped_column(Integer, nullable=False)
    question_type: Mapped[str] = mapped_column(String(32), default="single_choice", server_default="single_choice", nullable=False)  # single_choice | multiple_choice | true_false
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    points: Mapped[int] = mapped_column(Integer, default=1, server_default="1", nullable=False)

    quiz: Mapped[Quiz] = relationship("Quiz", back_populates="questions")
    options: Mapped[list[QuizOption]] = relationship(
        "QuizOption",
        back_populates="question",
        cascade="all, delete-orphan",
        order_by="QuizOption.option_order",
    )


class QuizOption(TimestampMixin, Base):
    __tablename__ = "quiz_options"
    __table_args__ = (
        UniqueConstraint("question_id", "option_order", name="uq_quiz_options_order"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    question_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("quiz_questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    option_order: Mapped[int] = mapped_column(Integer, nullable=False)
    option_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)

    question: Mapped[QuizQuestion] = relationship("QuizQuestion", back_populates="options")


class QuizAttempt(TimestampMixin, Base):
    __tablename__ = "quiz_attempts"
    __table_args__ = (
        CheckConstraint("score_percent >= 0 AND score_percent <= 100", name="quiz_attempt_score_range"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    quiz_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("quizzes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    score_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    earned_points: Mapped[int] = mapped_column(Integer, nullable=False)
    total_points: Mapped[int] = mapped_column(Integer, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    answers: Mapped[dict[str, list[str]]] = mapped_column(JSONB, default=dict, server_default="{}", nullable=False)
    results_breakdown: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    quiz: Mapped[Quiz] = relationship("Quiz")


class ProjectAssignment(TimestampMixin, Base):
    __tablename__ = "project_assignments"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(140), unique=True, index=True, nullable=False)
    career_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("careers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(40), index=True, nullable=False)  # beginner | intermediate | advanced
    description: Mapped[str] = mapped_column(Text, nullable=False)
    objectives: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    required_skills: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    milestones: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]", nullable=False)
    estimated_hours: Mapped[int] = mapped_column(Integer, default=10, server_default="10", nullable=False)
    xp_reward: Mapped[int] = mapped_column(Integer, default=150, server_default="150", nullable=False)

    career: Mapped[Career | None] = relationship("Career")


class ProjectSubmission(TimestampMixin, Base):
    __tablename__ = "project_submissions"
    __table_args__ = (
        UniqueConstraint("user_id", "project_id", name="uq_project_submissions_user_project"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    project_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("project_assignments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(32), default="submitted", server_default="submitted", nullable=False)  # submitted | reviewed | completed
    description: Mapped[str] = mapped_column(Text, nullable=False)
    repository_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    demo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped[ProjectAssignment] = relationship("ProjectAssignment")


class LearningPlannerSettings(TimestampMixin, Base):
    __tablename__ = "learning_planner_settings"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    weekly_hours_target: Mapped[int] = mapped_column(Integer, default=8, server_default="8", nullable=False)
    daily_minutes_goal: Mapped[int] = mapped_column(Integer, default=60, server_default="60", nullable=False)
    preferred_days: Mapped[list[str]] = mapped_column(
        JSONB,
        default=lambda: ["Mon", "Tue", "Wed", "Thu", "Fri"],
        server_default='["Mon", "Tue", "Wed", "Thu", "Fri"]',
        nullable=False,
    )


class LearningTask(TimestampMixin, Base):
    __tablename__ = "learning_tasks"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    roadmap_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("roadmaps.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    task_type: Mapped[str] = mapped_column(String(40), default="study", server_default="study", nullable=False)  # lesson | quiz | project | study | milestone
    scheduled_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=45, server_default="45", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", server_default="pending", nullable=False)  # pending | completed | missed
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AchievementDefinition(TimestampMixin, Base):
    __tablename__ = "achievement_definitions"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="milestone", server_default="milestone", nullable=False)
    xp_bonus: Mapped[int] = mapped_column(Integer, default=50, server_default="50", nullable=False)


class LearningAchievement(TimestampMixin, Base):
    __tablename__ = "learning_achievements"
    __table_args__ = (
        UniqueConstraint("user_id", "achievement_id", name="uq_learning_achievements_user_def"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    achievement_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("achievement_definitions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    awarded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    achievement: Mapped[AchievementDefinition] = relationship("AchievementDefinition")


class UserXPTransaction(TimestampMixin, Base):
    __tablename__ = "user_xp_transactions"
    __table_args__ = (
        UniqueConstraint("user_id", "event_key", name="uq_user_xp_user_event"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_key: Mapped[str] = mapped_column(String(180), nullable=False)
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    xp_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
