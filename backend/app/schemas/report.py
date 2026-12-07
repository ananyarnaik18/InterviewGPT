from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class PerformanceBreakdown(BaseModel):
    technical_knowledge: float
    conceptual_understanding: float
    communication_clarity: float
    problem_solving_ability: float
    answer_relevance: float


class ImprovementPlanDay(BaseModel):
    day: str
    focus: str
    tasks: List[str]


class QuestionReportItem(BaseModel):
    question_number: int
    question_text: str
    question_type: str
    topic: str
    difficulty_level: str
    answer_text: str
    answer_mode: str
    score: int
    grade: str
    feedback_summary: str
    what_went_well: List[str]
    what_was_missing: List[str]
    incorrect_information: List[str]
    correct_explanation: str
    improvement_suggestions: List[str]
    better_answer_example: str


class InterviewReportResponse(BaseModel):
    id: int
    session_id: int
    candidate_name: str
    candidate_email: str
    target_role: str
    years_of_experience: float
    difficulty: str
    total_questions_planned: int
    questions_answered: int
    resume_score_snapshot: Optional[int] = None
    resume_grade_snapshot: Optional[str] = None
    interview_score: float
    overall_grade: str
    breakdown: PerformanceBreakdown
    strengths: List[str]
    weaknesses: List[str]
    improvement_plan: List[ImprovementPlanDay]
    summary_notes: str
    questions: List[QuestionReportItem]
    started_at: datetime
    completed_at: Optional[datetime] = None
    created_at: datetime


class InterviewHistoryItem(BaseModel):
    session_id: int
    date_time: datetime
    target_role: str
    years_of_experience: float
    difficulty: str
    resume_score: Optional[int] = None
    interview_score: Optional[float] = None
    overall_grade: Optional[str] = None
    total_questions: int
    questions_answered: int
    status: str


class ScoreTrendPoint(BaseModel):
    label: str
    date: str
    interview_score: float
    resume_score: Optional[int] = None


class DashboardStatsResponse(BaseModel):
    candidate_name: str
    total_interviews_completed: int
    average_interview_score: float
    highest_interview_score: float
    latest_resume_score: Optional[int] = None
    latest_resume_grade: Optional[str] = None
    latest_resume_analysis_id: Optional[int] = None
    recommended_skills: List[str]
    score_trend: List[ScoreTrendPoint]
    recent_interviews: List[InterviewHistoryItem]
