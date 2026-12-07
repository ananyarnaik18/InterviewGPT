from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class ResumeUploadResponse(BaseModel):
    id: int
    original_filename: str
    file_extension: str
    file_size_bytes: int
    mime_type: str
    extracted_preview: str
    created_at: datetime


class ResumeAnalyzeRequest(BaseModel):
    resume_id: int
    target_role: str = Field(min_length=2, max_length=150)
    years_of_experience: float = Field(default=0.0, ge=0.0, le=60.0)


class ExtractedProject(BaseModel):
    name: str
    description: str = ""
    technologies: List[str] = Field(default_factory=list)


class ExtractedExperience(BaseModel):
    role: str
    organization: str = ""
    duration: str = ""
    highlights: List[str] = Field(default_factory=list)


class ExtractedEducation(BaseModel):
    degree: str
    institution: str = ""
    year: str = ""


class ExtractedResumeData(BaseModel):
    professional_summary: str = ""
    technical_skills: List[str] = Field(default_factory=list)
    programming_languages: List[str] = Field(default_factory=list)
    frameworks_and_tools: List[str] = Field(default_factory=list)
    education: List[ExtractedEducation] = Field(default_factory=list)
    work_experience: List[ExtractedExperience] = Field(default_factory=list)
    internships: List[ExtractedExperience] = Field(default_factory=list)
    projects: List[ExtractedProject] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)


class ResumeCategoryScores(BaseModel):
    professional_summary: int = Field(ge=0, le=10)
    technical_skills: int = Field(ge=0, le=20)
    projects: int = Field(ge=0, le=20)
    education: int = Field(ge=0, le=10)
    experience_internships: int = Field(ge=0, le=15)
    achievements_certifications: int = Field(ge=0, le=10)
    resume_structure_clarity: int = Field(ge=0, le=15)


class ResumeAnalysisResponse(BaseModel):
    id: int
    resume_id: int
    original_filename: Optional[str] = None
    target_role: str
    years_of_experience: float
    extracted_data: ExtractedResumeData
    category_scores: ResumeCategoryScores
    overall_score: int
    grade: str
    strong_points: List[str]
    missing_information: List[str]
    weak_areas: List[str]
    skills_identified: List[str]
    projects_identified: List[str]
    suggestions: List[str]
    recommended_skills: List[str]
    assessment_disclaimer: str
    created_at: datetime
