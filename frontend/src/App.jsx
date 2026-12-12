import React, { useEffect, useState } from 'react';
import { CheckCircle2, X } from 'lucide-react';
import Navbar from './components/Navbar';
import { useAuth } from './context/AuthContext';
import AdminPage from './pages/AdminPage';
import AuthPage from './pages/AuthPage';
import EventsPage from './pages/EventsPage';
import MyBookingsPage from './pages/MyBookingsPage';

export default function App() {
  const { user, loading } = useAuth();
  const [activeTab, setActiveTab] = useState('events');
  const [toast, setToast] = useState('');
  const [darkMode, setDarkMode] = useState(() => localStorage.getItem('stagepass_theme') === 'dark');

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode);
    localStorage.setItem('stagepass_theme', darkMode ? 'dark' : 'light');
  }, [darkMode]);

  const showToast = (message) => {
    setToast(message);
    window.clearTimeout(window.__stagepassToastTimer);
    window.__stagepassToastTimer = window.setTimeout(() => setToast(''), 5000);
  };

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm font-medium text-slate-500 dark:bg-slate-950 dark:text-slate-400">
        Loading StagePass...
      </div>
    );
  }

  if (!user) {
    return <AuthPage />;
  }

  const resolvedTab = activeTab === 'admin' && user.role !== 'admin' ? 'events' : activeTab;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <Navbar
        activeTab={resolvedTab}
        onChangeTab={setActiveTab}
        darkMode={darkMode}
        onToggleDarkMode={() => setDarkMode((prev) => !prev)}
      />

      {toast && (
        <div className="mx-auto mt-4 max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800 shadow-sm dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-200">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
              <span>{toast}</span>
            </div>
            <button
              type="button"
              onClick={() => setToast('')}
              className="rounded-md p-0.5 text-emerald-600 hover:bg-emerald-100 dark:text-emerald-400 dark:hover:bg-emerald-900"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}

      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {resolvedTab === 'events' && <EventsPage onNotify={showToast} />}
        {resolvedTab === 'bookings' && <MyBookingsPage onNotify={showToast} />}
        {resolvedTab === 'admin' && user.role === 'admin' && <AdminPage onNotify={showToast} />}
      </main>
    </div>
  );
}
