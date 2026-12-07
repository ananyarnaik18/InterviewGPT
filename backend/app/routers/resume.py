import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.rate_limit import limiter
from app.models.resume import ResumeAnalysis, UploadedResume
from app.models.user import User
from app.schemas.resume import (
    ExtractedResumeData,
    ResumeAnalysisResponse,
    ResumeAnalyzeRequest,
    ResumeCategoryScores,
    ResumeUploadResponse,
)
from app.services.ai_service import ai_service, compute_resume_grade
from app.services.document_parser import extract_resume_text, validate_resume_file

router = APIRouter(prefix="/resume", tags=["Resume"])

ASSESSMENT_DISCLAIMER = (
    "This score is an AI-generated resume assessment evaluating structure, clarity, and role alignment. "
    "It is not an official employer ATS score and is kept separate from your interview performance score."
)


def _serialize_analysis(analysis: ResumeAnalysis, filename: str | None = None) -> ResumeAnalysisResponse:
    return ResumeAnalysisResponse(
        id=analysis.id,
        resume_id=analysis.resume_id,
        original_filename=filename or (analysis.resume.original_filename if analysis.resume else None),
        target_role=analysis.target_role,
        years_of_experience=float(analysis.years_of_experience),
        extracted_data=ExtractedResumeData.model_validate(analysis.extracted_data_json),
        category_scores=ResumeCategoryScores.model_validate(analysis.category_scores_json),
        overall_score=analysis.overall_score,
        grade=analysis.grade,
        strong_points=list(analysis.strong_points_json or []),
        missing_information=list(analysis.missing_info_json or []),
        weak_areas=list(analysis.weak_areas_json or []),
        skills_identified=list(analysis.skills_identified_json or []),
        projects_identified=list(analysis.projects_identified_json or []),
        suggestions=list(analysis.suggestions_json or []),
        recommended_skills=list(analysis.recommended_skills_json or []),
        assessment_disclaimer=analysis.assessment_disclaimer,
        created_at=analysis.created_at,
    )


@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
async def upload_resume(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    content = await file.read()
    ext, mime_type = validate_resume_file(
        filename=file.filename or "",
        content=content,
        content_type=file.content_type or "",
        max_bytes=settings.max_resume_size_bytes,
    )

    extracted_text = extract_resume_text(ext, content)

    upload_root = Path(settings.UPLOAD_DIR) / f"user_{current_user.id}"
    upload_root.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    file_path = upload_root / stored_filename
    file_path.write_bytes(content)

    resume = UploadedResume(
        user_id=current_user.id,
        original_filename=Path(file.filename or f"resume{ext}").name[:255],
        stored_filename=stored_filename,
        file_path=str(file_path),
        file_extension=ext,
        file_size_bytes=len(content),
        mime_type=mime_type[:120],
        extracted_text=extracted_text,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    preview = extracted_text[:350] + ("..." if len(extracted_text) > 350 else "")
    return ResumeUploadResponse(
        id=resume.id,
        original_filename=resume.original_filename,
        file_extension=resume.file_extension,
        file_size_bytes=resume.file_size_bytes,
        mime_type=resume.mime_type,
        extracted_preview=preview,
        created_at=resume.created_at,
    )


@router.get("/list", response_model=List[ResumeUploadResponse])
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resumes = (
        db.query(UploadedResume)
        .filter(UploadedResume.user_id == current_user.id)
        .order_by(UploadedResume.created_at.desc())
        .all()
    )
    return [
        ResumeUploadResponse(
            id=r.id,
            original_filename=r.original_filename,
            file_extension=r.file_extension,
            file_size_bytes=r.file_size_bytes,
            mime_type=r.mime_type,
            extracted_preview=r.extracted_text[:350] + ("..." if len(r.extracted_text) > 350 else ""),
            created_at=r.created_at,
        )
        for r in resumes
    ]


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(UploadedResume)
        .filter(UploadedResume.id == resume_id, UploadedResume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    try:
        Path(resume.file_path).unlink(missing_ok=True)
    except Exception:
        pass

    db.delete(resume)
    db.commit()
    return None


@router.post("/analyze", response_model=ResumeAnalysisResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("15/minute")
def analyze_resume(
    request: Request,
    payload: ResumeAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(UploadedResume)
        .filter(UploadedResume.id == payload.resume_id, UploadedResume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    clean_role = payload.target_role.strip()
    existing_analysis = (
        db.query(ResumeAnalysis)
        .filter(
            ResumeAnalysis.resume_id == resume.id,
            ResumeAnalysis.user_id == current_user.id,
            ResumeAnalysis.target_role == clean_role,
            ResumeAnalysis.years_of_experience == payload.years_of_experience,
        )
        .order_by(ResumeAnalysis.created_at.desc())
        .first()
    )
    if existing_analysis:
        return _serialize_analysis(existing_analysis, resume.original_filename)

    ai_result = ai_service.analyze_resume(
        resume_text=resume.extracted_text,
        target_role=clean_role,
        years_of_experience=payload.years_of_experience,
    )

    scores = ai_result.category_scores
    overall_score = (
        scores.professional_summary
        + scores.technical_skills
        + scores.projects
        + scores.education
        + scores.experience_internships
        + scores.achievements_certifications
        + scores.resume_structure_clarity
    )
    overall_score = max(0, min(100, overall_score))
    grade = compute_resume_grade(overall_score)

    analysis = ResumeAnalysis(
        resume_id=resume.id,
        user_id=current_user.id,
        target_role=payload.target_role.strip(),
        years_of_experience=payload.years_of_experience,
        extracted_data_json=ai_result.extracted_data.model_dump(),
        category_scores_json=scores.model_dump(),
        overall_score=overall_score,
        grade=grade,
        strong_points_json=ai_result.strong_points,
        missing_info_json=ai_result.missing_information,
        weak_areas_json=ai_result.weak_areas,
        skills_identified_json=ai_result.skills_identified,
        projects_identified_json=ai_result.projects_identified,
        suggestions_json=ai_result.suggestions,
        recommended_skills_json=ai_result.recommended_skills,
        assessment_disclaimer=ASSESSMENT_DISCLAIMER,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return _serialize_analysis(analysis, resume.original_filename)


@router.get("/analysis/{analysis_id}", response_model=ResumeAnalysisResponse)
def get_resume_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.id == analysis_id, ResumeAnalysis.user_id == current_user.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume analysis not found.")
    return _serialize_analysis(analysis)
