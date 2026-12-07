import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  Scale,
  LayoutDashboard,
  PlusCircle,
  History,
  Sliders,
  GitCompare,
  UserCircle2,
  LogOut,
  Menu,
  X,
} from 'lucide-react';
import { clearStoredAuth, getStoredUser } from '../api/client';
import { AuthUser } from '../types';
import { AuthModal } from './AuthModal';

export const Navbar: React.FC = () => {
  const [user, setUser] = useState<AuthUser | null>(() => getStoredUser());
  const [authOpen, setAuthOpen] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    clearStoredAuth();
    setUser(null);
    window.location.reload();
  };

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center space-x-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
      isActive
        ? 'bg-indigo-600/20 text-indigo-400 border border-indigo-500/30'
        : 'text-slate-300 hover:bg-slate-800 hover:text-white'
    }`;

  return (
    <>
      <nav className="bg-slate-900/90 backdrop-blur-md border-b border-slate-800 sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-amber-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-indigo-500/20">
                <Scale className="w-6 h-6 text-white" />
              </div>
              <div>
                <div className="flex items-center space-x-2">
                  <span className="text-lg font-bold text-white tracking-tight">LegalOps Lease AI</span>
                  <span className="text-xs bg-indigo-500/20 text-indigo-300 font-semibold px-2 py-0.5 rounded border border-indigo-500/30">
                    TRACK: PS05
                  </span>
                </div>
                <p className="text-xs text-slate-400 hidden sm:block">
                  Grounded Lease Agreement Review Assistant
                </p>
              </div>
            </div>

            {/* Desktop Nav */}
            <div className="hidden md:flex items-center space-x-1.5">
              <NavLink to="/" className={navLinkClass}>
                <LayoutDashboard className="w-4 h-4" />
                <span>Dashboard</span>
              </NavLink>

              <NavLink
                to="/new"
                className={({ isActive }) =>
                  `flex items-center space-x-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-600/30'
                      : 'bg-indigo-600/80 hover:bg-indigo-600 text-white'
                  }`
                }
              >
                <PlusCircle className="w-4 h-4" />
                <span>New Review</span>
              </NavLink>

              <NavLink to="/history" className={navLinkClass}>
                <History className="w-4 h-4" />
                <span>History</span>
              </NavLink>

              <NavLink to="/compare" className={navLinkClass}>
                <GitCompare className="w-4 h-4" />
                <span>Compare</span>
              </NavLink>

              <NavLink to="/standards" className={navLinkClass}>
                <Sliders className="w-4 h-4" />
                <span>Standards</span>
              </NavLink>

              {/* Workspace / Auth Pill */}
              {user ? (
                <div className="flex items-center space-x-2 ml-2 pl-2 border-l border-slate-800">
                  <div className="text-right">
                    <div className="text-xs font-bold text-white leading-none">{user.full_name}</div>
                    <div className="text-[10px] text-emerald-400 mt-0.5">
                      {user.company_id} • {user.role}
                    </div>
                  </div>
                  <button
                    onClick={handleLogout}
                    title="Sign out"
                    className="p-1.5 rounded-lg text-slate-400 hover:text-red-400 hover:bg-slate-800"
                  >
                    <LogOut className="w-4 h-4" />
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => setAuthOpen(true)}
                  className="ml-2 flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors"
                >
                  <UserCircle2 className="w-4 h-4 text-indigo-400" />
                  <span>Workspace Sign In</span>
                </button>
              )}
            </div>

            {/* Mobile menu toggle */}
            <button
              onClick={() => setMobileOpen(!mobileOpen)}
              className="md:hidden p-2 rounded-lg text-slate-300 hover:bg-slate-800"
              aria-label="Toggle navigation menu"
            >
              {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>

          {mobileOpen && (
            <div className="md:hidden pb-4 space-y-1 border-t border-slate-800 pt-3">
              <NavLink to="/" onClick={() => setMobileOpen(false)} className={navLinkClass}>
                <LayoutDashboard className="w-4 h-4" />
                <span>Dashboard</span>
              </NavLink>
              <NavLink to="/new" onClick={() => setMobileOpen(false)} className={navLinkClass}>
                <PlusCircle className="w-4 h-4" />
                <span>New Review</span>
              </NavLink>
              <NavLink to="/history" onClick={() => setMobileOpen(false)} className={navLinkClass}>
                <History className="w-4 h-4" />
                <span>History</span>
              </NavLink>
              <NavLink to="/compare" onClick={() => setMobileOpen(false)} className={navLinkClass}>
                <GitCompare className="w-4 h-4" />
                <span>Compare</span>
              </NavLink>
              <NavLink to="/standards" onClick={() => setMobileOpen(false)} className={navLinkClass}>
                <Sliders className="w-4 h-4" />
                <span>Company Standards</span>
              </NavLink>
              <button
                onClick={() => {
                  setMobileOpen(false);
                  if (user) handleLogout();
                  else setAuthOpen(true);
                }}
                className="w-full text-left flex items-center space-x-1.5 px-3 py-2 rounded-lg text-sm font-medium text-indigo-300 hover:bg-slate-800"
              >
                <UserCircle2 className="w-4 h-4" />
                <span>{user ? `Sign Out (${user.company_id})` : 'Workspace Sign In'}</span>
              </button>
            </div>
          )}
        </div>
      </nav>

      <AuthModal
        isOpen={authOpen}
        onClose={() => setAuthOpen(false)}
        onSuccess={(u) => {
          setUser(u);
          window.location.reload();
        }}
      />
    </>
  );
};
