from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, JSON, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, PKType


class UploadedResume(Base):
    __tablename__ = "uploaded_resumes"

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_extension: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text().with_variant(Text(length=2**31 - 1), "mysql"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="resumes")
    analyses: Mapped[List["ResumeAnalysis"]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )


class ResumeAnalysis(Base):
    __tablename__ = "resume_analyses"

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("uploaded_resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_role: Mapped[str] = mapped_column(String(150), nullable=False)
    years_of_experience: Mapped[float] = mapped_column(Numeric(4, 1), nullable=False, default=0.0)
    extracted_data_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    category_scores_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)
    grade: Mapped[str] = mapped_column(String(50), nullable=False)
    strong_points_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    missing_info_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    weak_areas_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    skills_identified_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    projects_identified_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    suggestions_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    recommended_skills_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    assessment_disclaimer: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="AI-generated resume assessment (not an employer ATS score).",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    resume: Mapped["UploadedResume"] = relationship(back_populates="analyses")
