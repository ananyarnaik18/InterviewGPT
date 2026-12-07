import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Award,
  BarChart2,
  FileText,
  Loader2,
  PlayCircle,
  Sparkles,
  TrendingUp,
  Trophy,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import api, { getApiErrorMessage } from '../api/client';
import Layout from '../components/Layout';

export default function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const { data } = await api.get('/dashboard/stats');
        if (mounted) setStats(data);
      } catch (err) {
        if (mounted) setError(getApiErrorMessage(err));
      } finally {
        if (mounted) setLoading(false);
      }
    })();
    return () => {
      mounted = false;
    };
  }, []);

  if (loading) {
    return (
      <Layout>
        <div className="flex h-64 items-center justify-center">
          <Loader2 className="h-8 w-8 animate-spin text-indigo-400" />
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      {/* Welcome Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white">
            Welcome back, <span className="gradient-text">{stats?.candidate_name || 'Candidate'}</span>
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Track your interview growth, review AI resume insights, and launch targeted mock sessions.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link to="/resume/upload" className="btn-secondary">
            <FileText className="h-4 w-4 text-indigo-300" />
            Upload & Analyze Resume
          </Link>
          <Link to="/interview/setup" className="btn-primary">
            <PlayCircle className="h-4 w-4" />
            Start New Interview
          </Link>
        </div>
      </div>

      {error && (
        <div className="mb-6 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}

      {/* KPI Cards — Resume Score & Interview Score are kept strictly separate */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 mb-8">
        <div className="glass-panel p-5">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase tracking-wider">Interviews Completed</span>
            <BarChart2 className="h-4 w-4 text-indigo-400" />
          </div>
          <p className="mt-3 text-3xl font-extrabold text-white">
            {stats?.total_interviews_completed ?? 0}
          </p>
          <p className="mt-1 text-xs text-slate-400">Completed mock sessions</p>
        </div>

        <div className="glass-panel p-5">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase tracking-wider">Avg Interview Score</span>
            <TrendingUp className="h-4 w-4 text-sky-400" />
          </div>
          <p className="mt-3 text-3xl font-extrabold text-sky-300">
            {stats?.average_interview_score ?? 0}
            <span className="text-base font-medium text-slate-500"> / 100</span>
          </p>
          <p className="mt-1 text-xs text-slate-400">Across evaluated answers</p>
        </div>

        <div className="glass-panel p-5">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase tracking-wider">Highest Interview Score</span>
            <Trophy className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-3 text-3xl font-extrabold text-emerald-300">
            {stats?.highest_interview_score ?? 0}
            <span className="text-base font-medium text-slate-500"> / 100</span>
          </p>
          <p className="mt-1 text-xs text-slate-400">Personal best performance</p>
        </div>

        <div className="glass-panel p-5">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase tracking-wider">Latest Resume Score</span>
            <Award className="h-4 w-4 text-violet-400" />
          </div>
          <p className="mt-3 text-3xl font-extrabold text-violet-300">
            {stats?.latest_resume_score !== null && stats?.latest_resume_score !== undefined
              ? stats.latest_resume_score
              : '—'}
            {stats?.latest_resume_score !== null && stats?.latest_resume_score !== undefined && (
              <span className="text-base font-medium text-slate-500"> / 100</span>
            )}
          </p>
          <div className="mt-1 flex items-center justify-between text-xs text-slate-400">
            <span>{stats?.latest_resume_grade || 'AI Resume Assessment'}</span>
            {stats?.latest_resume_analysis_id && (
              <Link
                to={`/resume/analysis/${stats.latest_resume_analysis_id}`}
                className="text-indigo-400 hover:text-indigo-300 font-medium"
              >
                View →
              </Link>
            )}
          </div>
        </div>
      </div>

      {/* Chart + Recommended Skills */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3 mb-8">
        <div className="glass-panel p-6 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-lg font-semibold text-white">Interview Score Progression</h2>
              <p className="text-xs text-slate-400">Your interview scores across recent sessions</p>
            </div>
          </div>

          {stats?.score_trend && stats.score_trend.length > 0 ? (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={stats.score_trend}>
                  <defs>
                    <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#6366F1" stopOpacity={0.45} />
                      <stop offset="95%" stopColor="#6366F1" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey="date" stroke="#64748B" fontSize={12} />
                  <YAxis domain={[0, 100]} stroke="#64748B" fontSize={12} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0F172A',
                      borderColor: '#334155',
                      borderRadius: '12px',
                      color: '#F8FAFC',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="interview_score"
                    name="Interview Score"
                    stroke="#818CF8"
                    strokeWidth={2.5}
                    fillOpacity={1}
                    fill="url(#scoreGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-64 flex-col items-center justify-center rounded-xl border border-dashed border-white/10 text-center p-6">
              <Sparkles className="h-8 w-8 text-indigo-400 mb-2" />
              <p className="text-sm font-medium text-slate-300">No completed interviews yet</p>
              <p className="text-xs text-slate-500 mt-1">
                Complete your first mock interview to unlock your performance trend chart.
              </p>
              <Link to="/interview/setup" className="btn-primary mt-4 text-xs px-4 py-2">
                Start First Interview
              </Link>
            </div>
          )}
        </div>

        <div className="glass-panel p-6 flex flex-col justify-between">
          <div>
            <h2 className="text-lg font-semibold text-white">Recommended Skills to Improve</h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Based on your latest resume & target role analysis
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              {stats?.recommended_skills && stats.recommended_skills.length > 0 ? (
                stats.recommended_skills.map((skill) => (
                  <span
                    key={skill}
                    className="rounded-lg border border-indigo-500/30 bg-indigo-500/10 px-3 py-1.5 text-xs font-medium text-indigo-200"
                  >
                    {skill}
                  </span>
                ))
              ) : (
                <p className="text-sm text-slate-400">
                  Upload and analyze your resume to get tailored skill recommendations for your target role.
                </p>
              )}
            </div>
          </div>

          <Link
            to="/resume/upload"
            className="mt-6 flex items-center justify-between rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-xs font-medium text-slate-200 hover:bg-white/10 transition"
          >
            <span>Update or Analyze Resume</span>
            <ArrowRight className="h-4 w-4 text-indigo-400" />
          </Link>
        </div>
      </div>

      {/* Recent Interviews */}
      <div className="glass-panel p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-white">Recent Interview History</h2>
          <Link to="/history" className="text-xs font-semibold text-indigo-400 hover:text-indigo-300">
            View All History →
          </Link>
        </div>

        {stats?.recent_interviews && stats.recent_interviews.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-white/10 text-xs uppercase text-slate-400">
                  <th className="py-3 pr-4">Date</th>
                  <th className="py-3 pr-4">Role</th>
                  <th className="py-3 pr-4">Difficulty</th>
                  <th className="py-3 pr-4">Resume Score</th>
                  <th className="py-3 pr-4">Interview Score</th>
                  <th className="py-3 pr-4">Grade</th>
                  <th className="py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {stats.recent_interviews.map((item) => (
                  <tr key={item.session_id} className="hover:bg-white/[0.02]">
                    <td className="py-3 pr-4 text-slate-400 whitespace-nowrap">
                      {new Date(item.date_time).toLocaleDateString()}
                    </td>
                    <td className="py-3 pr-4 font-medium text-white">{item.target_role}</td>
                    <td className="py-3 pr-4">
                      <span className="rounded-md bg-slate-800 px-2 py-0.5 text-xs text-slate-300">
                        {item.difficulty}
                      </span>
                    </td>
                    <td className="py-3 pr-4 text-slate-300">
                      {item.resume_score !== null && item.resume_score !== undefined
                        ? `${item.resume_score}/100`
                        : '—'}
                    </td>
                    <td className="py-3 pr-4 font-semibold text-indigo-300">
                      {item.interview_score !== null && item.interview_score !== undefined
                        ? `${item.interview_score}/100`
                        : 'In Progress'}
                    </td>
                    <td className="py-3 pr-4 text-xs font-semibold text-emerald-300">
                      {item.overall_grade || '—'}
                    </td>
                    <td className="py-3 text-right">
                      {item.interview_score !== null ? (
                        <Link
                          to={`/reports/${item.session_id}`}
                          className="text-xs font-semibold text-indigo-400 hover:text-indigo-300"
                        >
                          Open Report
                        </Link>
                      ) : (
                        <Link
                          to={`/interview/${item.session_id}`}
                          className="text-xs font-semibold text-amber-400 hover:text-amber-300"
                        >
                          Resume Session
                        </Link>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-slate-400">
            No interview sessions yet. Click &ldquo;Start New Interview&rdquo; to begin!
          </p>
        )}
      </div>
    </Layout>
  );
}
