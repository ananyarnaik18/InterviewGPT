import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.report import InterviewReportResponse


def generate_interview_report_pdf(report: InterviewReportResponse) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=f"InterviewGPT Report - {report.target_role}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=colors.HexColor("#1E1B4B"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#312E81"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyText",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=4,
    )
    small_muted = ParagraphStyle(
        "SmallMuted",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#475569"),
        spaceAfter=4,
    )

    story = []

    story.append(Paragraph("InterviewGPT — Final Performance Report", title_style))
    story.append(
        Paragraph(
            "Your Resume. Your Skills. Your Interview. Powered by AI.",
            subtitle_style,
        )
    )

    # Candidate & Separate Scores Summary Table
    resume_score_display = (
        f"{report.resume_score_snapshot}/100 ({report.resume_grade_snapshot or 'AI Assessment'})"
        if report.resume_score_snapshot is not None
        else "Not Attached"
    )

    info_data = [
        ["Candidate", report.candidate_name, "Email", report.candidate_email],
        ["Target Role", report.target_role, "Experience", f"{report.years_of_experience} years"],
        ["Difficulty", report.difficulty, "Questions Answered", f"{report.questions_answered} / {report.total_questions_planned}"],
        [
            "Interview Score",
            f"{report.interview_score:.1f}/100 ({report.overall_grade})",
            "Resume Assessment Score*",
            resume_score_display,
        ],
    ]
    info_table = Table(info_data, colWidths=[1.35 * inch, 2.0 * inch, 1.55 * inch, 2.0 * inch])
    info_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2FF")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#EEF2FF")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(info_table)
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "*Note: Resume Assessment Score is an AI-generated resume evaluation (not an employer ATS score) and is kept strictly separate from the Interview Performance Score.",
            small_muted,
        )
    )

    # Executive Summary
    story.append(Paragraph("Executive Summary", section_style))
    story.append(Paragraph(escape(report.summary_notes), body_style))

    # Performance Breakdown
    story.append(Paragraph("Performance Breakdown", section_style))
    b = report.breakdown
    breakdown_data = [
        ["Dimension", "Score (/100)"],
        ["Technical Knowledge", f"{b.technical_knowledge:.1f}"],
        ["Conceptual Understanding", f"{b.conceptual_understanding:.1f}"],
        ["Communication & Clarity", f"{b.communication_clarity:.1f}"],
        ["Problem-Solving Ability", f"{b.problem_solving_ability:.1f}"],
        ["Answer Relevance", f"{b.answer_relevance:.1f}"],
    ]
    b_table = Table(breakdown_data, colWidths=[4.9 * inch, 2.0 * inch])
    b_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312E81")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(b_table)

    # Strengths & Weaknesses
    story.append(Paragraph("Key Strengths", section_style))
    for item in report.strengths:
        story.append(Paragraph(f"• {escape(item)}", body_style))

    story.append(Paragraph("Areas for Improvement", section_style))
    if report.weaknesses:
        for item in report.weaknesses:
            story.append(Paragraph(f"• {escape(item)}", body_style))
    else:
        story.append(Paragraph("• No major weaknesses flagged in this session.", body_style))

    # Personalized Improvement Plan
    story.append(Paragraph("Personalized Preparation Roadmap", section_style))
    for day_item in report.improvement_plan:
        tasks_str = "; ".join(day_item.tasks)
        story.append(
            Paragraph(
                f"<b>{escape(day_item.day)} — {escape(day_item.focus)}:</b> {escape(tasks_str)}",
                body_style,
            )
        )

    # Question-by-Question Breakdown
    story.append(Paragraph("Question-Wise Evaluation", section_style))
    for q in report.questions:
        story.append(
            Paragraph(
                f"<b>Q{q.question_number} [{escape(q.topic)} | {escape(q.difficulty_level)}]:</b> {escape(q.question_text)}",
                body_style,
            )
        )
        story.append(
            Paragraph(
                f"<b>Score:</b> {q.score}/100 ({escape(q.grade)}) | <b>Mode:</b> {escape(q.answer_mode)}",
                small_muted,
            )
        )
        story.append(Paragraph(f"<b>Your Answer:</b> {escape(q.answer_text)}", body_style))
        story.append(Paragraph(f"<b>AI Feedback:</b> {escape(q.feedback_summary)}", body_style))
        if q.improvement_suggestions:
            tips = "; ".join(q.improvement_suggestions)
            story.append(Paragraph(f"<b>Improvement Suggestions:</b> {escape(tips)}", small_muted))
        story.append(Spacer(1, 6))

    doc.build(story)
    return buffer.getvalue()
