import React, { useState } from 'react';
import { CheckCircle2, Loader2, Save } from 'lucide-react';
import { getApiErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import Layout from '../components/Layout';

export default function ProfileSettingsPage() {
  const { user, updateProfile } = useAuth();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [headline, setHeadline] = useState(user?.profile?.headline || '');
  const [currentRoleTitle, setCurrentRoleTitle] = useState(user?.profile?.current_role_title || '');
  const [targetRole, setTargetRole] = useState(user?.profile?.target_role || '');
  const [yearsExp, setYearsExp] = useState(String(user?.profile?.years_of_experience ?? 0));
  const [preferredDifficulty, setPreferredDifficulty] = useState(
    user?.profile?.preferred_difficulty || 'Medium'
  );
  const [skillsText, setSkillsText] = useState((user?.profile?.skills || []).join(', '));
  const [bio, setBio] = useState(user?.profile?.bio || '');

  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    setError('');
    try {
      await updateProfile({
        full_name: fullName,
        headline,
        current_role_title: currentRoleTitle,
        target_role: targetRole,
        years_of_experience: Number(yearsExp) || 0,
        preferred_difficulty: preferredDifficulty,
        skills: skillsText
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        bio,
      });
      setSaved(true);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to save profile settings.'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Layout>
      <div className="mx-auto max-w-3xl">
        <div className="mb-8">
          <h1 className="text-2xl sm:text-3xl font-bold text-white">Profile & Interview Preferences</h1>
          <p className="mt-1 text-sm text-slate-400">
            Manage your candidate profile, target role defaults, and skills.
          </p>
        </div>

        {error && (
          <div className="mb-6 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-300">
            {error}
          </div>
        )}

        {saved && (
          <div className="mb-6 flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm text-emerald-300">
            <CheckCircle2 className="h-4 w-4" />
            Profile settings updated successfully.
          </div>
        )}

        <form onSubmit={handleSave} className="glass-panel p-6 sm:p-8 space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Full Name</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="input-field"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Email Address</label>
              <input type="email" disabled value={user?.email || ''} className="input-field opacity-60" />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Professional Headline</label>
            <input
              type="text"
              value={headline}
              onChange={(e) => setHeadline(e.target.value)}
              placeholder="e.g. Backend Engineer specializing in Java, Spring Boot & MySQL"
              className="input-field"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Current Role</label>
              <input
                type="text"
                value={currentRoleTitle}
                onChange={(e) => setCurrentRoleTitle(e.target.value)}
                placeholder="e.g. Software Intern / CS Grad"
                className="input-field"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Target Job Role</label>
              <input
                type="text"
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                placeholder="e.g. Java Developer"
                className="input-field"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Years of Experience
              </label>
              <input
                type="number"
                min="0"
                max="50"
                step="0.5"
                value={yearsExp}
                onChange={(e) => setYearsExp(e.target.value)}
                className="input-field"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Preferred Interview Difficulty
              </label>
              <select
                value={preferredDifficulty}
                onChange={(e) => setPreferredDifficulty(e.target.value)}
                className="input-field"
              >
                <option value="Easy">Easy</option>
                <option value="Medium">Medium</option>
                <option value="Difficult">Difficult</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Core Skills (comma-separated)
            </label>
            <input
              type="text"
              value={skillsText}
              onChange={(e) => setSkillsText(e.target.value)}
              placeholder="Java, Spring Boot, MySQL, REST APIs, React"
              className="input-field"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Short Bio</label>
            <textarea
              rows={3}
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              placeholder="Tell us about your career goals..."
              className="input-field"
            />
          </div>

          <button type="submit" disabled={saving} className="btn-primary px-6 py-3">
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save Profile Settings
          </button>
        </form>
      </div>
    </Layout>
  );
}
