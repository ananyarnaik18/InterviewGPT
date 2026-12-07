import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FolderGit2,
  Info,
  Lightbulb,
  Loader2,
  PlayCircle,
  Sparkles,
  Wrench,
} from 'lucide-react';
import api, { getApiErrorMessage } from '../api/client';
import Layout from '../components/Layout';
import ScoreRing from '../components/ScoreRing';

const CATEGORY_META = [
  { key: 'professional_summary', label: 'Professional Summary', max: 10 },
  { key: 'technical_skills', label: 'Technical Skills', max: 20 },
  { key: 'projects', label: 'Projects', max: 20 },
  { key: 'education', label: 'Education', max: 10 },
  { key: 'experience_internships', label: 'Experience / Internships', max: 15 },
  { key: 'achievements_certifications', label: 'Achievements / Certifications', max: 10 },
  { key: 'resume_structure_clarity', label: 'Resume Structure & Clarity', max: 15 },
];

export default function ResumeAnalysisPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const { data } = await api.get(`/resume/analysis/${id}`);
        if (mounted) setAnalysis(data);
      } catch (err) {
        if (mounted) setError(getApiErrorMessage(err));
      } finally {
        if (mounted) setLoading(false);
      }
    })();
    return () => {
      mounted = false;
    };
  }, [id]);

  if (loading) {
    return (
      <Layout>
        <div className="flex h-64 items-center justify-center">
          <Loader2 className="h-8 w-8 animate-spin text-indigo-400" />
        </div>
      </Layout>
    );
  }

  if (error || !analysis) {
    return (
      <Layout>
        <div className="glass-panel p-8 text-center">
          <p className="text-rose-300">{error || 'Resume analysis not found.'}</p>
          <Link to="/resume/upload" className="btn-primary mt-4">
            Upload Another Resume
          </Link>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
        <div>
          <span className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
            AI Resume Evaluation Report
          </span>
          <h1 className="text-2xl sm:text-3xl font-bold text-white mt-1">
            {analysis.original_filename || 'Uploaded Resume'}
          </h1>
          <p className="text-sm text-slate-400 mt-0.5">
            Target Role: <span className="text-slate-200 font-medium">{analysis.target_role}</span> •
            Experience: <span className="text-slate-200 font-medium">{analysis.years_of_experience} yrs</span>
          </p>
        </div>

        <button
          onClick={() =>
            navigate('/interview/setup', {
              state: {
                resume_id: analysis.resume_id,
                resume_analysis_id: analysis.id,
                target_role: analysis.target_role,
                years_of_experience: analysis.years_of_experience,
              },
            })
          }
          className="btn-primary px-6 py-3 text-base"
        >
          <PlayCircle className="h-5 w-5" />
          Start Interview
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>

      {/* Explicit Assessment Disclaimer */}
      <div className="mb-6 flex items-start gap-3 rounded-xl border border-indigo-500/30 bg-indigo-500/10 p-4 text-xs sm:text-sm text-indigo-200">
        <Info className="h-5 w-5 shrink-0 text-indigo-400 mt-0.5" />
        <p>{analysis.assessment_disclaimer}</p>
      </div>

      {/* Top Score + 7 Rubric Categories */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3 mb-8">
        <div className="glass-panel p-6 flex flex-col items-center justify-center text-center">
          <ScoreRing
            score={analysis.overall_score}
            label="AI Resume Score"
            size={156}
            sublabel={`Grade: ${analysis.grade}`}
          />
          <span className="mt-4 rounded-full bg-indigo-500/15 border border-indigo-500/30 px-4 py-1 text-xs font-semibold text-indigo-300">
            {analysis.grade}
          </span>
          <p className="mt-3 text-xs text-slate-400">
            Separate from your Interview Performance Score
          </p>
        </div>

        <div className="glass-panel p-6 lg:col-span-2">
          <h2 className="text-lg font-semibold text-white mb-4">Category Score Breakdown (100 Points)</h2>
          <div className="space-y-3.5">
            {CATEGORY_META.map(({ key, label, max }) => {
              const val = analysis.category_scores?.[key] ?? 0;
              const pct = Math.round((val / max) * 100);
              return (
                <div key={key}>
                  <div className="flex items-center justify-between text-xs sm:text-sm mb-1">
                    <span className="text-slate-300 font-medium">{label}</span>
                    <span className="font-mono font-semibold text-indigo-300">
                      {val} / {max}
                    </span>
                  </div>
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-violet-500 to-sky-400"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Strong Points / Weak Areas / Missing Info */}
      <div className="grid grid-cols-1 gap-6 md:grid-cols-3 mb-8">
        <div className="glass-panel p-6">
          <div className="flex items-center gap-2 text-emerald-400 mb-3">
            <CheckCircle2 className="h-5 w-5" />
            <h3 className="font-semibold text-white">Strong Points</h3>
          </div>
          <ul className="space-y-2 text-sm text-slate-300">
            {analysis.strong_points.map((item, i) => (
              <li key={i} className="flex gap-2">
                <span className="text-emerald-400">•</span>
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="glass-panel p-6">
          <div className="flex items-center gap-2 text-amber-400 mb-3">
            <AlertTriangle className="h-5 w-5" />
            <h3 className="font-semibold text-white">Weak Areas</h3>
          </div>
          <ul className="space-y-2 text-sm text-slate-300">
            {analysis.weak_areas.length > 0 ? (
              analysis.weak_areas.map((item, i) => (
                <li key={i} className="flex gap-2">
                  <span className="text-amber-400">•</span>
                  <span>{item}</span>
                </li>
              ))
            ) : (
              <li className="text-slate-400">No major weak areas detected.</li>
            )}
          </ul>
        </div>

        <div className="glass-panel p-6">
          <div className="flex items-center gap-2 text-rose-400 mb-3">
            <Info className="h-5 w-5" />
            <h3 className="font-semibold text-white">Missing Information</h3>
          </div>
          <ul className="space-y-2 text-sm text-slate-300">
            {analysis.missing_information.length > 0 ? (
              analysis.missing_information.map((item, i) => (
                <li key={i} className="flex gap-2">
                  <span className="text-rose-400">•</span>
                  <span>{item}</span>
                </li>
              ))
            ) : (
              <li className="text-slate-400">All expected core sections are present.</li>
            )}
          </ul>
        </div>
      </div>

      {/* Skills & Projects Identified */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2 mb-8">
        <div className="glass-panel p-6">
          <div className="flex items-center gap-2 text-sky-400 mb-3">
            <Wrench className="h-5 w-5" />
            <h3 className="font-semibold text-white">Skills Identified</h3>
          </div>
          <div className="flex flex-wrap gap-2">
            {analysis.skills_identified.map((skill) => (
              <span
                key={skill}
                className="rounded-lg border border-sky-500/25 bg-sky-500/10 px-3 py-1 text-xs font-medium text-sky-200"
              >
                {skill}
              </span>
            ))}
          </div>

          <div className="mt-6 pt-5 border-t border-white/10">
            <div className="flex items-center gap-2 text-violet-400 mb-3">
              <Sparkles className="h-4 w-4" />
              <h4 className="text-sm font-semibold text-white">
                Recommended Skills for {analysis.target_role}
              </h4>
            </div>
            <div className="flex flex-wrap gap-2">
              {analysis.recommended_skills.map((skill) => (
                <span
                  key={skill}
                  className="rounded-lg border border-violet-500/25 bg-violet-500/10 px-3 py-1 text-xs font-medium text-violet-200"
                >
                  + {skill}
                </span>
              ))}
            </div>
          </div>
        </div>

        <div className="glass-panel p-6">
          <div className="flex items-center gap-2 text-indigo-400 mb-3">
            <FolderGit2 className="h-5 w-5" />
            <h3 className="font-semibold text-white">Projects Identified</h3>
          </div>
          <div className="space-y-3">
            {analysis.extracted_data?.projects?.length > 0 ? (
              analysis.extracted_data.projects.map((proj, idx) => (
                <div key={idx} className="rounded-xl border border-white/10 bg-slate-950/60 p-3.5">
                  <p className="text-sm font-semibold text-white">{proj.name}</p>
                  {proj.description && (
                    <p className="mt-1 text-xs text-slate-400">{proj.description}</p>
                  )}
                  {proj.technologies?.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {proj.technologies.map((tech) => (
                        <span
                          key={tech}
                          className="rounded bg-white/5 px-2 py-0.5 text-[11px] text-slate-300"
                        >
                          {tech}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))
            ) : (
              <ul className="space-y-2 text-sm text-slate-300">
                {analysis.projects_identified.map((p, i) => (
                  <li key={i}>• {p}</li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>

      {/* Suggestions */}
      <div className="glass-panel p-6 mb-8">
        <div className="flex items-center gap-2 text-amber-300 mb-3">
          <Lightbulb className="h-5 w-5" />
          <h3 className="font-semibold text-white">Actionable Suggestions to Improve Your Resume</h3>
        </div>
        <ul className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm text-slate-300">
          {analysis.suggestions.map((tip, i) => (
            <li key={i} className="rounded-xl border border-white/10 bg-slate-950/60 p-3.5">
              {tip}
            </li>
          ))}
        </ul>
      </div>
    </Layout>
  );
}
