from typing import Any, Dict, List, Literal, Type, TypeVar

import httpx
from fastapi import HTTPException, status
from google import genai
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.schemas.resume import ExtractedResumeData, ResumeCategoryScores

T = TypeVar("T", bound=BaseModel)


# ---------- Structured Output Schemas for AI Service ----------

class AIResumeEvaluationOutput(BaseModel):
    extracted_data: ExtractedResumeData
    category_scores: ResumeCategoryScores
    strong_points: List[str] = Field(min_length=1)
    missing_information: List[str] = Field(default_factory=list)
    weak_areas: List[str] = Field(default_factory=list)
    skills_identified: List[str] = Field(default_factory=list)
    projects_identified: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(min_length=1)
    recommended_skills: List[str] = Field(default_factory=list)


class AIQuestionOutput(BaseModel):
    question_text: str = Field(min_length=10)
    question_type: Literal["technical", "project", "hr", "follow_up"]
    topic: str = Field(min_length=2, max_length=140)
    difficulty_level: Literal["Easy", "Medium", "Difficult"]
    is_follow_up: bool = False
    rationale: str = Field(default="")


class AIAnswerEvaluationOutput(BaseModel):
    technical_accuracy_score: int = Field(ge=0, le=40)
    conceptual_understanding_score: int = Field(ge=0, le=25)
    explanation_clarity_score: int = Field(ge=0, le=20)
    relevance_completeness_score: int = Field(ge=0, le=15)
    feedback_summary: str = Field(min_length=10)
    what_went_well: List[str] = Field(default_factory=list)
    what_was_missing: List[str] = Field(default_factory=list)
    incorrect_information: List[str] = Field(default_factory=list)
    correct_explanation: str = Field(min_length=10)
    improvement_suggestions: List[str] = Field(default_factory=list)
    better_answer_example: str = Field(min_length=10)
    next_action_hint: Literal["increase_difficulty", "maintain", "simplify", "follow_up"] = "maintain"


class ReportDayPlanItem(BaseModel):
    day: str
    focus: str
    tasks: List[str]


class AIFinalReportOutput(BaseModel):
    problem_solving_ability_score: int = Field(ge=0, le=100)
    strengths: List[str] = Field(min_length=1)
    weaknesses: List[str] = Field(default_factory=list)
    improvement_plan: List[ReportDayPlanItem] = Field(min_length=3)
    summary_notes: str = Field(min_length=15)


# ---------- Deterministic Rubric Grade Helpers ----------

def compute_resume_grade(score: int) -> str:
    if score >= 90:
        return "Excellent"
    if score >= 80:
        return "Very Good"
    if score >= 70:
        return "Good"
    if score >= 60:
        return "Average"
    return "Needs Improvement"


def compute_interview_grade(score: float) -> str:
    if score >= 90:
        return "EXCELLENT"
    if score >= 80:
        return "VERY GOOD"
    if score >= 70:
        return "GOOD"
    if score >= 50:
        return "AVERAGE"
    return "POOR"


# ---------- Configurable AI Service ----------

class AIService:
    """Configurable AI service supporting Google Gemini (Interactions API) and Groq."""

    def __init__(self) -> None:
        self._gemini_client: genai.Client | None = None
        self._gemini_api_key: str = ""
        self._http_client: httpx.Client | None = None

    def _get_gemini_client(self, api_key: str) -> genai.Client:
        if self._gemini_client is None or self._gemini_api_key != api_key:
            self._gemini_client = genai.Client(api_key=api_key)
            self._gemini_api_key = api_key
        return self._gemini_client

    def _get_http_client(self) -> httpx.Client:
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.Client(timeout=30.0)
        return self._http_client

    def _call_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        schema_model: Type[T],
        thinking_level: str = "low",
        max_output_tokens: int = 1800,
        model_override: str | None = None,
    ) -> T:
        settings = get_settings()
        provider = settings.AI_PROVIDER

        if provider == "gemini":
            if not settings.GEMINI_API_KEY:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="GEMINI_API_KEY is not configured on the backend.",
                )
            try:
                client = self._get_gemini_client(settings.GEMINI_API_KEY)
                interaction = client.interactions.create(
                    model=model_override or settings.GEMINI_MODEL,
                    input=user_prompt,
                    system_instruction=system_instruction,
                    generation_config={
                        "thinking_level": thinking_level,
                        "max_output_tokens": max_output_tokens,
                    },
                    response_format={
                        "type": "text",
                        "mime_type": "application/json",
                        "schema": schema_model.model_json_schema(),
                    },
                    store=False,
                )
                if not interaction.output_text:
                    raise ValueError("Empty response from Gemini Interactions API.")
                return schema_model.model_validate_json(interaction.output_text)
            except HTTPException:
                raise
            except Exception as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Gemini AI request failed: {exc}",
                )

        if provider == "groq":
            if not settings.GROQ_API_KEY:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="GROQ_API_KEY is not configured on the backend.",
                )
            try:
                schema_hint = schema_model.model_json_schema()
                groq_system = (
                    f"{system_instruction}\n\n"
                    f"Return ONLY valid JSON conforming strictly to this JSON Schema:\n{schema_hint}"
                )
                http_client = self._get_http_client()
                resp = http_client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": settings.GROQ_MODEL,
                        "messages": [
                            {"role": "system", "content": groq_system},
                            {"role": "user", "content": user_prompt},
                        ],
                        "response_format": {"type": "json_object"},
                        "temperature": 0.3,
                        "max_tokens": max_output_tokens,
                    },
                )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                return schema_model.model_validate_json(content)
            except HTTPException:
                raise
            except Exception as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Groq AI request failed: {exc}",
                )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unsupported AI_PROVIDER: {provider}",
        )

    def analyze_resume(
        self,
        *,
        resume_text: str,
        target_role: str,
        years_of_experience: float,
    ) -> AIResumeEvaluationOutput:
        system_instruction = (
            "You are a senior technical recruiter. Analyze the candidate's resume objectively and concisely. "
            "Never fabricate absent details. Score the 7 rubric categories strictly within max limits:\n"
            "professional_summary (0-10), technical_skills (0-20), projects (0-20), education (0-10), "
            "experience_internships (0-15), achievements_certifications (0-10), resume_structure_clarity (0-15).\n"
            "Keep every description and bullet crisp (1 short sentence per item; 3-5 items per feedback list; "
            "max 2 highlights per experience). This is an AI resume assessment, not an employer ATS score."
        )
        user_prompt = (
            f"Target Role: {target_role} | Experience: {years_of_experience} yrs\n\n"
            f"Resume:\n\"\"\"\n{resume_text[:8000]}\n\"\"\"\n\n"
            "Extract the 10 resume sections, score all 7 categories based on actual evidence, and return concise "
            "strong points, missing info, weak areas, identified skills/projects, improvement tips, and recommended skills."
        )
        settings = get_settings()
        return self._call_structured(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            schema_model=AIResumeEvaluationOutput,
            thinking_level="low",
            max_output_tokens=4096,
            model_override=settings.GEMINI_FAST_MODEL,
        )

    def generate_interview_question(
        self,
        *,
        target_role: str,
        years_of_experience: float,
        base_difficulty: str,
        question_number: int,
        total_questions: int,
        resume_summary_context: Dict[str, Any],
        history: List[Dict[str, Any]],
    ) -> AIQuestionOutput:
        system_instruction = (
            "You are InterviewGPT, an experienced human technical & HR interviewer conducting a realistic, "
            "personalized mock interview. Never ask generic random textbook trivia when resume context exists. "
            "Follow these rules:\n"
            "1. Ground questions in the candidate's actual projects, skills, experience, target role, and difficulty.\n"
            "2. Include a natural mix across the interview: core role fundamentals, deep dives into specific projects "
            "from the candidate's resume (architecture, tech choices, error handling, challenges, trade-offs), "
            "and occasional behavioral/HR engineering questions.\n"
            "3. Respect the candidate's chosen difficulty level as the baseline and overall preference, while adapting intelligently:\n"
            "   - If the previous evaluation's next_action_hint is 'follow_up' and the last question wasn't already a follow-up, "
            "ask a targeted follow-up digging into the gap or incomplete claim in their previous answer (is_follow_up=true, question_type='follow_up').\n"
            "   - If 'increase_difficulty', step up complexity slightly on the next concept.\n"
            "   - If 'simplify', ask a clearer, foundational question on a related topic.\n"
            "4. Never repeat a question or topic already asked in history."
        )

        history_text = "None yet (this is the opening question)."
        if history:
            lines = []
            for item in history[-6:]:
                lines.append(
                    f"Q{item['question_number']} [{item['question_type']} | {item['difficulty_level']} | topic={item['topic']}]: {item['question_text']}\n"
                    f"Candidate Answer: {item.get('answer_text', '[Not answered]')}\n"
                    f"Score: {item.get('score', 'N/A')}/100 | Hint: {item.get('next_action_hint', 'maintain')}"
                )
            history_text = "\n---\n".join(lines)

        user_prompt = (
            f"Candidate Target Role: {target_role}\n"
            f"Years of Experience: {years_of_experience}\n"
            f"Selected Starting Difficulty Preference: {base_difficulty}\n"
            f"Question Number: {question_number} of {total_questions}\n\n"
            f"Candidate Resume Context (JSON):\n{resume_summary_context}\n\n"
            f"Recent Interview History:\n{history_text}\n\n"
            "Generate the next single interview question now."
        )
        return self._call_structured(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            schema_model=AIQuestionOutput,
        )

    def evaluate_answer(
        self,
        *,
        target_role: str,
        years_of_experience: float,
        difficulty: str,
        question_text: str,
        question_type: str,
        topic: str,
        candidate_answer: str,
        resume_summary_context: Dict[str, Any],
    ) -> AIAnswerEvaluationOutput:
        system_instruction = (
            "You are a strict, fair senior technical interviewer evaluating a candidate's actual answer. "
            "CRITICAL RULE: Never award high scores merely for buzzwords or matching keywords. "
            "Evaluate substance, accuracy, depth, and completeness of the actual submitted answer.\n"
            "If the candidate gives a blank, off-topic, nonsensical, or 'I don't know' answer, score near 0.\n"
            "Score strictly across these 4 criteria (total 100):\n"
            "- technical_accuracy_score: 0 to 40\n"
            "- conceptual_understanding_score: 0 to 25\n"
            "- explanation_clarity_score: 0 to 20\n"
            "- relevance_completeness_score: 0 to 15\n"
            "Set next_action_hint to:\n"
            "- 'follow_up' if the answer is partially right or mentions something vague worth probing\n"
            "- 'increase_difficulty' if score >= 85 and candidate showed mastery\n"
            "- 'simplify' if score < 50\n"
            "- 'maintain' otherwise.\n"
            "Provide concrete, specific feedback: what they answered well, what was missing, any incorrect statements, "
            "a clear correct explanation, actionable improvement tips, and a concise model/better answer example."
        )

        user_prompt = (
            f"Target Role: {target_role} | Experience: {years_of_experience} yrs | Difficulty: {difficulty}\n"
            f"Question Type: {question_type} | Topic: {topic}\n"
            f"Question Asked:\n{question_text}\n\n"
            f"Candidate's Submitted Answer:\n\"\"\"\n{candidate_answer}\n\"\"\"\n\n"
            f"Relevant Resume Context:\n{resume_summary_context}\n\n"
            "Evaluate the candidate's submitted answer honestly and return the structured assessment."
        )
        return self._call_structured(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            schema_model=AIAnswerEvaluationOutput,
        )

    def generate_final_report_insights(
        self,
        *,
        target_role: str,
        years_of_experience: float,
        difficulty: str,
        average_score: float,
        qa_records: List[Dict[str, Any]],
    ) -> AIFinalReportOutput:
        system_instruction = (
            "You are a principal engineering interviewer synthesizing a candidate's completed mock interview performance. "
            "Base strengths, weaknesses, problem-solving score, and the day-by-day preparation roadmap strictly on the "
            "candidate's actual answers and evaluations across the session."
        )
        user_prompt = (
            f"Target Role: {target_role}\n"
            f"Years of Experience: {years_of_experience}\n"
            f"Difficulty: {difficulty}\n"
            f"Calculated Average Interview Score: {average_score:.2f}/100\n\n"
            f"Question & Evaluation Log:\n{qa_records}\n\n"
            "Generate:\n"
            "1. problem_solving_ability_score (0-100) reflecting reasoning and architectural depth shown in the answers.\n"
            "2. strengths: specific observed strengths.\n"
            "3. weaknesses: specific observed gaps.\n"
            "4. improvement_plan: a practical 5-day personalized preparation roadmap (Day 1 through Day 5) targeting weak areas.\n"
            "5. summary_notes: concise executive summary of readiness and next steps."
        )
        return self._call_structured(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            schema_model=AIFinalReportOutput,
        )


ai_service = AIService()
