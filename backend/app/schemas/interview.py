from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


DifficultyLevel = Literal["Easy", "Medium", "Difficult"]
AnswerMode = Literal["text", "voice"]


class InterviewStartRequest(BaseModel):
    resume_id: Optional[int] = None
    resume_analysis_id: Optional[int] = None
    target_role: str = Field(min_length=2, max_length=150)
    years_of_experience: float = Field(default=0.0, ge=0.0, le=60.0)
    difficulty: DifficultyLevel = "Medium"
    total_questions: int = Field(default=10, ge=1, le=20)
    voice_mode_enabled: bool = False


class SubmitAnswerRequest(BaseModel):
    question_id: int
    answer_text: str = Field(min_length=1, max_length=15000)
    answer_mode: AnswerMode = "text"


class AnswerEvaluationSchema(BaseModel):
    id: int
    answer_id: int
    technical_accuracy_score: int
    conceptual_understanding_score: int
    explanation_clarity_score: int
    relevance_completeness_score: int
    total_score: int
    grade: str
    feedback_summary: str
    what_went_well: List[str]
    what_was_missing: List[str]
    incorrect_information: List[str]
    correct_explanation: str
    improvement_suggestions: List[str]
    better_answer_example: str
    next_action_hint: str
    created_at: datetime


class InterviewAnswerSchema(BaseModel):
    id: int
    question_id: int
    answer_text: str
    answer_mode: str
    submitted_at: datetime
    evaluation: Optional[AnswerEvaluationSchema] = None


class InterviewQuestionSchema(BaseModel):
    id: int
    question_number: int
    question_text: str
    question_type: str
    topic: str
    difficulty_level: str
    is_follow_up: bool
    parent_question_id: Optional[int] = None
    rationale: Optional[str] = None
    created_at: datetime
    answer: Optional[InterviewAnswerSchema] = None


class InterviewSessionResponse(BaseModel):
    id: int
    resume_id: Optional[int] = None
    resume_analysis_id: Optional[int] = None
    target_role: str
    years_of_experience: float
    difficulty: str
    total_questions: int
    current_question_number: int
    status: str
    voice_mode_enabled: bool
    started_at: datetime
    completed_at: Optional[datetime] = None
    questions: List[InterviewQuestionSchema] = Field(default_factory=list)
    current_question: Optional[InterviewQuestionSchema] = None


class SubmitAnswerResponse(BaseModel):
    session_id: int
    question_id: int
    answer: InterviewAnswerSchema
    evaluation: AnswerEvaluationSchema
    can_proceed_next: bool
    is_last_question: bool
