import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  Flag,
  Lightbulb,
  Loader2,
  Mic,
  MicOff,
  Send,
  Sparkles,
  Volume2,
  VolumeX,
  XCircle,
} from 'lucide-react';
import api, { getApiErrorMessage } from '../api/client';
import AIAvatar from '../components/AIAvatar';
import ScoreRing from '../components/ScoreRing';
import { useVoiceInterview } from '../hooks/useVoiceInterview';

function gradeBadgeClass(grade) {
  switch (grade) {
    case 'EXCELLENT':
      return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';
    case 'VERY GOOD':
      return 'bg-sky-500/15 text-sky-300 border-sky-500/30';
    case 'GOOD':
      return 'bg-indigo-500/15 text-indigo-300 border-indigo-500/30';
    case 'AVERAGE':
      return 'bg-amber-500/15 text-amber-300 border-amber-500/30';
    default:
      return 'bg-rose-500/15 text-rose-300 border-rose-500/30';
  }
}

export default function InterviewRoomPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [answerText, setAnswerText] = useState('');
  const [usedVoiceForAnswer, setUsedVoiceForAnswer] = useState(false);
  const [autoSpeak, setAutoSpeak] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [loadingNext, setLoadingNext] = useState(false);
  const [completing, setCompleting] = useState(false);
  const [error, setError] = useState('');

  const appendVoiceTranscript = useCallback((chunk) => {
    setUsedVoiceForAnswer(true);
    setAnswerText((prev) => (prev ? `${prev.trim()} ${chunk}` : chunk));
  }, []);

  const {
    speechSynthesisSupported,
    speechRecognitionSupported,
    isSpeaking,
    isListening,
    interimTranscript,
    voiceError,
    speakText,
    stopSpeaking,
    startListening,
    stopListening,
  } = useVoiceInterview({ onTranscriptAppend: appendVoiceTranscript });

  const loadSession = useCallback(async () => {
    try {
      const { data } = await api.get(`/interview/${id}`);
      setSession(data);
      setAutoSpeak(Boolean(data.voice_mode_enabled));
      if (data.status !== 'in_progress') {
        navigate(`/reports/${data.id}`, { replace: true });
      }
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to load interview session.'));
    } finally {
      setLoading(false);
    }
  }, [id, navigate]);

  useEffect(() => {
    loadSession();
  }, [loadSession]);

  const currentQuestion = session?.current_question;
  const evaluation = currentQuestion?.answer?.evaluation || null;

  useEffect(() => {
    if (autoSpeak && currentQuestion && !currentQuestion.answer && speechSynthesisSupported) {
      speakText(currentQuestion.question_text);
    }
    return () => {
      stopSpeaking();
    };
  }, [autoSpeak, currentQuestion?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleSubmitAnswer = async (e) => {
    e.preventDefault();
    if (!currentQuestion || currentQuestion.answer || submitting) return;
    if (!answerText.trim()) {
      setError('Please enter or speak your answer before submitting.');
      return;
    }

    stopListening();
    stopSpeaking();
    setError('');
    setSubmitting(true);

    try {
      const { data } = await api.post(`/interview/${session.id}/answer`, {
        question_id: currentQuestion.id,
        answer_text: answerText.trim(),
        answer_mode: usedVoiceForAnswer ? 'voice' : 'text',
      });

      // Merge answer & evaluation cleanly into local session state
      setSession((prev) => ({
        ...prev,
        questions: prev.questions.map((q) =>
          q.id === data.question_id ? { ...q, answer: data.answer } : q
        ),
        current_question:
          prev.current_question?.id === data.question_id
            ? { ...prev.current_question, answer: data.answer }
            : prev.current_question,
      }));
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to evaluate your answer.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleNextQuestion = async () => {
    if (loadingNext) return;
    stopSpeaking();
    setError('');
    setLoadingNext(true);
    try {
      const { data } = await api.post(`/interview/${session.id}/next-question`);
      setSession(data);
      setAnswerText('');
      setUsedVoiceForAnswer(false);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Could not generate next question.'));
    } finally {
      setLoadingNext(false);
    }
  };

  const handleCompleteInterview = async () => {
    if (completing) return;
    stopSpeaking();
    stopListening();
    setError('');
    setCompleting(true);
    try {
      await api.post(`/interview/${session.id}/complete`);
      navigate(`/reports/${session.id}`);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Could not finalize interview report.'));
      setCompleting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#070B14] flex items-center justify-center">
        <Loader2 className="h-9 w-9 animate-spin text-indigo-400" />
      </div>
    );
  }

  if (!session || !currentQuestion) {
    return (
      <div className="min-h-screen bg-[#070B14] flex flex-col items-center justify-center p-6 text-center">
        <p className="text-rose-300 mb-4">{error || 'Interview session unavailable.'}</p>
        <Link to="/dashboard" className="btn-primary">
          Back to Dashboard
        </Link>
      </div>
    );
  }

  const progressPct = Math.round(
    (session.current_question_number / session.total_questions) * 100
  );
  const isLastQuestion = session.current_question_number >= session.total_questions;
  const hasAnyAnswered = session.questions.some((q) => Boolean(q.answer));

  const avatarState =
    submitting || loadingNext || completing
      ? 'thinking'
      : isSpeaking
      ? 'speaking'
      : isListening
      ? 'listening'
      : 'idle';

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 flex flex-col overflow-x-hidden">
      {/* Distraction-Free Top Header */}
      <header className="sticky top-0 z-30 border-b border-white/10 bg-[#0B1120]/90 backdrop-blur-xl px-4 py-3 sm:py-3.5 sm:px-8 safe-top">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 sm:gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600">
              <BrainCircuit className="h-5 w-5 text-white" />
            </div>
            <div>
              <p className="text-sm font-bold text-white">
                Interview<span className="gradient-text">GPT</span> Room
              </p>
              <div className="flex items-center gap-2 text-xs text-slate-400">
                <span>{session.target_role}</span>
                <span>•</span>
                <span className="text-indigo-300 font-medium">{session.difficulty}</span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 sm:gap-4 w-full sm:w-auto justify-between sm:justify-end">
            <div className="text-left sm:text-right">
              <p className="font-mono text-xs font-bold tracking-wider text-indigo-300">
                QUESTION {session.current_question_number} OF {session.total_questions}
              </p>
              <div className="mt-1 h-1.5 w-28 sm:w-36 overflow-hidden rounded-full bg-slate-800">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-sky-400 transition-all duration-500"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>

            <button
              type="button"
              onClick={handleCompleteInterview}
              disabled={!hasAnyAnswered || completing}
              title={
                hasAnyAnswered
                  ? 'End interview early and generate report'
                  : 'Answer at least one question before ending'
              }
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-3.5 py-2 text-xs font-semibold text-rose-300 hover:bg-rose-500/20 disabled:opacity-40 touch-manipulation"
            >
              <Flag className="h-3.5 w-3.5" />
              {completing ? 'Finalizing...' : 'End Interview'}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl flex-1 px-4 pt-6 pb-[max(2rem,env(safe-area-inset-bottom))] sm:py-8 sm:px-8 space-y-6">
        {error && (
          <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-300">
            {error}
          </div>
        )}

        {/* AI Interviewer & Question Display Card */}
        <div className="glass-panel p-6 sm:p-8 shadow-glow">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 pb-5 mb-5">
            <AIAvatar state={avatarState} role={session.target_role} />

            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-lg border border-white/10 bg-white/5 px-2.5 py-1 text-xs font-medium text-slate-300">
                {currentQuestion.topic}
              </span>
              <span className="rounded-lg border border-indigo-500/30 bg-indigo-500/15 px-2.5 py-1 text-xs font-semibold text-indigo-300 uppercase">
                {currentQuestion.question_type.replace('_', ' ')}
              </span>
              {currentQuestion.is_follow_up && (
                <span className="rounded-lg border border-amber-500/30 bg-amber-500/15 px-2.5 py-1 text-xs font-semibold text-amber-300">
                  Adaptive Follow-Up
                </span>
              )}

              {speechSynthesisSupported && (
                <button
                  type="button"
                  onClick={() =>
                    isSpeaking ? stopSpeaking() : speakText(currentQuestion.question_text)
                  }
                  className="btn-secondary px-3 py-1.5 text-xs"
                >
                  {isSpeaking ? (
                    <>
                      <VolumeX className="h-3.5 w-3.5 text-rose-300" />
                      Stop Audio
                    </>
                  ) : (
                    <>
                      <Volume2 className="h-3.5 w-3.5 text-indigo-300" />
                      Read Aloud
                    </>
                  )}
                </button>
              )}
            </div>
          </div>

          <h2 className="text-lg sm:text-xl font-semibold text-white leading-relaxed">
            {currentQuestion.question_text}
          </h2>
        </div>

        {/* Answer Input Section (hidden/locked once evaluated) */}
        {!evaluation ? (
          <form onSubmit={handleSubmitAnswer} className="glass-panel p-6 sm:p-8 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-sm font-semibold text-white">Your Answer</h3>
                <p className="text-xs text-slate-400">
                  Speak with your microphone or type directly. You can edit voice transcripts before submitting.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {speechSynthesisSupported && (
                  <button
                    type="button"
                    onClick={() => setAutoSpeak((v) => !v)}
                    className={`min-h-[44px] rounded-xl border px-3 py-1.5 text-xs font-medium transition touch-manipulation ${
                      autoSpeak
                        ? 'border-indigo-500/40 bg-indigo-500/15 text-indigo-300'
                        : 'border-white/10 bg-white/5 text-slate-400'
                    }`}
                  >
                    Auto-Read: {autoSpeak ? 'ON' : 'OFF'}
                  </button>
                )}

                <button
                  type="button"
                  onClick={isListening ? stopListening : startListening}
                  disabled={!speechRecognitionSupported || submitting}
                  className={`inline-flex min-h-[44px] items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition touch-manipulation ${
                    isListening
                      ? 'bg-rose-500/20 border border-rose-500/40 text-rose-200 animate-pulse'
                      : 'bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 hover:bg-emerald-500/25 disabled:opacity-40'
                  }`}
                >
                  {isListening ? (
                    <>
                      <MicOff className="h-4 w-4" />
                      Stop Mic
                    </>
                  ) : (
                    <>
                      <Mic className="h-4 w-4" />
                      Voice Answer
                    </>
                  )}
                </button>
              </div>
            </div>

            {voiceError && (
              <p className="text-xs text-amber-300 bg-amber-500/10 border border-amber-500/25 rounded-lg px-3 py-2">
                {voiceError}
              </p>
            )}

            {isListening && (
              <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-200">
                <span className="font-semibold">Listening...</span>{' '}
                {interimTranscript ? (
                  <span className="italic text-emerald-100">{interimTranscript}</span>
                ) : (
                  'Speak clearly into your microphone.'
                )}
              </div>
            )}

            <textarea
              rows={7}
              value={answerText}
              onChange={(e) => setAnswerText(e.target.value)}
              disabled={submitting}
              placeholder="Explain your reasoning clearly with concrete examples, trade-offs, and technical details..."
              className="input-field resize-y leading-relaxed"
            />

            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="text-xs text-slate-500">
                {answerText.trim().split(/\s+/).filter(Boolean).length} words
              </span>
              <button
                type="submit"
                disabled={submitting || !answerText.trim()}
                className="btn-primary px-6 py-3"
              >
                {submitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Evaluating Answer...
                  </>
                ) : (
                  <>
                    <Send className="h-4 w-4" />
                    Submit Answer
                  </>
                )}
              </button>
            </div>
          </form>
        ) : (
          /* Answer Evaluation Panel */
          <div className="space-y-6">
            {/* Submitted Answer Echo */}
            <div className="glass-panel p-6">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Your Submitted Answer ({currentQuestion.answer.answer_mode})
                </span>
                <span className="text-xs text-slate-500">Locked — already evaluated</span>
              </div>
              <p className="text-sm text-slate-200 whitespace-pre-wrap leading-relaxed">
                {currentQuestion.answer.answer_text}
              </p>
            </div>

            {/* Score & 4-Criterion Breakdown */}
            <div className="glass-panel p-6 sm:p-8">
              <div className="flex flex-col md:flex-row items-center gap-8 border-b border-white/10 pb-6 mb-6">
                <ScoreRing
                  score={evaluation.total_score}
                  label="Answer Score"
                  size={140}
                />
                <div className="flex-1 w-full">
                  <div className="flex flex-wrap items-center gap-3 mb-3">
                    <span
                      className={`rounded-full border px-3.5 py-1 text-xs font-bold tracking-wide ${gradeBadgeClass(
                        evaluation.grade
                      )}`}
                    >
                      {evaluation.grade}
                    </span>
                    <span className="text-xs text-slate-400">
                      AI Rubric Evaluation (100 Points)
                    </span>
                  </div>
                  <p className="text-sm text-slate-200 leading-relaxed mb-4">
                    {evaluation.feedback_summary}
                  </p>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {[
                      {
                        label: 'Technical Accuracy',
                        val: evaluation.technical_accuracy_score,
                        max: 40,
                      },
                      {
                        label: 'Conceptual Understanding',
                        val: evaluation.conceptual_understanding_score,
                        max: 25,
                      },
                      {
                        label: 'Explanation Clarity',
                        val: evaluation.explanation_clarity_score,
                        max: 20,
                      },
                      {
                        label: 'Relevance & Completeness',
                        val: evaluation.relevance_completeness_score,
                        max: 15,
                      },
                    ].map((c) => (
                      <div key={c.label} className="rounded-xl bg-slate-950/60 border border-white/10 p-3">
                        <div className="flex justify-between text-xs mb-1">
                          <span className="text-slate-300">{c.label}</span>
                          <span className="font-mono font-semibold text-indigo-300">
                            {c.val}/{c.max}
                          </span>
                        </div>
                        <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-indigo-500"
                            style={{ width: `${Math.round((c.val / c.max) * 100)}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Detailed Feedback Sections */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5 mb-6">
                <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-4">
                  <div className="flex items-center gap-2 text-emerald-300 font-semibold text-sm mb-2">
                    <CheckCircle2 className="h-4 w-4" />
                    What You Answered Correctly
                  </div>
                  <ul className="space-y-1.5 text-xs sm:text-sm text-slate-300">
                    {evaluation.what_went_well.length > 0 ? (
                      evaluation.what_went_well.map((w, i) => <li key={i}>• {w}</li>)
                    ) : (
                      <li className="text-slate-400">No key points fully covered yet.</li>
                    )}
                  </ul>
                </div>

                <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-4">
                  <div className="flex items-center gap-2 text-amber-300 font-semibold text-sm mb-2">
                    <AlertCircle className="h-4 w-4" />
                    What Was Missing
                  </div>
                  <ul className="space-y-1.5 text-xs sm:text-sm text-slate-300">
                    {evaluation.what_was_missing.length > 0 ? (
                      evaluation.what_was_missing.map((m, i) => <li key={i}>• {m}</li>)
                    ) : (
                      <li className="text-slate-400">All major concepts were addressed.</li>
                    )}
                  </ul>
                </div>
              </div>

              {evaluation.incorrect_information.length > 0 && (
                <div className="mb-6 rounded-xl border border-rose-500/25 bg-rose-500/10 p-4">
                  <div className="flex items-center gap-2 text-rose-300 font-semibold text-sm mb-2">
                    <XCircle className="h-4 w-4" />
                    Incorrect Information Flagged
                  </div>
                  <ul className="space-y-1 text-xs sm:text-sm text-rose-100">
                    {evaluation.incorrect_information.map((item, i) => (
                      <li key={i}>• {item}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="space-y-4">
                <div className="rounded-xl border border-white/10 bg-slate-950/60 p-4">
                  <p className="text-xs font-semibold uppercase tracking-wider text-sky-400 mb-1.5">
                    Explanation of the Correct Answer
                  </p>
                  <p className="text-sm text-slate-200 leading-relaxed">
                    {evaluation.correct_explanation}
                  </p>
                </div>

                <div className="rounded-xl border border-white/10 bg-slate-950/60 p-4">
                  <div className="flex items-center gap-2 text-amber-300 text-xs font-semibold uppercase tracking-wider mb-2">
                    <Lightbulb className="h-4 w-4" />
                    Suggestions for Improvement
                  </div>
                  <ul className="space-y-1 text-sm text-slate-300">
                    {evaluation.improvement_suggestions.map((s, i) => (
                      <li key={i}>• {s}</li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-xl border border-indigo-500/25 bg-indigo-500/10 p-4">
                  <div className="flex items-center gap-2 text-indigo-300 text-xs font-semibold uppercase tracking-wider mb-1.5">
                    <Sparkles className="h-4 w-4" />
                    Example of a Better Answer
                  </div>
                  <p className="text-sm text-indigo-100 leading-relaxed">
                    {evaluation.better_answer_example}
                  </p>
                </div>
              </div>

              <div className="mt-6 flex justify-end">
                {isLastQuestion ? (
                  <button
                    type="button"
                    onClick={handleCompleteInterview}
                    disabled={completing}
                    className="btn-primary px-6 py-3 text-base"
                  >
                    {completing ? (
                      <>
                        <Loader2 className="h-5 w-5 animate-spin" />
                        Generating Final Report...
                      </>
                    ) : (
                      <>
                        View Final Performance Report
                        <ArrowRight className="h-4 w-4" />
                      </>
                    )}
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={handleNextQuestion}
                    disabled={loadingNext}
                    className="btn-primary px-6 py-3 text-base"
                  >
                    {loadingNext ? (
                      <>
                        <Loader2 className="h-5 w-5 animate-spin" />
                        Preparing Next Question...
                      </>
                    ) : (
                      <>
                        Next Question
                        <ArrowRight className="h-4 w-4" />
                      </>
                    )}
                  </button>
                )}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
