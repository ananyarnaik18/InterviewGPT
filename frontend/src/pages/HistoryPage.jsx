import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Loader2, PlayCircle, Search } from 'lucide-react';
import api, { getApiErrorMessage } from '../api/client';
import Layout from '../components/Layout';

export default function HistoryPage() {
  const [items, setItems] = useState([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get('/dashboard/history');
        setItems(data);
      } catch (err) {
        setError(getApiErrorMessage(err));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const filtered = items.filter(
    (item) =>
      item.target_role.toLowerCase().includes(query.toLowerCase()) ||
      item.difficulty.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <Layout>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white">Interview History</h1>
          <p className="mt-1 text-sm text-slate-400">
            Review every past mock interview, resume assessment snapshot, and detailed performance report.
          </p>
        </div>
        <Link to="/interview/setup" className="btn-primary">
          <PlayCircle className="h-4 w-4" />
          New Interview
        </Link>
      </div>

      {error && (
        <div className="mb-6 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}

      <div className="glass-panel p-6">
        <div className="relative max-w-sm mb-5">
          <Search className="absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter by role or difficulty..."
            className="input-field pl-10"
          />
        </div>

        {loading ? (
          <div className="flex h-48 items-center justify-center">
            <Loader2 className="h-7 w-7 animate-spin text-indigo-400" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="py-12 text-center text-slate-400 text-sm">
            No interview sessions match your filter yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-white/10 text-xs uppercase text-slate-400">
                  <th className="py-3 pr-4">Date & Time</th>
                  <th className="py-3 pr-4">Job Role</th>
                  <th className="py-3 pr-4">Exp</th>
                  <th className="py-3 pr-4">Difficulty</th>
                  <th className="py-3 pr-4">Questions</th>
                  <th className="py-3 pr-4">Resume Score</th>
                  <th className="py-3 pr-4">Interview Score</th>
                  <th className="py-3 pr-4">Grade</th>
                  <th className="py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {filtered.map((item) => (
                  <tr key={item.session_id} className="hover:bg-white/[0.02]">
                    <td className="py-3.5 pr-4 text-slate-400 whitespace-nowrap">
                      {new Date(item.date_time).toLocaleString()}
                    </td>
                    <td className="py-3.5 pr-4 font-semibold text-white">{item.target_role}</td>
                    <td className="py-3.5 pr-4 text-slate-300">{item.years_of_experience}y</td>
                    <td className="py-3.5 pr-4">
                      <span className="rounded-md bg-slate-800 px-2 py-0.5 text-xs text-slate-300">
                        {item.difficulty}
                      </span>
                    </td>
                    <td className="py-3.5 pr-4 text-slate-300">
                      {item.questions_answered} / {item.total_questions}
                    </td>
                    <td className="py-3.5 pr-4 text-violet-300">
                      {item.resume_score !== null && item.resume_score !== undefined
                        ? `${item.resume_score}/100`
                        : '—'}
                    </td>
                    <td className="py-3.5 pr-4 font-bold text-indigo-300">
                      {item.interview_score !== null && item.interview_score !== undefined
                        ? `${item.interview_score}/100`
                        : 'Pending'}
                    </td>
                    <td className="py-3.5 pr-4 text-xs font-semibold text-emerald-300">
                      {item.overall_grade || '—'}
                    </td>
                    <td className="py-3.5 text-right whitespace-nowrap">
                      {item.interview_score !== null ? (
                        <Link
                          to={`/reports/${item.session_id}`}
                          className="btn-secondary px-3 py-1.5 text-xs"
                        >
                          View Report
                        </Link>
                      ) : (
                        <Link
                          to={`/interview/${item.session_id}`}
                          className="btn-primary px-3 py-1.5 text-xs"
                        >
                          Continue
                        </Link>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </Layout>
  );
}
