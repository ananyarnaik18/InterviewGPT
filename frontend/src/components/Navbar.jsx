import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  BrainCircuit,
  FileText,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  PlayCircle,
  Settings,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const navItems = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/resume/upload', label: 'Resume AI', icon: FileText },
    { to: '/interview/setup', label: 'New Interview', icon: PlayCircle },
    { to: '/history', label: 'History', icon: History },
    { to: '/settings', label: 'Profile', icon: Settings },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-[#070B14]/85 backdrop-blur-xl safe-top">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-2 px-4 py-3 sm:py-3.5 sm:px-6 lg:px-8">
        <Link to={user ? '/dashboard' : '/'} className="flex items-center gap-2.5 shrink-0">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 via-violet-500 to-sky-500 shadow-lg shadow-indigo-500/30">
            <BrainCircuit className="h-5 w-5 text-white" />
          </div>
          <div>
            <span className="text-base sm:text-lg font-bold tracking-tight text-white">Interview</span>
            <span className="text-base sm:text-lg font-bold tracking-tight gradient-text">GPT</span>
          </div>
        </Link>

        {user ? (
          <>
            <nav className="hidden md:flex items-center gap-1">
              {navItems.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  className={({ isActive }) =>
                    `flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-medium transition ${
                      isActive
                        ? 'bg-indigo-500/15 text-indigo-300 border border-indigo-500/30'
                        : 'text-slate-400 hover:text-slate-100 hover:bg-white/5'
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </NavLink>
              ))}
            </nav>

            <div className="hidden md:flex items-center gap-3">
              <div className="text-right">
                <p className="text-xs font-medium text-slate-200">{user.full_name}</p>
                <p className="text-[11px] text-slate-400">
                  {user.profile?.target_role || 'Candidate'}
                </p>
              </div>
              <button
                onClick={handleLogout}
                className="flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-xs font-medium text-slate-300 hover:bg-rose-500/10 hover:border-rose-500/30 hover:text-rose-300 transition"
              >
                <LogOut className="h-3.5 w-3.5" />
                Logout
              </button>
            </div>

            <button
              onClick={() => setMobileOpen((v) => !v)}
              className="md:hidden inline-flex h-11 w-11 items-center justify-center rounded-xl text-slate-300 hover:bg-white/10 active:bg-white/15 touch-manipulation"
              aria-label="Toggle Menu"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </>
        ) : (
          <div className="flex items-center gap-2 sm:gap-3">
            <Link to="/login" className="btn-secondary !px-3.5 sm:!px-4 py-2 text-xs sm:text-sm whitespace-nowrap">
              Sign In
            </Link>
            <Link to="/register" className="btn-primary !px-3.5 sm:!px-4 py-2 text-xs sm:text-sm whitespace-nowrap">
              <span className="sm:hidden">Get Started</span>
              <span className="hidden sm:inline">Start Free Interview</span>
            </Link>
          </div>
        )}
      </div>

      {user && mobileOpen && (
        <div className="md:hidden border-t border-white/10 bg-[#0B1120] px-4 py-3 space-y-1.5">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex min-h-[44px] items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-medium ${
                  isActive
                    ? 'bg-indigo-500/15 text-indigo-300'
                    : 'text-slate-300 hover:bg-white/5'
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
          <button
            onClick={handleLogout}
            className="flex min-h-[44px] w-full items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-medium text-rose-400 hover:bg-rose-500/10"
          >
            <LogOut className="h-4 w-4" />
            Logout
          </button>
        </div>
      )}
    </header>
  );
}
