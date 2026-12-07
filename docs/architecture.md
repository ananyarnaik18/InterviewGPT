# InterviewGPT — System Architecture & Database Design

> **"Your Resume. Your Skills. Your Interview. Powered by AI."**

## 1. High-Level System Architecture

```
+-------------------------------------------------------------------+
|                        CLIENT (React + Vite)                      |
|  - Tailwind CSS Dark SaaS UI   - Recharts Analytics               |
|  - Web Speech API (TTS + STT)  - Axios JWT Interceptor            |
+---------------------------------+---------------------------------+
                                  | HTTPS / JSON + Multipart Upload
                                  v
+-------------------------------------------------------------------+
|                     API GATEWAY (FastAPI Backend)                 |
|  - JWT Auth (PyJWT + Argon2)   - SlowAPI Rate Limiting            |
|  - CORS & Security Middleware  - Strict Ownership Authorization   |
+-------+-------------------------+-------------------------+-------+
        |                         |                         |
        v                         v                         v
+---------------+       +-------------------+      +----------------+
| Document      |       | AI Service Layer  |      | PDF Generator  |
| Extractor     |       | (Gemini / Groq)   |      | (ReportLab)    |
| PyMuPDF,      |       | Structured JSON   |      | Downloadable   |
| python-docx,  |       | Resume/Q&A/Eval   |      | Final Reports  |
| OLE/.doc      |       +---------+---------+      +----------------+
+---------------+                 |
        |                         v
        |               +-------------------+
        |               | External LLM APIs |
        |               | Gemini / Groq     |
        |               +-------------------+
        v
+-------------------------------------------------------------------+
|                   DATA LAYER (MySQL 8.0 + Storage)                |
|  - 9 Relational Tables via SQLAlchemy 2.0 + PyMySQL               |
|  - UUID-named Resume File Storage (backend/uploads/)              |
+-------------------------------------------------------------------+
```

## 2. Core Architectural Principles

1. **Strict Score Separation**: Resume Assessment Score (`resume_analyses.overall_score`) and Interview Performance Score (`interview_reports.interview_score`) are stored, calculated, and displayed independently. Resume scores are explicitly labeled as **AI-generated resume assessments** (not employer ATS scores).
2. **Configurable Backend-Only AI Service**: All LLM requests happen server-side via `AI_PROVIDER` (`gemini` using `google-genai` Interactions API with JSON Schema, or `groq` using OpenAI-compatible JSON mode). API keys never leave the backend.
3. **Real Dynamic Evaluation**: No hardcoded scores or canned questions. Questions adapt to parsed resume projects/skills, target role, experience, difficulty, and prior answer quality. Answers are graded across 4 weighted criteria totaling 100 points.
4. **Tenant Isolation**: Every resource endpoint verifies `resource.user_id == current_user.id`.
5. **Duplicate Submission Protection**: `interview_answers.question_id` enforces a `UNIQUE` constraint at both database and API levels.

## 3. Project Folder Structure

```
AI INTERVIEW COACH/
├── .gitignore
├── README.md
├── docs/
│   └── architecture.md
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── sql/
│   │   └── schema.sql
│   ├── uploads/                    # Local resume upload directory (gitignored)
│   └── app/
│       ├── __init__.py
│       ├── main.py                 # FastAPI app, CORS, rate limiter, routers
│       ├── core/
│       │   ├── config.py           # Pydantic Settings (.env)
│       │   ├── database.py         # SQLAlchemy engine & session dependency
│       │   ├── security.py         # Argon2 hashing, JWT encode/decode
│       │   └── deps.py             # Auth & ownership dependencies
│       ├── models/
│       │   ├── __init__.py
│       │   ├── user.py             # users, candidate_profiles
│       │   ├── resume.py           # uploaded_resumes, resume_analyses
│       │   └── interview.py        # interview_sessions, questions, answers, evaluations, reports
│       ├── schemas/
│       │   ├── auth.py
│       │   ├── resume.py
│       │   ├── interview.py
│       │   └── report.py
│       ├── services/
│       │   ├── document_parser.py  # PDF, DOCX, DOC extraction
│       │   ├── ai_service.py       # Configurable Gemini / Groq structured AI engine
│       │   └── pdf_report.py       # ReportLab PDF generation
│       └── routers/
│           ├── health.py           # GET /health
│           ├── auth.py             # /auth/register, /auth/login, /auth/me, profile
│           ├── resume.py           # /resume/upload, /resume/analyze, /resume/analysis/{id}
│           ├── interview.py        # /interview/start, /{id}, /answer, /next-question, /complete
│           ├── evaluation.py       # /evaluation/{answer_id}
│           ├── reports.py          # /reports/{interview_id}, /reports/{interview_id}/download
│           └── dashboard.py        # /dashboard/stats, /dashboard/history
└── frontend/
    ├── .env.example
    ├── package.json
    ├── index.html
    ├── tailwind.config.js
    ├── postcss.config.js
    ├── vite.config.js
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── index.css
        ├── api/
        │   └── client.js           # Axios instance with JWT auth & error handling
        ├── context/
        │   └── AuthContext.jsx
        ├── hooks/
        │   └── useVoiceInterview.js
        ├── components/
        │   ├── Layout.jsx
        │   ├── Navbar.jsx
        │   ├── ScoreRing.jsx
        │   ├── AIAvatar.jsx
        │   └── ProtectedRoute.jsx
        └── pages/
            ├── LandingPage.jsx
            ├── LoginPage.jsx
            ├── RegisterPage.jsx
            ├── DashboardPage.jsx
            ├── ResumeUploadPage.jsx
            ├── ResumeAnalysisPage.jsx
            ├── InterviewSetupPage.jsx
            ├── InterviewRoomPage.jsx
            ├── FinalReportPage.jsx
            ├── HistoryPage.jsx
            └── ProfileSettingsPage.jsx
```
