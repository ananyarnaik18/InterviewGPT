from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.interview import InterviewReport, InterviewSession
from app.models.user import User
from app.schemas.report import (
    ImprovementPlanDay,
    InterviewReportResponse,
    PerformanceBreakdown,
    QuestionReportItem,
)
from app.services.pdf_report import generate_interview_report_pdf

router = APIRouter(prefix="/reports", tags=["Reports"])


def _build_report_response(session: InterviewSession, report: InterviewReport, user: User) -> InterviewReportResponse:
    answered_questions = [
        q for q in sorted(session.questions, key=lambda x: x.question_number)
        if q.answer is not None and q.answer.evaluation is not None
    ]
    q_items = [
        QuestionReportItem(
            question_number=q.question_number,
            question_text=q.question_text,
            question_type=q.question_type,
            topic=q.topic,
            difficulty_level=q.difficulty_level,
            answer_text=q.answer.answer_text,
            answer_mode=q.answer.answer_mode,
            score=q.answer.evaluation.total_score,
            grade=q.answer.evaluation.grade,
            feedback_summary=q.answer.evaluation.feedback_summary,
            what_went_well=list(q.answer.evaluation.what_went_well_json or []),
            what_was_missing=list(q.answer.evaluation.what_was_missing_json or []),
            incorrect_information=list(q.answer.evaluation.incorrect_info_json or []),
            correct_explanation=q.answer.evaluation.correct_explanation,
            improvement_suggestions=list(q.answer.evaluation.improvement_suggestions_json or []),
            better_answer_example=q.answer.evaluation.better_answer_example,
        )
        for q in answered_questions
    ]

    resume_grade = session.resume_analysis.grade if session.resume_analysis else None

    return InterviewReportResponse(
        id=report.id,
        session_id=session.id,
        candidate_name=user.full_name,
        candidate_email=user.email,
        target_role=session.target_role,
        years_of_experience=float(session.years_of_experience),
        difficulty=session.difficulty,
        total_questions_planned=session.total_questions,
        questions_answered=len(q_items),
        resume_score_snapshot=report.resume_score_snapshot,
        resume_grade_snapshot=resume_grade,
        interview_score=float(report.interview_score),
        overall_grade=report.overall_grade,
        breakdown=PerformanceBreakdown.model_validate(report.breakdown_json),
        strengths=list(report.strengths_json or []),
        weaknesses=list(report.weaknesses_json or []),
        improvement_plan=[ImprovementPlanDay.model_validate(d) for d in (report.improvement_plan_json or [])],
        summary_notes=report.summary_notes,
        questions=q_items,
        started_at=session.started_at,
        completed_at=session.completed_at,
        created_at=report.created_at,
    )


@router.get("/{interview_id}", response_model=InterviewReportResponse)
def get_interview_report(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == interview_id, InterviewSession.user_id == current_user.id)
        .first()
    )
    if not session or not session.report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview report not found. Complete the interview first.",
        )
    return _build_report_response(session, session.report, current_user)


@router.get("/{interview_id}/download")
def download_interview_report_pdf(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == interview_id, InterviewSession.user_id == current_user.id)
        .first()
    )
    if not session or not session.report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview report not found.",
        )

    report_data = _build_report_response(session, session.report, current_user)
    pdf_bytes = generate_interview_report_pdf(report_data)

    safe_role = "".join(c if c.isalnum() else "_" for c in session.target_role).strip("_") or "interview"
    filename = f"InterviewGPT_Report_{safe_role}_{session.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
