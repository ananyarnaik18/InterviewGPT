import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Award,
  BarChart3,
  BrainCircuit,
  CheckCircle2,
  FileSearch,
  Mic,
  ShieldCheck,
  Sparkles,
  Target,
} from 'lucide-react';
import Navbar from '../components/Navbar';

const FEATURES = [
  {
    icon: FileSearch,
    title: 'Deep Resume AI Evaluation',
    desc: 'Extracts 10 structured resume sections from PDF, DOCX, or DOC files and scores 7 core rubric dimensions with actionable fixes.',
  },
  {
    icon: BrainCircuit,
    title: 'Resume-Grounded Questions',
    desc: 'No generic trivia. InterviewGPT probes your actual projects, architecture choices, tech stack, and role-specific fundamentals.',
  },
  {
    icon: Target,
    title: 'Adaptive Follow-Ups',
    desc: 'Incomplete answer? The AI interviewer follows up like a senior engineer. Strong answer? It scales depth appropriately.',
  },
  {
    icon: BarChart3,
    title: '4-Pillar Answer Rubric',
    desc: 'Every answer is scored transparently on Technical Accuracy (40), Conceptual Depth (25), Clarity (20), and Relevance (15).',
  },
  {
    icon: Mic,
    title: 'Optional Voice Mode',
    desc: 'Hear questions spoken aloud, answer via microphone with live speech-to-text, edit transcripts before submitting, or type anytime.',
  },
  {
    icon: Award,
    title: 'PDF Reports & Roadmaps',
    desc: 'Get a comprehensive performance report with strengths, weak spots, a 5-day study plan, and one-click PDF export.',
  },
];

const STEPS = [
  {
    step: '01',
    title: 'Upload & Analyze Resume',
    desc: 'Upload your PDF, DOCX, or DOC resume, set your target role and experience, and get a transparent 100-point AI resume assessment.',
  },
  {
    step: '02',
    title: 'Run Personalized Interview',
    desc: 'Choose difficulty (Easy, Medium, Difficult) and question count (5–20). Answer via text or voice while the AI adapts in real time.',
  },
  {
    step: '03',
    title: 'Review Feedback & Improve',
    desc: 'See instant rubric scores, missing points, and model answers after every question, then download your final PDF roadmap.',
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 overflow-x-hidden">
      <div className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="absolute -top-32 left-1/3 h-[420px] w-[420px] rounded-full bg-indigo-600/15 blur-[140px]" />
        <div className="absolute top-1/2 right-1/4 h-[380px] w-[380px] rounded-full bg-violet-600/10 blur-[140px]" />
      </div>

      <Navbar />

      {/* Hero Section */}
      <section className="relative z-10 mx-auto max-w-7xl px-4 pt-16 pb-12 sm:px-6 lg:px-8 lg:pt-24">
        <div className="mx-auto max-w-3xl text-center">
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-4 py-1.5 text-xs font-medium text-indigo-300">
            <Sparkles className="h-3.5 w-3.5" />
            <span>Your Resume. Your Skills. Your Interview. Powered by AI.</span>
          </div>

          <h1 className="text-4xl font-extrabold tracking-tight text-white sm:text-6xl leading-[1.1]">
            Prepare Smarter. <span className="gradient-text">Interview Better.</span> Get Hired.
          </h1>

          <p className="mt-6 text-base sm:text-lg text-slate-400 leading-relaxed">
            An AI-powered interview platform that analyzes your resume, conducts personalized mock
            interviews, and helps you improve with intelligent feedback.
          </p>

          <div className="mt-9 flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link to="/register" className="btn-primary !px-7 !py-3.5 !text-base w-full sm:w-auto">
              Start Free Interview
              <ArrowRight className="h-4 w-4" />
            </Link>
            <a href="#features" className="btn-secondary !px-7 !py-3.5 !text-base w-full sm:w-auto">
              Explore Features
            </a>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="relative z-10 mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-3xl font-bold text-white">Built Like a Real Technical Panel</h2>
          <p className="mt-3 text-slate-400">
            Every resume evaluation, interview question, and answer grade is generated dynamically from your real profile and responses.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div
              key={title}
              className="glass-panel p-6 transition hover:border-indigo-500/40 hover:bg-slate-900/90"
            >
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-500/15 border border-indigo-500/25 text-indigo-300">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-semibold text-white">{title}</h3>
              <p className="mt-2 text-sm text-slate-400 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section className="relative z-10 mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="glass-panel p-8 sm:p-10">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-10">
            <div>
              <span className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
                Workflow
              </span>
              <h2 className="text-2xl sm:text-3xl font-bold text-white mt-1">
                From Resume Upload to Interview Mastery
              </h2>
            </div>
            <Link to="/register" className="btn-primary">
              Create Free Account
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
            {STEPS.map((item) => (
              <div key={item.step} className="rounded-2xl border border-white/10 bg-slate-950/60 p-6">
                <span className="font-mono text-xs font-bold text-indigo-400">STEP {item.step}</span>
                <h3 className="mt-2 text-lg font-semibold text-white">{item.title}</h3>
                <p className="mt-2 text-sm text-slate-400 leading-relaxed">{item.desc}</p>
              </div>
            ))}
          </div>

          <div className="mt-8 flex flex-wrap items-center gap-6 border-t border-white/10 pt-6 text-xs text-slate-400">
            <span className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              PDF, DOCX, and DOC supported
            </span>
            <span className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-indigo-400" />
              Private candidate data isolation
            </span>
            <span className="flex items-center gap-2">
              <Award className="h-4 w-4 text-sky-400" />
              Downloadable PDF performance report
            </span>
          </div>
        </div>
      </section>

      <footer className="relative z-10 border-t border-white/10 px-4 py-8 pb-[max(2rem,env(safe-area-inset-bottom))] text-center text-xs text-slate-500">
        <p>© {new Date().getFullYear()} InterviewGPT — Your Resume. Your Skills. Your Interview. Powered by AI.</p>
      </footer>
    </div>
  );
}
