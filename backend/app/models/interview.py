from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, PKType


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resume_id: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("uploaded_resumes.id", ondelete="SET NULL"), nullable=True
    )
    resume_analysis_id: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("resume_analyses.id", ondelete="SET NULL"), nullable=True
    )
    target_role: Mapped[str] = mapped_column(String(150), nullable=False)
    years_of_experience: Mapped[float] = mapped_column(Numeric(4, 1), nullable=False, default=0.0)
    difficulty: Mapped[str] = mapped_column(
        Enum("Easy", "Medium", "Difficult", name="session_difficulty_enum"),
        nullable=False,
        default="Medium",
    )
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    current_question_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(
        Enum("in_progress", "completed", "ended_early", name="session_status_enum"),
        nullable=False,
        default="in_progress",
        index=True,
    )
    voice_mode_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="interview_sessions")
    resume: Mapped[Optional["UploadedResume"]] = relationship()
    resume_analysis: Mapped[Optional["ResumeAnalysis"]] = relationship()
    questions: Mapped[List["InterviewQuestion"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="InterviewQuestion.question_number",
    )
    report: Mapped[Optional["InterviewReport"]] = relationship(
        back_populates="session", uselist=False, cascade="all, delete-orphan"
    )


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"
    __table_args__ = (
        UniqueConstraint("session_id", "question_number", name="uq_session_question_num"),
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_number: Mapped[int] = mapped_column(Integer, nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(
        Enum("technical", "project", "hr", "follow_up", name="question_type_enum"),
        nullable=False,
        default="technical",
    )
    topic: Mapped[str] = mapped_column(String(150), nullable=False)
    difficulty_level: Mapped[str] = mapped_column(
        Enum("Easy", "Medium", "Difficult", name="question_difficulty_enum"),
        nullable=False,
        default="Medium",
    )
    is_follow_up: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    parent_question_id: Mapped[Optional[int]] = mapped_column(
        PKType, ForeignKey("interview_questions.id", ondelete="SET NULL"), nullable=True
    )
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    session: Mapped["InterviewSession"] = relationship(back_populates="questions")
    answer: Mapped[Optional["InterviewAnswer"]] = relationship(
        back_populates="question", uselist=False, cascade="all, delete-orphan"
    )


class InterviewAnswer(Base):
    __tablename__ = "interview_answers"

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    question_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("interview_questions.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    session_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    answer_text: Mapped[str] = mapped_column(
        Text().with_variant(Text(length=2**31 - 1), "mysql"), nullable=False
    )
    answer_mode: Mapped[str] = mapped_column(
        Enum("text", "voice", name="answer_mode_enum"), nullable=False, default="text"
    )
    submitted_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    question: Mapped["InterviewQuestion"] = relationship(back_populates="answer")
    evaluation: Mapped[Optional["AnswerEvaluation"]] = relationship(
        back_populates="answer", uselist=False, cascade="all, delete-orphan"
    )


class AnswerEvaluation(Base):
    __tablename__ = "answer_evaluations"

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    answer_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("interview_answers.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    session_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    technical_accuracy_score: Mapped[int] = mapped_column(Integer, nullable=False)
    conceptual_understanding_score: Mapped[int] = mapped_column(Integer, nullable=False)
    explanation_clarity_score: Mapped[int] = mapped_column(Integer, nullable=False)
    relevance_completeness_score: Mapped[int] = mapped_column(Integer, nullable=False)
    total_score: Mapped[int] = mapped_column(Integer, nullable=False)
    grade: Mapped[str] = mapped_column(String(50), nullable=False)
    feedback_summary: Mapped[str] = mapped_column(Text, nullable=False)
    what_went_well_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    what_was_missing_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    incorrect_info_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    correct_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    improvement_suggestions_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    better_answer_example: Mapped[str] = mapped_column(Text, nullable=False)
    next_action_hint: Mapped[str] = mapped_column(
        Enum(
            "increase_difficulty",
            "maintain",
            "simplify",
            "follow_up",
            name="next_action_hint_enum",
        ),
        nullable=False,
        default="maintain",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    answer: Mapped["InterviewAnswer"] = relationship(back_populates="evaluation")


class InterviewReport(Base):
    __tablename__ = "interview_reports"

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("interview_sessions.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resume_score_snapshot: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    interview_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    overall_grade: Mapped[str] = mapped_column(String(50), nullable=False)
    breakdown_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    strengths_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    weaknesses_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    improvement_plan_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    summary_notes: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    session: Mapped["InterviewSession"] = relationship(back_populates="report")
