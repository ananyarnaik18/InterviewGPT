import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  CalendarCheck2,
  CheckCircle2,
  Download,
  Info,
  Loader2,
  PlayCircle,
} from 'lucide-react';
import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';
import api, { getApiErrorMessage } from '../api/client';
import Layout from '../components/Layout';
import ScoreRing from '../components/ScoreRing';
import { saveAndDownloadPdf } from '../utils/mobile';

export default function FinalReportPage() {
  const { id } = useParams();

  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const { data } = await api.get(`/reports/${id}`);
        if (mounted) setReport(data);
      } catch (err) {
        if (mounted) setError(getApiErrorMessage(err, 'Failed to load interview report.'));
      } finally {
        if (mounted) setLoading(false);
      }
    })();
    return () => {
      mounted = false;
    };
  }, [id]);

  const handleDownloadPdf = async () => {
    setDownloading(true);
    try {
      const response = await api.get(`/reports/${id}/download`, {
        responseType: 'blob',
      });
      await saveAndDownloadPdf(response.data, `InterviewGPT_Report_${id}.pdf`);
    } catch (err) {
      setError(getApiErrorMessage(err, 'PDF download failed.'));
    } finally {
      setDownloading(false);
    }
  };

  if (loading) {
    return (
      <Layout>
        <div className="flex h-64 items-center justify-center">
          <Loader2 className="h-8 w-8 animate-spin text-indigo-400" />
        </div>
      </Layout>
    );
  }

  if (error || !report) {
    return (
      <Layout>
        <div className="glass-panel p-8 text-center">
          <p className="text-rose-300">{error || 'Report not found.'}</p>
          <Link to="/dashboard" className="btn-primary mt-4">
            Return to Dashboard
          </Link>
        </div>
      </Layout>
    );
  }

  const radarData = [
    { metric: 'Technical', score: report.breakdown.technical_knowledge },
    { metric: 'Conceptual', score: report.breakdown.conceptual_understanding },
    { metric: 'Clarity', score: report.breakdown.communication_clarity },
    { metric: 'Problem Solving', score: report.breakdown.problem_solving_ability },
    { metric: 'Relevance', score: report.breakdown.answer_relevance },
  ];

  return (
    <Layout>
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
        <div>
          <span className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
            Final Interview Performance Report
          </span>
          <h1 className="text-2xl sm:text-3xl font-bold text-white mt-1">
            {report.target_role} • {report.difficulty}
          </h1>
          <p className="text-sm text-slate-400 mt-0.5">
            {report.candidate_name} ({report.years_of_experience} yrs exp) • Answered{' '}
            {report.questions_answered} of {report.total_questions_planned} questions
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <button onClick={handleDownloadPdf} disabled={downloading} className="btn-secondary">
            {downloading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Download className="h-4 w-4 text-indigo-300" />
            )}
            Download PDF Report
          </button>
          <Link to="/interview/setup" className="btn-primary">
            <PlayCircle className="h-4 w-4" />
            New Interview
          </Link>
        </div>
      </div>

      {/* Separate Score Cards + Radar Chart */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3 mb-8">
        <div className="glass-panel p-6 flex flex-col justify-between">
          <div className="flex flex-col items-center text-center">
            <ScoreRing
              score={report.interview_score}
              label="Overall Interview Score"
              size={154}
              sublabel={`Grade: ${report.overall_grade}`}
            />
            <span className="mt-3 rounded-full bg-indigo-500/15 border border-indigo-500/30 px-4 py-1 text-xs font-bold text-indigo-300">
              {report.overall_grade}
            </span>
          </div>

          <div className="mt-6 rounded-xl border border-white/10 bg-slate-950/60 p-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-400">
                Resume Assessment Score (Separate)
              </span>
              <span className="font-mono text-sm font-bold text-violet-300">
                {report.resume_score_snapshot !== null && report.resume_score_snapshot !== undefined
                  ? `${report.resume_score_snapshot}/100`
                  : 'N/A'}
              </span>
            </div>
            <p className="mt-1.5 flex items-start gap-1.5 text-[11px] text-slate-500">
              <Info className="h-3.5 w-3.5 shrink-0 mt-0.5" />
              Resume assessment is AI-generated (not an employer ATS score) and is never mixed into your interview score.
            </p>
          </div>
        </div>

        <div className="glass-panel p-6 lg:col-span-2">
          <h2 className="text-lg font-semibold text-white mb-2">5-Axis Performance Breakdown</h2>
          <p className="text-xs text-slate-400 mb-4">{report.summary_notes}</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-center">
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart data={radarData}>
                  <PolarGrid stroke="#334155" />
                  <PolarAngleAxis dataKey="metric" stroke="#94A3B8" fontSize={12} />
                  <PolarRadiusAxis angle={30} domain={[0, 100]} stroke="#475569" fontSize={10} />
                  <Radar
                    name="Score"
                    dataKey="score"
                    stroke="#818CF8"
                    fill="#6366F1"
                    fillOpacity={0.35}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0F172A',
                      borderColor: '#334155',
                      borderRadius: '12px',
                    }}
                  />
                </RadarChart>
              </ResponsiveContainer>
            </div>

            <div className="space-y-3">
              {[
                { label: 'Technical Knowledge', val: report.breakdown.technical_knowledge },
                { label: 'Conceptual Understanding', val: report.breakdown.conceptual_understanding },
                { label: 'Communication & Clarity', val: report.breakdown.communication_clarity },
                { label: 'Problem-Solving Ability', val: report.breakdown.problem_solving_ability },
                { label: 'Answer Relevance', val: report.breakdown.answer_relevance },
              ].map((b) => (
                <div key={b.label}>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-slate-300">{b.label}</span>
                    <span className="font-mono font-semibold text-indigo-300">
                      {b.val.toFixed(1)}%
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-sky-400"
                      style={{ width: `${Math.min(100, Math.round(b.val))}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Strengths & Weaknesses */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
        <div className="glass-panel p-6">
          <div className="flex items-center gap-2 text-emerald-400 mb-3">
            <CheckCircle2 className="h-5 w-5" />
            <h2 className="text-lg font-semibold text-white">Key Strengths</h2>
          </div>
          <ul className="space-y-2 text-sm text-slate-300">
            {report.strengths.map((s, i) => (
              <li key={i} className="flex gap-2">
                <span className="text-emerald-400">•</span>
                <span>{s}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="glass-panel p-6">
          <div className="flex items-center gap-2 text-amber-400 mb-3">
            <AlertTriangle className="h-5 w-5" />
            <h2 className="text-lg font-semibold text-white">Areas to Improve</h2>
          </div>
          <ul className="space-y-2 text-sm text-slate-300">
            {report.weaknesses.length > 0 ? (
              report.weaknesses.map((w, i) => (
                <li key={i} className="flex gap-2">
                  <span className="text-amber-400">•</span>
                  <span>{w}</span>
                </li>
              ))
            ) : (
              <li className="text-slate-400">Solid coverage across all topics tested.</li>
            )}
          </ul>
        </div>
      </div>

      {/* Personalized Multi-Day Improvement Plan */}
      <div className="glass-panel p-6 mb-8">
        <div className="flex items-center gap-2 text-indigo-400 mb-4">
          <CalendarCheck2 className="h-5 w-5" />
          <h2 className="text-lg font-semibold text-white">Personalized Preparation Roadmap</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
          {report.improvement_plan.map((item, idx) => (
            <div key={idx} className="rounded-xl border border-white/10 bg-slate-950/60 p-4">
              <span className="font-mono text-xs font-bold text-indigo-400">{item.day}</span>
              <h3 className="mt-1 text-sm font-semibold text-white">{item.focus}</h3>
              <ul className="mt-2 space-y-1.5 text-xs text-slate-400">
                {item.tasks.map((t, j) => (
                  <li key={j}>• {t}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>

      {/* Individual Question Results */}
      <div className="glass-panel p-6">
        <h2 className="text-lg font-semibold text-white mb-4">Question-Wise Evaluation Details</h2>
        <div className="space-y-5">
          {report.questions.map((q) => (
            <div key={q.question_number} className="rounded-2xl border border-white/10 bg-slate-950/60 p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                <span className="font-mono text-xs font-semibold text-indigo-300">
                  QUESTION {q.question_number} • {q.topic} • {q.difficulty_level}
                </span>
                <span className="rounded-full bg-indigo-500/15 border border-indigo-500/30 px-3 py-0.5 text-xs font-bold text-indigo-200">
                  {q.score}/100 ({q.grade})
                </span>
              </div>
              <p className="text-sm sm:text-base font-semibold text-white mb-3">
                {q.question_text}
              </p>
              <div className="rounded-xl bg-slate-900/80 border border-white/5 p-3.5 mb-3">
                <p className="text-[11px] uppercase tracking-wider text-slate-400 mb-1">
                  Your Answer ({q.answer_mode})
                </p>
                <p className="text-sm text-slate-300 whitespace-pre-wrap">{q.answer_text}</p>
              </div>
              <p className="text-sm text-slate-300 mb-2">
                <span className="font-semibold text-white">AI Feedback: </span>
                {q.feedback_summary}
              </p>
              {q.improvement_suggestions?.length > 0 && (
                <p className="text-xs text-amber-200/90">
                  <span className="font-semibold">Tip: </span>
                  {q.improvement_suggestions.join(' • ')}
                </p>
              )}
            </div>
          ))}
        </div>
      </div>
    </Layout>
  );
}
