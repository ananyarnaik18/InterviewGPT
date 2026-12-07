import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Briefcase,
  FileText,
  Gauge,
  Hash,
  Loader2,
  Mic,
  PlayCircle,
  Sparkles,
} from 'lucide-react';
import api, { getApiErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import Layout from '../components/Layout';

const ROLE_PRESETS = [
  'Java Developer',
  'Python Developer',
  'Data Analyst',
  'Web Developer',
  'Software Engineer',
  'Full Stack Developer',
  'Backend Engineer',
  'Frontend Developer',
];

const DIFFICULTIES = ['Easy', 'Medium', 'Difficult'];
const QUESTION_COUNTS = [5, 10, 15, 20];

export default function InterviewSetupPage() {
  const { user } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const initialState = location.state || {};

  const [resumes, setResumes] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState(
    initialState.resume_id ? String(initialState.resume_id) : ''
  );
  const [resumeAnalysisId] = useState(initialState.resume_analysis_id || null);

  const [targetRole, setTargetRole] = useState(
    initialState.target_role || user?.profile?.target_role || 'Software Engineer'
  );
  const [yearsExp, setYearsExp] = useState(
    String(initialState.years_of_experience ?? user?.profile?.years_of_experience ?? 1)
  );
  const [difficulty, setDifficulty] = useState(
    user?.profile?.preferred_difficulty || 'Medium'
  );
  const [totalQuestions, setTotalQuestions] = useState(10);
  const [voiceMode, setVoiceMode] = useState(false);

  const [starting, setStarting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get('/resume/list');
        setResumes(data);
        if (!initialState.resume_id && data.length > 0) {
          setSelectedResumeId(String(data[0].id));
        }
      } catch {
        // Ignore if user has no resumes yet
      }
    })();
  }, [initialState.resume_id]);

  const handleStart = async (e) => {
    e.preventDefault();
    setError('');
    setStarting(true);
    try {
      const { data } = await api.post('/interview/start', {
        resume_id: selectedResumeId ? Number(selectedResumeId) : null,
        resume_analysis_id: resumeAnalysisId,
        target_role: targetRole,
        years_of_experience: Number(yearsExp) || 0,
        difficulty,
        total_questions: totalQuestions,
        voice_mode_enabled: voiceMode,
      });
      navigate(`/interview/${data.id}`);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Could not start interview session.'));
    } finally {
      setStarting(false);
    }
  };

  return (
    <Layout>
      <div className="mx-auto max-w-3xl">
        <div className="mb-8">
          <h1 className="text-2xl sm:text-3xl font-bold text-white">Configure Your Mock Interview</h1>
          <p className="mt-1 text-sm text-slate-400">
            InterviewGPT tailors every question to your resume, selected role, experience level, and preferred difficulty.
          </p>
        </div>

        {error && (
          <div className="mb-6 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-300">
            {error}
          </div>
        )}

        <form onSubmit={handleStart} className="glass-panel p-6 sm:p-8 space-y-6">
          {/* Resume Selection */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
                <FileText className="h-4 w-4 text-indigo-400" />
                Resume Context
              </label>
              <Link to="/resume/upload" className="text-xs font-medium text-indigo-400 hover:text-indigo-300">
                + Upload New Resume
              </Link>
            </div>
            <select
              value={selectedResumeId}
              onChange={(e) => setSelectedResumeId(e.target.value)}
              className="input-field"
            >
              <option value="">No resume (use role & experience only)</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.original_filename} (uploaded {new Date(r.created_at).toLocaleDateString()})
                </option>
              ))}
            </select>
          </div>

          {/* Role & Experience */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                <Briefcase className="h-4 w-4 text-indigo-400" />
                Target Job Role
              </label>
              <input
                list="setup-roles"
                required
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                className="input-field"
                placeholder="Java Developer"
              />
              <datalist id="setup-roles">
                {ROLE_PRESETS.map((r) => (
                  <option key={r} value={r} />
                ))}
              </datalist>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                Years of Experience
              </label>
              <input
                type="number"
                min="0"
                max="50"
                step="0.5"
                required
                value={yearsExp}
                onChange={(e) => setYearsExp(e.target.value)}
                className="input-field"
              />
            </div>
          </div>

          {/* Difficulty */}
          <div>
            <label className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
              <Gauge className="h-4 w-4 text-indigo-400" />
              Question Difficulty
            </label>
            <div className="grid grid-cols-3 gap-3">
              {DIFFICULTIES.map((level) => (
                <button
                  key={level}
                  type="button"
                  onClick={() => setDifficulty(level)}
                  className={`rounded-xl border px-4 py-3 text-sm font-semibold transition ${
                    difficulty === level
                      ? 'border-indigo-500 bg-indigo-500/20 text-white shadow-lg shadow-indigo-500/15'
                      : 'border-white/10 bg-slate-950/60 text-slate-400 hover:border-white/20 hover:text-slate-200'
                  }`}
                >
                  {level}
                </button>
              ))}
            </div>
          </div>

          {/* Number of Questions */}
          <div>
            <label className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
              <Hash className="h-4 w-4 text-indigo-400" />
              Number of Questions
            </label>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {QUESTION_COUNTS.map((count) => (
                <button
                  key={count}
                  type="button"
                  onClick={() => setTotalQuestions(count)}
                  className={`rounded-xl border px-4 py-3 text-sm font-semibold transition ${
                    totalQuestions === count
                      ? 'border-indigo-500 bg-indigo-500/20 text-white shadow-lg shadow-indigo-500/15'
                      : 'border-white/10 bg-slate-950/60 text-slate-400 hover:border-white/20 hover:text-slate-200'
                  }`}
                >
                  {count} Qs
                </button>
              ))}
            </div>
          </div>

          {/* Optional Voice Mode */}
          <div className="flex items-center justify-between rounded-xl border border-white/10 bg-slate-950/60 p-4">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-500/15 text-violet-300">
                <Mic className="h-5 w-5" />
              </div>
              <div>
                <p className="text-sm font-semibold text-white">Enable Voice Interview Mode</p>
                <p className="text-xs text-slate-400">
                  AI reads questions aloud & enables microphone speech-to-text (text input remains available anytime).
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setVoiceMode((v) => !v)}
              className={`relative h-7 w-12 rounded-full transition ${
                voiceMode ? 'bg-indigo-500' : 'bg-slate-700'
              }`}
              aria-label="Toggle Voice Mode"
            >
              <span
                className={`absolute top-1 left-1 h-5 w-5 rounded-full bg-white transition-transform ${
                  voiceMode ? 'translate-x-5' : ''
                }`}
              />
            </button>
          </div>

          <button type="submit" disabled={starting} className="btn-primary w-full py-3.5 text-base">
            {starting ? (
              <>
                <Loader2 className="h-5 w-5 animate-spin" />
                Preparing Your Personalized Questions...
              </>
            ) : (
              <>
                <PlayCircle className="h-5 w-5" />
                Start Personalized Interview
                <Sparkles className="h-4 w-4" />
              </>
            )}
          </button>
        </form>
      </div>
    </Layout>
  );
}
