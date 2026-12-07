import React from 'react';
import { Bot, Sparkles, Volume2 } from 'lucide-react';

export default function AIAvatar({ state = 'idle', role = 'Technical Interviewer' }) {
  // state: 'idle' | 'speaking' | 'listening' | 'thinking'
  return (
    <div className="flex items-center gap-4">
      <div className="relative flex items-center justify-center">
        {(state === 'speaking' || state === 'thinking') && (
          <span
            className={`absolute inset-0 rounded-full animate-ping ${
              state === 'speaking' ? 'bg-indigo-500/35' : 'bg-violet-500/30'
            }`}
          />
        )}
        <div
          className={`relative flex h-14 w-14 items-center justify-center rounded-2xl border bg-gradient-to-br from-indigo-600/30 via-violet-600/25 to-sky-500/25 shadow-lg ${
            state === 'speaking'
              ? 'border-indigo-400 shadow-indigo-500/30'
              : state === 'listening'
              ? 'border-emerald-400 shadow-emerald-500/30'
              : 'border-white/15 shadow-indigo-500/15'
          }`}
        >
          <Bot className="h-7 w-7 text-indigo-200" />
          {state === 'speaking' && (
            <span className="absolute -bottom-1 -right-1 flex h-5 w-5 items-center justify-center rounded-full bg-indigo-500 text-white">
              <Volume2 className="h-3 w-3" />
            </span>
          )}
          {state === 'thinking' && (
            <span className="absolute -bottom-1 -right-1 flex h-5 w-5 items-center justify-center rounded-full bg-violet-500 text-white">
              <Sparkles className="h-3 w-3 animate-spin" />
            </span>
          )}
        </div>
      </div>
      <div>
        <div className="flex items-center gap-2">
          <p className="text-sm font-semibold text-white">InterviewGPT AI</p>
          <span
            className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ${
              state === 'speaking'
                ? 'bg-indigo-500/20 text-indigo-300'
                : state === 'listening'
                ? 'bg-emerald-500/20 text-emerald-300'
                : state === 'thinking'
                ? 'bg-violet-500/20 text-violet-300'
                : 'bg-slate-800 text-slate-400'
            }`}
          >
            {state === 'speaking'
              ? 'Speaking'
              : state === 'listening'
              ? 'Listening...'
              : state === 'thinking'
              ? 'Analyzing...'
              : 'Ready'}
          </span>
        </div>
        <p className="text-xs text-slate-400">{role} Panelist</p>
      </div>
    </div>
  );
}
