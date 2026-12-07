import React, { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  CheckCircle2,
  FileText,
  Loader2,
  RefreshCw,
  Sparkles,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import api, { getApiErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import Layout from '../components/Layout';

const ROLES = [
  'Java Developer',
  'Python Developer',
  'Data Analyst',
  'Web Developer',
  'Software Engineer',
  'Full Stack Developer',
  'Backend Engineer',
  'Frontend Developer',
];

function formatBytes(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function ResumeUploadPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const fileInputRef = useRef(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [uploadedResume, setUploadedResume] = useState(null);

  const [targetRole, setTargetRole] = useState(user?.profile?.target_role || 'Software Engineer');
  const [yearsExp, setYearsExp] = useState(String(user?.profile?.years_of_experience ?? 1));
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');

  const handleFileUpload = async (file) => {
    if (!file) return;
    setError('');
    setSelectedFile(file);
    setUploadProgress(0);
    setUploading(true);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const { data } = await api.post('/resume/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (evt) => {
          if (evt.total) {
            setUploadProgress(Math.round((evt.loaded * 100) / evt.total));
          }
        },
      });
      setUploadProgress(100);
      setUploadedResume(data);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to upload resume.'));
      setSelectedFile(null);
      setUploadedResume(null);
    } finally {
      setUploading(false);
    }
  };

  const handleRemove = async () => {
    setError('');
    if (uploadedResume?.id) {
      try {
        await api.delete(`/resume/${uploadedResume.id}`);
      } catch {
        // Ignore deletion errors cleanly in UI state
      }
    }
    setSelectedFile(null);
    setUploadedResume(null);
    setUploadProgress(0);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!uploadedResume) return;
    setError('');
    setAnalyzing(true);
    try {
      const { data } = await api.post('/resume/analyze', {
        resume_id: uploadedResume.id,
        target_role: targetRole,
        years_of_experience: Number(yearsExp) || 0,
      });
      navigate(`/resume/analysis/${data.id}`);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Resume analysis failed.'));
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <Layout>
      <div className="mx-auto max-w-3xl">
        <div className="mb-8">
          <h1 className="text-2xl sm:text-3xl font-bold text-white">Upload & Analyze Your Resume</h1>
          <p className="mt-1 text-sm text-slate-400">
            Upload your PDF, DOCX, or DOC resume. Our AI extracts your skills and projects to score your resume and tailor your interview.
          </p>
        </div>

        {error && (
          <div className="mb-6 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-300">
            {error}
          </div>
        )}

        <div className="glass-panel p-6 sm:p-8 space-y-6">
          {/* Dropzone */}
          <div
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              const dropped = e.dataTransfer.files?.[0];
              if (dropped) handleFileUpload(dropped);
            }}
            onClick={() => !uploading && fileInputRef.current?.click()}
            className="cursor-pointer rounded-2xl border-2 border-dashed border-indigo-500/30 bg-slate-950/60 p-8 text-center transition hover:border-indigo-400/60 hover:bg-slate-950/90"
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.doc,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              className="hidden"
              onChange={(e) => handleFileUpload(e.target.files?.[0])}
            />
            <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-500/15 text-indigo-300">
              <UploadCloud className="h-7 w-7" />
            </div>
            <p className="text-base font-semibold text-white">
              Drag & drop your resume here, or click to browse
            </p>
            <p className="mt-1 text-xs text-slate-400">
              Supported formats: PDF, DOCX, DOC • Maximum size: 5 MB
            </p>
          </div>

          {/* Upload Progress & File Card */}
          {(uploading || uploadedResume || selectedFile) && (
            <div className="rounded-xl border border-white/10 bg-slate-950/70 p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-500/15 text-indigo-300">
                    <FileText className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-white">
                      {uploadedResume?.original_filename || selectedFile?.name}
                    </p>
                    <p className="text-xs text-slate-400">
                      {formatBytes(uploadedResume?.file_size_bytes || selectedFile?.size)}
                      {uploadedResume && ' • Text extracted cleanly'}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={uploading || analyzing}
                    className="btn-secondary px-3 py-1.5 text-xs"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    Replace
                  </button>
                  <button
                    type="button"
                    onClick={handleRemove}
                    disabled={uploading || analyzing}
                    className="inline-flex items-center gap-1 rounded-xl border border-rose-500/30 bg-rose-500/10 px-3 py-1.5 text-xs font-semibold text-rose-300 hover:bg-rose-500/20"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Remove
                  </button>
                </div>
              </div>

              <div className="mt-3">
                <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
                  <span>{uploading ? 'Uploading & extracting text...' : 'Upload Complete'}</span>
                  <span className="flex items-center gap-1 text-emerald-400">
                    {uploadedResume && <CheckCircle2 className="h-3.5 w-3.5" />}
                    {uploadProgress}%
                  </span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-emerald-400 transition-all duration-300"
                    style={{ width: `${uploadProgress}%` }}
                  />
                </div>
              </div>
            </div>
          )}

          {/* Role & Experience Form */}
          <form onSubmit={handleAnalyze} className="space-y-4 border-t border-white/10 pt-6">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Target Job Role
                </label>
                <input
                  list="role-suggestions"
                  required
                  value={targetRole}
                  onChange={(e) => setTargetRole(e.target.value)}
                  placeholder="e.g. Java Developer"
                  className="input-field"
                />
                <datalist id="role-suggestions">
                  {ROLES.map((r) => (
                    <option key={r} value={r} />
                  ))}
                </datalist>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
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

            <button
              type="submit"
              disabled={!uploadedResume || analyzing || uploading}
              className="btn-primary w-full py-3.5 text-base"
            >
              {analyzing ? (
                <>
                  <Loader2 className="h-5 w-5 animate-spin" />
                  AI is Analyzing Your Resume...
                </>
              ) : (
                <>
                  <Sparkles className="h-5 w-5" />
                  Analyze My Resume
                </>
              )}
            </button>
          </form>
        </div>
      </div>
    </Layout>
  );
}
