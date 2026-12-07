from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.rate_limit import limiter
from app.models.interview import (
    AnswerEvaluation,
    InterviewAnswer,
    InterviewQuestion,
    InterviewReport,
    InterviewSession,
)
from app.models.resume import ResumeAnalysis, UploadedResume
from app.models.user import User
from app.schemas.interview import (
    AnswerEvaluationSchema,
    InterviewAnswerSchema,
    InterviewQuestionSchema,
    InterviewSessionResponse,
    InterviewStartRequest,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
)
from app.services.ai_service import ai_service, compute_interview_grade

router = APIRouter(prefix="/interview", tags=["Interview"])


def _serialize_evaluation(ev: AnswerEvaluation) -> AnswerEvaluationSchema:
    return AnswerEvaluationSchema(
        id=ev.id,
        answer_id=ev.answer_id,
        technical_accuracy_score=ev.technical_accuracy_score,
        conceptual_understanding_score=ev.conceptual_understanding_score,
        explanation_clarity_score=ev.explanation_clarity_score,
        relevance_completeness_score=ev.relevance_completeness_score,
        total_score=ev.total_score,
        grade=ev.grade,
        feedback_summary=ev.feedback_summary,
        what_went_well=list(ev.what_went_well_json or []),
        what_was_missing=list(ev.what_was_missing_json or []),
        incorrect_information=list(ev.incorrect_info_json or []),
        correct_explanation=ev.correct_explanation,
        improvement_suggestions=list(ev.improvement_suggestions_json or []),
        better_answer_example=ev.better_answer_example,
        next_action_hint=ev.next_action_hint,
        created_at=ev.created_at,
    )


def _serialize_question(q: InterviewQuestion) -> InterviewQuestionSchema:
    ans_schema = None
    if q.answer:
        eval_schema = _serialize_evaluation(q.answer.evaluation) if q.answer.evaluation else None
        ans_schema = InterviewAnswerSchema(
            id=q.answer.id,
            question_id=q.answer.question_id,
            answer_text=q.answer.answer_text,
            answer_mode=q.answer.answer_mode,
            submitted_at=q.answer.submitted_at,
            evaluation=eval_schema,
        )
    return InterviewQuestionSchema(
        id=q.id,
        question_number=q.question_number,
        question_text=q.question_text,
        question_type=q.question_type,
        topic=q.topic,
        difficulty_level=q.difficulty_level,
        is_follow_up=q.is_follow_up,
        parent_question_id=q.parent_question_id,
        rationale=q.rationale,
        created_at=q.created_at,
        answer=ans_schema,
    )


def _serialize_session(session: InterviewSession) -> InterviewSessionResponse:
    questions = [_serialize_question(q) for q in sorted(session.questions, key=lambda x: x.question_number)]
    current_q = next((q for q in questions if q.question_number == session.current_question_number), None)
    if current_q is None and questions:
        current_q = questions[-1]
    return InterviewSessionResponse(
        id=session.id,
        resume_id=session.resume_id,
        resume_analysis_id=session.resume_analysis_id,
        target_role=session.target_role,
        years_of_experience=float(session.years_of_experience),
        difficulty=session.difficulty,
        total_questions=session.total_questions,
        current_question_number=session.current_question_number,
        status=session.status,
        voice_mode_enabled=session.voice_mode_enabled,
        started_at=session.started_at,
        completed_at=session.completed_at,
        questions=questions,
        current_question=current_q,
    )


def _build_resume_context(session: InterviewSession, db: Session) -> Dict[str, Any]:
    if session.resume_analysis:
        analysis = session.resume_analysis
        return {
            "extracted_data": analysis.extracted_data_json,
            "skills_identified": analysis.skills_identified_json,
            "projects_identified": analysis.projects_identified_json,
        }
    if session.resume_id:
        resume = db.query(UploadedResume).filter(UploadedResume.id == session.resume_id).first()
        if resume:
            return {"raw_resume_excerpt": resume.extracted_text[:6000]}
    return {"note": "No resume uploaded; tailor questions strictly to target role, experience, and difficulty."}


def _get_owned_session(session_id: int, user_id: int, db: Session) -> InterviewSession:
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == user_id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview session not found.")
    return session


@router.post("/start", response_model=InterviewSessionResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("15/minute")
def start_interview(
    request: Request,
    payload: InterviewStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume: Optional[UploadedResume] = None
    analysis: Optional[ResumeAnalysis] = None

    if payload.resume_analysis_id is not None:
        analysis = (
            db.query(ResumeAnalysis)
            .filter(
                ResumeAnalysis.id == payload.resume_analysis_id,
                ResumeAnalysis.user_id == current_user.id,
            )
            .first()
        )
        if not analysis:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume analysis not found.")
        resume = analysis.resume
    elif payload.resume_id is not None:
        resume = (
            db.query(UploadedResume)
            .filter(UploadedResume.id == payload.resume_id, UploadedResume.user_id == current_user.id)
            .first()
        )
        if not resume:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Uploaded resume not found.")
        analysis = (
            db.query(ResumeAnalysis)
            .filter(ResumeAnalysis.resume_id == resume.id, ResumeAnalysis.user_id == current_user.id)
            .order_by(ResumeAnalysis.created_at.desc())
            .first()
        )
    else:
        # Automatically attach user's latest resume/analysis if present
        analysis = (
            db.query(ResumeAnalysis)
            .filter(ResumeAnalysis.user_id == current_user.id)
            .order_by(ResumeAnalysis.created_at.desc())
            .first()
        )
        if analysis:
            resume = analysis.resume
        else:
            resume = (
                db.query(UploadedResume)
                .filter(UploadedResume.user_id == current_user.id)
                .order_by(UploadedResume.created_at.desc())
                .first()
            )

    session = InterviewSession(
        user_id=current_user.id,
        resume_id=resume.id if resume else None,
        resume_analysis_id=analysis.id if analysis else None,
        target_role=payload.target_role.strip(),
        years_of_experience=payload.years_of_experience,
        difficulty=payload.difficulty,
        total_questions=payload.total_questions,
        current_question_number=1,
        status="in_progress",
        voice_mode_enabled=payload.voice_mode_enabled,
    )
    db.add(session)
    db.flush()

    resume_context = _build_resume_context(session, db)
    q1_ai = ai_service.generate_interview_question(
        target_role=session.target_role,
        years_of_experience=float(session.years_of_experience),
        base_difficulty=session.difficulty,
        question_number=1,
        total_questions=session.total_questions,
        resume_summary_context=resume_context,
        history=[],
    )

    q1 = InterviewQuestion(
        session_id=session.id,
        question_number=1,
        question_text=q1_ai.question_text,
        question_type=q1_ai.question_type,
        topic=q1_ai.topic[:150],
        difficulty_level=q1_ai.difficulty_level,
        is_follow_up=False,
        rationale=q1_ai.rationale,
    )
    db.add(q1)
    db.commit()
    db.refresh(session)
    return _serialize_session(session)


@router.get("/{session_id}", response_model=InterviewSessionResponse)
def get_interview_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _get_owned_session(session_id, current_user.id, db)
    return _serialize_session(session)


@router.post("/{session_id}/answer", response_model=SubmitAnswerResponse)
@limiter.limit("30/minute")
def submit_answer(
    request: Request,
    session_id: int,
    payload: SubmitAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _get_owned_session(session_id, current_user.id, db)
    if session.status != "in_progress":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This interview session has already ended.",
        )

    question = (
        db.query(InterviewQuestion)
        .filter(
            InterviewQuestion.id == payload.question_id,
            InterviewQuestion.session_id == session.id,
        )
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found in this session.")

    existing_answer = (
        db.query(InterviewAnswer).filter(InterviewAnswer.question_id == question.id).first()
    )
    if existing_answer:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An answer has already been submitted for this question.",
        )

    cleaned_answer = payload.answer_text.strip()
    if not cleaned_answer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Answer text cannot be empty.",
        )

    resume_context = _build_resume_context(session, db)
    eval_ai = ai_service.evaluate_answer(
        target_role=session.target_role,
        years_of_experience=float(session.years_of_experience),
        difficulty=question.difficulty_level,
        question_text=question.question_text,
        question_type=question.question_type,
        topic=question.topic,
        candidate_answer=cleaned_answer,
        resume_summary_context=resume_context,
    )

    tech = max(0, min(40, eval_ai.technical_accuracy_score))
    concept = max(0, min(25, eval_ai.conceptual_understanding_score))
    clarity = max(0, min(20, eval_ai.explanation_clarity_score))
    relevance = max(0, min(15, eval_ai.relevance_completeness_score))
    total_score = tech + concept + clarity + relevance
    grade = compute_interview_grade(total_score)

    answer = InterviewAnswer(
        question_id=question.id,
        session_id=session.id,
        user_id=current_user.id,
        answer_text=cleaned_answer,
        answer_mode=payload.answer_mode,
    )
    db.add(answer)
    db.flush()

    evaluation = AnswerEvaluation(
        answer_id=answer.id,
        session_id=session.id,
        technical_accuracy_score=tech,
        conceptual_understanding_score=concept,
        explanation_clarity_score=clarity,
        relevance_completeness_score=relevance,
        total_score=total_score,
        grade=grade,
        feedback_summary=eval_ai.feedback_summary,
        what_went_well_json=eval_ai.what_went_well,
        what_was_missing_json=eval_ai.what_was_missing,
        incorrect_info_json=eval_ai.incorrect_information,
        correct_explanation=eval_ai.correct_explanation,
        improvement_suggestions_json=eval_ai.improvement_suggestions,
        better_answer_example=eval_ai.better_answer_example,
        next_action_hint=eval_ai.next_action_hint,
    )
    db.add(evaluation)
    db.commit()
    db.refresh(answer)
    db.refresh(evaluation)

    eval_schema = _serialize_evaluation(evaluation)
    ans_schema = InterviewAnswerSchema(
        id=answer.id,
        question_id=answer.question_id,
        answer_text=answer.answer_text,
        answer_mode=answer.answer_mode,
        submitted_at=answer.submitted_at,
        evaluation=eval_schema,
    )
    is_last = question.question_number >= session.total_questions
    return SubmitAnswerResponse(
        session_id=session.id,
        question_id=question.id,
        answer=ans_schema,
        evaluation=eval_schema,
        can_proceed_next=not is_last,
        is_last_question=is_last,
    )


@router.post("/{session_id}/next-question", response_model=InterviewSessionResponse)
@limiter.limit("30/minute")
def next_question(
    request: Request,
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _get_owned_session(session_id, current_user.id, db)
    if session.status != "in_progress":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot generate next question for a completed session.",
        )

    questions = sorted(session.questions, key=lambda x: x.question_number)
    latest_q = questions[-1] if questions else None
    if latest_q and not latest_q.answer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please submit an answer to the current question before proceeding.",
        )

    next_num = (latest_q.question_number if latest_q else 0) + 1
    if next_num > session.total_questions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="All planned interview questions have been asked. Complete the interview to view your report.",
        )

    history_payload = []
    for q in questions:
        ev = q.answer.evaluation if (q.answer and q.answer.evaluation) else None
        history_payload.append(
            {
                "question_number": q.question_number,
                "question_type": q.question_type,
                "topic": q.topic,
                "difficulty_level": q.difficulty_level,
                "question_text": q.question_text,
                "answer_text": q.answer.answer_text if q.answer else "",
                "score": ev.total_score if ev else None,
                "next_action_hint": ev.next_action_hint if ev else "maintain",
            }
        )

    resume_context = _build_resume_context(session, db)
    next_ai = ai_service.generate_interview_question(
        target_role=session.target_role,
        years_of_experience=float(session.years_of_experience),
        base_difficulty=session.difficulty,
        question_number=next_num,
        total_questions=session.total_questions,
        resume_summary_context=resume_context,
        history=history_payload,
    )

    # Guard against accidental chained follow-ups if previous question was already a follow-up
    is_follow_up = next_ai.is_follow_up and not (latest_q and latest_q.is_follow_up)
    q_type = "follow_up" if is_follow_up else (
        next_ai.question_type if next_ai.question_type != "follow_up" else "technical"
    )

    new_q = InterviewQuestion(
        session_id=session.id,
        question_number=next_num,
        question_text=next_ai.question_text,
        question_type=q_type,
        topic=next_ai.topic[:150],
        difficulty_level=next_ai.difficulty_level,
        is_follow_up=is_follow_up,
        parent_question_id=latest_q.id if (is_follow_up and latest_q) else None,
        rationale=next_ai.rationale,
    )
    db.add(new_q)
    session.current_question_number = next_num
    db.commit()
    db.refresh(session)
    return _serialize_session(session)


@router.post("/{session_id}/complete")
@limiter.limit("15/minute")
def complete_interview(
    request: Request,
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _get_owned_session(session_id, current_user.id, db)

    if session.report:
        return {"session_id": session.id, "report_id": session.report.id, "status": session.status}

    answered_questions = [
        q for q in sorted(session.questions, key=lambda x: x.question_number)
        if q.answer is not None and q.answer.evaluation is not None
    ]
    if not answered_questions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please answer at least one question before completing the interview.",
        )

    evals = [q.answer.evaluation for q in answered_questions]
    count = len(evals)

    avg_interview_score = round(sum(e.total_score for e in evals) / count, 2)
    overall_grade = compute_interview_grade(avg_interview_score)

    tech_pct = round(sum((e.technical_accuracy_score / 40.0) * 100.0 for e in evals) / count, 1)
    concept_pct = round(sum((e.conceptual_understanding_score / 25.0) * 100.0 for e in evals) / count, 1)
    clarity_pct = round(sum((e.explanation_clarity_score / 20.0) * 100.0 for e in evals) / count, 1)
    relevance_pct = round(sum((e.relevance_completeness_score / 15.0) * 100.0 for e in evals) / count, 1)

    qa_records = [
        {
            "question_number": q.question_number,
            "topic": q.topic,
            "type": q.question_type,
            "difficulty": q.difficulty_level,
            "question": q.question_text,
            "answer": q.answer.answer_text[:1000],
            "score": q.answer.evaluation.total_score,
            "grade": q.answer.evaluation.grade,
            "what_went_well": q.answer.evaluation.what_went_well_json,
            "what_was_missing": q.answer.evaluation.what_was_missing_json,
        }
        for q in answered_questions
    ]

    report_ai = ai_service.generate_final_report_insights(
        target_role=session.target_role,
        years_of_experience=float(session.years_of_experience),
        difficulty=session.difficulty,
        average_score=avg_interview_score,
        qa_records=qa_records,
    )

    breakdown = {
        "technical_knowledge": tech_pct,
        "conceptual_understanding": concept_pct,
        "communication_clarity": clarity_pct,
        "problem_solving_ability": float(report_ai.problem_solving_ability_score),
        "answer_relevance": relevance_pct,
    }

    resume_score_snapshot = session.resume_analysis.overall_score if session.resume_analysis else None

    report = InterviewReport(
        session_id=session.id,
        user_id=current_user.id,
        resume_score_snapshot=resume_score_snapshot,
        interview_score=avg_interview_score,
        overall_grade=overall_grade,
        breakdown_json=breakdown,
        strengths_json=report_ai.strengths,
        weaknesses_json=report_ai.weaknesses,
        improvement_plan_json=[item.model_dump() for item in report_ai.improvement_plan],
        summary_notes=report_ai.summary_notes,
    )
    db.add(report)

    session.status = "completed" if len(answered_questions) >= session.total_questions else "ended_early"
    session.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)

    db.commit()
    db.refresh(report)
    return {"session_id": session.id, "report_id": report.id, "status": session.status}
