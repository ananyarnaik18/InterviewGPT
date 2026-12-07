import React from 'react';

export default function ScoreRing({ score = 0, label = 'Score', size = 128, sublabel = '' }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const strokeWidth = 10;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  const colorClass =
    clamped >= 90
      ? 'stroke-emerald-400'
      : clamped >= 80
      ? 'stroke-sky-400'
      : clamped >= 70
      ? 'stroke-indigo-400'
      : clamped >= 50
      ? 'stroke-amber-400'
      : 'stroke-rose-400';

  return (
    <div className="flex flex-col items-center">
      <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            strokeWidth={strokeWidth}
            className="fill-none stroke-slate-800"
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            className={`fill-none transition-all duration-700 ${colorClass}`}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-2xl font-extrabold text-white">{Math.round(clamped)}</span>
          <span className="text-[11px] font-medium text-slate-400">/ 100</span>
        </div>
      </div>
      {label && <p className="mt-2 text-xs font-semibold uppercase tracking-wider text-slate-300">{label}</p>}
      {sublabel && <p className="text-xs text-slate-400 mt-0.5">{sublabel}</p>}
    </div>
  );
}
