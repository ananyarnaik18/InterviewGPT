from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.interview import InterviewSession
from app.models.resume import ResumeAnalysis
from app.models.user import User
from app.schemas.report import DashboardStatsResponse, InterviewHistoryItem, ScoreTrendPoint

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def _build_history_items(sessions: List[InterviewSession]) -> List[InterviewHistoryItem]:
    items = []
    for s in sessions:
        answered_count = sum(1 for q in s.questions if q.answer is not None)
        resume_score = (
            s.report.resume_score_snapshot
            if s.report and s.report.resume_score_snapshot is not None
            else (s.resume_analysis.overall_score if s.resume_analysis else None)
        )
        items.append(
            InterviewHistoryItem(
                session_id=s.id,
                date_time=s.completed_at or s.started_at,
                target_role=s.target_role,
                years_of_experience=float(s.years_of_experience),
                difficulty=s.difficulty,
                resume_score=resume_score,
                interview_score=float(s.report.interview_score) if s.report else None,
                overall_grade=s.report.overall_grade if s.report else None,
                total_questions=s.total_questions,
                questions_answered=answered_count,
                status=s.status,
            )
        )
    return items


@router.get("/stats", response_model=DashboardStatsResponse)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == current_user.id)
        .order_by(InterviewSession.started_at.desc())
        .all()
    )
    completed_with_reports = [s for s in sessions if s.report is not None]

    total_completed = len(completed_with_reports)
    scores = [float(s.report.interview_score) for s in completed_with_reports]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    highest_score = round(max(scores), 1) if scores else 0.0

    latest_analysis = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.user_id == current_user.id)
        .order_by(ResumeAnalysis.created_at.desc())
        .first()
    )

    # Trend ordered chronologically for charts
    chronological = list(reversed(completed_with_reports[-10:]))
    trend = [
        ScoreTrendPoint(
            label=f"#{idx + 1} {s.target_role[:14]}",
            date=(s.completed_at or s.started_at).strftime("%b %d"),
            interview_score=float(s.report.interview_score),
            resume_score=s.report.resume_score_snapshot,
        )
        for idx, s in enumerate(chronological)
    ]

    history_items = _build_history_items(sessions[:5])

    return DashboardStatsResponse(
        candidate_name=current_user.full_name,
        total_interviews_completed=total_completed,
        average_interview_score=avg_score,
        highest_interview_score=highest_score,
        latest_resume_score=latest_analysis.overall_score if latest_analysis else None,
        latest_resume_grade=latest_analysis.grade if latest_analysis else None,
        latest_resume_analysis_id=latest_analysis.id if latest_analysis else None,
        recommended_skills=list(latest_analysis.recommended_skills_json or []) if latest_analysis else [],
        score_trend=trend,
        recent_interviews=history_items,
    )


@router.get("/history", response_model=List[InterviewHistoryItem])
def get_interview_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == current_user.id)
        .order_by(InterviewSession.started_at.desc())
        .all()
    )
    return _build_history_items(sessions)
