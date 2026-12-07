import io
from unittest.mock import patch

import pymupdf
from docx import Document

from app.schemas.resume import (
    ExtractedEducation,
    ExtractedExperience,
    ExtractedProject,
    ExtractedResumeData,
    ResumeCategoryScores,
)
from app.services.ai_service import (
    AIAnswerEvaluationOutput,
    AIFinalReportOutput,
    AIQuestionOutput,
    AIResumeEvaluationOutput,
    ReportDayPlanItem,
)


def _make_sample_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        (
            "Ananya Sharma\n"
            "Java Backend Developer | 2 Years Experience\n"
            "Skills: Java, Spring Boot, MySQL, REST APIs, Docker\n"
            "Project: Student Management System built with Java and MySQL.\n"
            "Education: B.Tech in Computer Science, 2023.\n"
        ),
    )
    data = doc.tobytes()
    doc.close()
    return data


def _make_sample_docx_bytes() -> bytes:
    doc = Document()
    doc.add_paragraph("Ananya Sharma - Python Developer")
    doc.add_paragraph("Skills: Python, FastAPI, SQLAlchemy, MySQL, React")
    doc.add_paragraph("Project: AI Interview Platform using FastAPI and Gemini.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _mock_resume_analysis(**kwargs):
    return AIResumeEvaluationOutput(
        extracted_data=ExtractedResumeData(
            professional_summary="Java Backend Developer with 2 years of experience building Spring Boot APIs.",
            technical_skills=["Java", "Spring Boot", "MySQL", "REST APIs", "Docker"],
            programming_languages=["Java", "SQL"],
            frameworks_and_tools=["Spring Boot", "MySQL", "Docker"],
            education=[ExtractedEducation(degree="B.Tech CS", institution="NIT", year="2023")],
            work_experience=[
                ExtractedExperience(
                    role="Backend Developer",
                    organization="Acme Tech",
                    duration="2 years",
                    highlights=["Built REST microservices"],
                )
            ],
            internships=[],
            projects=[
                ExtractedProject(
                    name="Student Management System",
                    description="CRUD & auth backend with Java and MySQL",
                    technologies=["Java", "MySQL"],
                )
            ],
            certifications=["Oracle Java SE Certified"],
            achievements=["Winner of Campus Hackathon"],
        ),
        category_scores=ResumeCategoryScores(
            professional_summary=8,
            technical_skills=17,
            projects=16,
            education=9,
            experience_internships=12,
            achievements_certifications=8,
            resume_structure_clarity=13,
        ),
        strong_points=["Clear Java and MySQL project experience", "Well-structured resume"],
        missing_information=["Quantified latency or throughput metrics"],
        weak_areas=["Limited cloud deployment details"],
        skills_identified=["Java", "Spring Boot", "MySQL", "REST APIs", "Docker"],
        projects_identified=["Student Management System"],
        suggestions=["Add quantified impact metrics to experience bullets."],
        recommended_skills=["Kubernetes", "Redis", "JUnit 5"],
    )


def _mock_question(**kwargs):
    q_num = kwargs.get("question_number", 1)
    if q_num == 1:
        return AIQuestionOutput(
            question_text="In your Student Management System, how did you connect Java with MySQL and prevent SQL injection?",
            question_type="project",
            topic="JDBC & MySQL Security",
            difficulty_level="Medium",
            is_follow_up=False,
            rationale="Grounded in candidate's Student Management System project.",
        )
    return AIQuestionOutput(
        question_text="Can you explain how you handled database connection pooling and transaction rollbacks when an error occurred?",
        question_type="follow_up",
        topic="Transactions & Connection Pooling",
        difficulty_level="Medium",
        is_follow_up=True,
        rationale="Follow-up on database reliability.",
    )


def _mock_answer_eval(**kwargs):
    return AIAnswerEvaluationOutput(
        technical_accuracy_score=34,
        conceptual_understanding_score=22,
        explanation_clarity_score=17,
        relevance_completeness_score=13,
        feedback_summary="Solid explanation of PreparedStatement and JDBC drivers.",
        what_went_well=["Correctly explained parameterized queries", "Identified JDBC connection flow"],
        what_was_missing=["Mentioning HikariCP or connection pooling best practices"],
        incorrect_information=[],
        correct_explanation="Using JDBC with PreparedStatement binds parameters safely and prevents SQL injection.",
        improvement_suggestions=["Include connection pool sizing and try-with-resources cleanup."],
        better_answer_example="I used JDBC with PreparedStatement inside try-with-resources blocks and HikariCP pooling.",
        next_action_hint="follow_up",
    )


def _mock_final_report(**kwargs):
    return AIFinalReportOutput(
        problem_solving_ability_score=84,
        strengths=["Strong Java & SQL security fundamentals", "Clear project walkthrough"],
        weaknesses=["Needs deeper coverage of connection pooling internals"],
        improvement_plan=[
            ReportDayPlanItem(day="Day 1", focus="Java Core", tasks=["Review try-with-resources and exceptions"]),
            ReportDayPlanItem(day="Day 2", focus="JDBC & Pooling", tasks=["Study HikariCP configuration"]),
            ReportDayPlanItem(day="Day 3", focus="Spring Boot", tasks=["Practice @Transactional propagation"]),
        ],
        summary_notes="Strong readiness for mid-level Java Developer interviews.",
    )


def test_health(test_client):
    res = test_client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["app"] == "InterviewGPT API"


def test_full_end_to_end_workflow_and_isolation(test_client):
    # 1. Register Candidate A & Candidate B
    reg_a = test_client.post(
        "/auth/register",
        json={
            "full_name": "Ananya Sharma",
            "email": "ananya@example.com",
            "password": "StrongPassword123!",
            "target_role": "Java Developer",
            "years_of_experience": 2.0,
        },
    )
    assert reg_a.status_code == 201
    token_a = reg_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    reg_b = test_client.post(
        "/auth/register",
        json={
            "full_name": "Other User",
            "email": "other@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert reg_b.status_code == 201
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

    # Duplicate registration rejected
    dup_reg = test_client.post(
        "/auth/register",
        json={
            "full_name": "Ananya Dup",
            "email": "ananya@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert dup_reg.status_code == 409

    # Login & /auth/me & Profile Update
    login_a = test_client.post(
        "/auth/login",
        json={"email": "ananya@example.com", "password": "StrongPassword123!"},
    )
    assert login_a.status_code == 200
    assert test_client.get("/auth/me", headers=headers_a).status_code == 200

    upd = test_client.put(
        "/auth/me",
        headers=headers_a,
        json={"headline": "Java & Spring Engineer", "skills": ["Java", "MySQL"]},
    )
    assert upd.status_code == 200
    assert upd.json()["profile"]["headline"] == "Java & Spring Engineer"

    # 2. Resume Upload (PDF + DOCX + invalid file rejection)
    bad_upload = test_client.post(
        "/resume/upload",
        headers=headers_a,
        files={"file": ("malware.exe", b"MZ12345", "application/octet-stream")},
    )
    assert bad_upload.status_code == 400

    docx_upload = test_client.post(
        "/resume/upload",
        headers=headers_a,
        files={
            "file": (
                "ananya.docx",
                _make_sample_docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert docx_upload.status_code == 201

    pdf_upload = test_client.post(
        "/resume/upload",
        headers=headers_a,
        files={"file": ("ananya_resume.pdf", _make_sample_pdf_bytes(), "application/pdf")},
    )
    assert pdf_upload.status_code == 201
    resume_id = pdf_upload.json()["id"]

    # 3. Resume Analysis
    with patch("app.routers.resume.ai_service.analyze_resume", side_effect=_mock_resume_analysis):
        analysis_res = test_client.post(
            "/resume/analyze",
            headers=headers_a,
            json={"resume_id": resume_id, "target_role": "Java Developer", "years_of_experience": 2.0},
        )
    assert analysis_res.status_code == 201
    analysis_data = analysis_res.json()
    assert analysis_data["overall_score"] == 83
    assert analysis_data["grade"] == "Very Good"
    assert "not an official employer ATS score" in analysis_data["assessment_disclaimer"]
    analysis_id = analysis_data["id"]

    # Tenant isolation on resume analysis
    assert test_client.get(f"/resume/analysis/{analysis_id}", headers=headers_b).status_code == 404

    # 4. Interview Start -> Answer Q1 -> Duplicate Reject -> Next Question -> Answer Q2 -> Complete
    with patch("app.routers.interview.ai_service.generate_interview_question", side_effect=_mock_question):
        start_res = test_client.post(
            "/interview/start",
            headers=headers_a,
            json={
                "resume_id": resume_id,
                "resume_analysis_id": analysis_id,
                "target_role": "Java Developer",
                "years_of_experience": 2.0,
                "difficulty": "Medium",
                "total_questions": 2,
                "voice_mode_enabled": True,
            },
        )
    assert start_res.status_code == 201
    session = start_res.json()
    session_id = session["id"]
    q1_id = session["current_question"]["id"]
    assert session["current_question"]["question_number"] == 1

    with patch("app.routers.interview.ai_service.evaluate_answer", side_effect=_mock_answer_eval):
        ans1_res = test_client.post(
            f"/interview/{session_id}/answer",
            headers=headers_a,
            json={
                "question_id": q1_id,
                "answer_text": "I used JDBC with PreparedStatement to bind parameters safely.",
                "answer_mode": "voice",
            },
        )
    assert ans1_res.status_code == 200
    ans1_data = ans1_res.json()
    assert ans1_data["evaluation"]["total_score"] == 86
    assert ans1_data["evaluation"]["grade"] == "VERY GOOD"
    answer1_id = ans1_data["answer"]["id"]

    # Duplicate submission blocked
    dup_ans = test_client.post(
        f"/interview/{session_id}/answer",
        headers=headers_a,
        json={"question_id": q1_id, "answer_text": "Second try", "answer_mode": "text"},
    )
    assert dup_ans.status_code == 409

    # Evaluation lookup & cross-user block
    assert test_client.get(f"/evaluation/{answer1_id}", headers=headers_a).status_code == 200
    assert test_client.get(f"/evaluation/{answer1_id}", headers=headers_b).status_code == 404

    # Next question (adaptive follow-up)
    with patch("app.routers.interview.ai_service.generate_interview_question", side_effect=_mock_question):
        next_res = test_client.post(f"/interview/{session_id}/next-question", headers=headers_a)
    assert next_res.status_code == 200
    q2_id = next_res.json()["current_question"]["id"]
    assert next_res.json()["current_question"]["question_number"] == 2
    assert next_res.json()["current_question"]["is_follow_up"] is True

    with patch("app.routers.interview.ai_service.evaluate_answer", side_effect=_mock_answer_eval):
        ans2_res = test_client.post(
            f"/interview/{session_id}/answer",
            headers=headers_a,
            json={
                "question_id": q2_id,
                "answer_text": "We disabled auto-commit and rolled back inside catch blocks.",
                "answer_mode": "text",
            },
        )
    assert ans2_res.status_code == 200
    assert ans2_res.json()["is_last_question"] is True

    # Complete interview & generate report
    with patch("app.routers.interview.ai_service.generate_final_report_insights", side_effect=_mock_final_report):
        comp_res = test_client.post(f"/interview/{session_id}/complete", headers=headers_a)
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "completed"

    # 5. Report Retrieval & PDF Download & Isolation
    rep_res = test_client.get(f"/reports/{session_id}", headers=headers_a)
    assert rep_res.status_code == 200
    rep_data = rep_res.json()
    assert rep_data["interview_score"] == 86.0
    assert rep_data["resume_score_snapshot"] == 83
    assert len(rep_data["questions"]) == 2
    assert test_client.get(f"/reports/{session_id}", headers=headers_b).status_code == 404

    pdf_res = test_client.get(f"/reports/{session_id}/download", headers=headers_a)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    # 6. Dashboard Stats & History
    stats_res = test_client.get("/dashboard/stats", headers=headers_a)
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["total_interviews_completed"] == 1
    assert stats["average_interview_score"] == 86.0
    assert stats["latest_resume_score"] == 83

    hist_res = test_client.get("/dashboard/history", headers=headers_a)
    assert hist_res.status_code == 200
    assert len(hist_res.json()) == 1
