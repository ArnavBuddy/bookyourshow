import React, { useState } from 'react';
import { Calendar, Lock, Mail, Moon, ShieldCheck, Sun, Ticket, User } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const INPUT_CLASS =
  'w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:placeholder:text-slate-400 dark:focus:border-indigo-400 dark:focus:ring-indigo-900/50';

export default function AuthPage({ darkMode, onToggleDarkMode }) {
  const { login, register } = useAuth();
  const [mode, setMode] = useState('login');
  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleField = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login({ email: form.email, password: form.password });
      } else {
        await register({
          name: form.name,
          email: form.email,
          password: form.password,
        });
      }
    } catch (err) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (email, password) => {
    setMode('login');
    setError('');
    setForm((prev) => ({ ...prev, email, password }));
  };

  return (
    <div className="flex min-h-screen bg-slate-50 dark:bg-slate-950">
      {/* Left branding panel */}
      <div className="hidden w-1/2 flex-col justify-between bg-gradient-to-br from-indigo-700 via-indigo-800 to-slate-900 p-12 text-white lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white/15 backdrop-blur-sm">
            <Ticket className="h-6 w-6" />
          </div>
          <div>
            <span className="text-xl font-bold tracking-tight">BookYourShow</span>
            <p className="text-xs text-indigo-200">Event Ticket Booking System</p>
          </div>
        </div>

        <div className="max-w-md space-y-6">
          <h1 className="text-4xl font-extrabold leading-tight tracking-tight">
            Discover live events &amp; book seats in seconds.
          </h1>
          <p className="text-base leading-relaxed text-indigo-100/90">
            Browse upcoming concerts, conferences, sports, and theatre shows with live seat
            availability, instant ticket confirmations, waitlist alerts, and hassle-free pre-event cancellations.
          </p>
          <div className="grid grid-cols-2 gap-4 pt-2">
            <div className="rounded-2xl bg-white/10 p-4 backdrop-blur-sm">
              <Calendar className="mb-2 h-5 w-5 text-indigo-200" />
              <p className="text-sm font-semibold">Live Inventory</p>
              <p className="mt-0.5 text-xs text-indigo-200">
                Atomic seat tracking prevents overselling.
              </p>
            </div>
            <div className="rounded-2xl bg-white/10 p-4 backdrop-blur-sm">
              <ShieldCheck className="mb-2 h-5 w-5 text-indigo-200" />
              <p className="text-sm font-semibold">Role-Based Control</p>
              <p className="mt-0.5 text-xs text-indigo-200">
                Dedicated Admin Console for event &amp; seat ops.
              </p>
            </div>
          </div>
        </div>

        <p className="text-xs text-indigo-200/80">
          Built with FastAPI, SQLite, React, and Tailwind CSS using Test-Driven Development.
        </p>
      </div>

      {/* Right form panel */}
      <div className="relative flex flex-1 items-center justify-center p-6 sm:p-12">
        {onToggleDarkMode && (
          <button
            type="button"
            onClick={onToggleDarkMode}
            title={darkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
            aria-label={darkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
            className="absolute right-5 top-5 inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-amber-300 dark:hover:bg-slate-800"
          >
            {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            <span>{darkMode ? 'Light' : 'Dark'}</span>
          </button>
        )}

        <div className="w-full max-w-md">
          <div className="mb-8 flex items-center gap-2.5 lg:hidden">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-white">
              <Ticket className="h-5 w-5" />
            </div>
            <span className="text-xl font-bold text-slate-900 dark:text-white">BookYourShow</span>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-6 flex rounded-xl bg-slate-100 p-1 dark:bg-slate-800">
              <button
                type="button"
                onClick={() => {
                  setMode('login');
                  setError('');
                }}
                className={`flex-1 rounded-lg py-2 text-sm font-semibold transition ${
                  mode === 'login'
                    ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-700 dark:text-white'
                    : 'text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'
                }`}
              >
                Sign In
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode('register');
                  setError('');
                }}
                className={`flex-1 rounded-lg py-2 text-sm font-semibold transition ${
                  mode === 'register'
                    ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-700 dark:text-white'
                    : 'text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'
                }`}
              >
                Create Account
              </button>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === 'register' && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">
                    Full Name
                  </label>
                  <div className="relative">
                    <User className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                    <input
                      required
                      type="text"
                      value={form.name}
                      onChange={handleField('name')}
                      placeholder="Arnav Majithia"
                      className={INPUT_CLASS}
                    />
                  </div>
                </div>
              )}

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">
                  Email Address
                </label>
                <div className="relative">
                  <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    required
                    type="email"
                    value={form.email}
                    onChange={handleField('email')}
                    placeholder="you@example.com"
                    className={INPUT_CLASS}
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">
                  Password
                </label>
                <div className="relative">
                  <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    required
                    minLength={6}
                    type="password"
                    value={form.password}
                    onChange={handleField('password')}
                    placeholder="Minimum 6 characters"
                    className={INPUT_CLASS}
                  />
                </div>
              </div>

              {error && (
                <div className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300">
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={submitting}
                className="w-full rounded-xl bg-indigo-600 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:opacity-60"
              >
                {submitting
                  ? 'Please wait...'
                  : mode === 'login'
                    ? 'Sign In'
                    : 'Create Account'}
              </button>
            </form>

            <div className="mt-6 border-t border-slate-100 pt-4 dark:border-slate-800">
              <p className="mb-2 text-xs font-medium text-slate-500 dark:text-slate-400">
                Quick-fill seeded demo accounts (run <code className="font-mono">python seed.py</code>):
              </p>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => fillDemo('user@eventbook.com', 'User@123')}
                  className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                >
                  Demo Attendee
                </button>
                <button
                  type="button"
                  onClick={() => fillDemo('admin@eventbook.com', 'Admin@123')}
                  className="rounded-lg border border-indigo-200 bg-indigo-50/50 px-2.5 py-1.5 text-xs font-medium text-indigo-700 hover:bg-indigo-50 dark:border-indigo-800 dark:bg-indigo-950/50 dark:text-indigo-300 dark:hover:bg-indigo-900/50"
                >
                  Demo Admin
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
