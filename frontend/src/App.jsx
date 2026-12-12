import React, { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, X } from 'lucide-react';
import { api } from './api/client';
import ChatWidget from './components/ChatWidget';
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
  const [notifications, setNotifications] = useState([]);
  const [darkMode, setDarkMode] = useState(() => localStorage.getItem('bookyourshow_theme') === 'dark');

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode);
    localStorage.setItem('bookyourshow_theme', darkMode ? 'dark' : 'light');
  }, [darkMode]);

  const showToast = useCallback((message) => {
    setToast(message);
    window.clearTimeout(window.__bookyourshowToastTimer);
    window.__bookyourshowToastTimer = window.setTimeout(() => setToast(''), 6000);
  }, []);

  const loadNotifications = useCallback(
    async (notifyOnNew = false) => {
      if (!user) {
        setNotifications([]);
        return;
      }
      try {
        const list = await api.getMyNotifications();
        setNotifications((prev) => {
          if (notifyOnNew) {
            const prevIds = new Set(prev.map((n) => n.id));
            const fresh = list.find((n) => !n.is_read && !prevIds.has(n.id));
            if (fresh) {
              showToast(fresh.message);
            }
          }
          return list;
        });
      } catch {
        // Silently ignore transient notification fetch errors
      }
    },
    [user, showToast]
  );

  useEffect(() => {
    loadNotifications(false);
  }, [loadNotifications]);

  // Listen for live waitlist notifications over SSE
  useEffect(() => {
    if (!user || typeof window === 'undefined' || !window.EventSource) {
      return undefined;
    }
    const source = new EventSource(api.getEventsStreamUrl());
    const handleSeatUpdate = (evt) => {
      try {
        const payload = JSON.parse(evt.data);
        if (payload.action === 'waitlist_notified') {
          loadNotifications(true);
        }
      } catch {
        // Ignore malformed payloads
      }
    };
    source.addEventListener('seat_update', handleSeatUpdate);
    return () => {
      source.removeEventListener('seat_update', handleSeatUpdate);
      source.close();
    };
  }, [user, loadNotifications]);

  const handleMarkNotificationRead = async (notificationId) => {
    try {
      const updated = await api.markNotificationRead(notificationId);
      setNotifications((prev) => prev.map((n) => (n.id === notificationId ? updated : n)));
    } catch {
      // Ignore errors
    }
  };

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm font-medium text-slate-500 dark:bg-slate-950 dark:text-slate-400">
        Loading BookYourShow...
      </div>
    );
  }

  if (!user) {
    return (
      <AuthPage
        darkMode={darkMode}
        onToggleDarkMode={() => setDarkMode((prev) => !prev)}
      />
    );
  }

  const resolvedTab = activeTab === 'admin' && user.role !== 'admin' ? 'events' : activeTab;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <Navbar
        activeTab={resolvedTab}
        onChangeTab={setActiveTab}
        darkMode={darkMode}
        onToggleDarkMode={() => setDarkMode((prev) => !prev)}
        notifications={notifications}
        onMarkNotificationRead={handleMarkNotificationRead}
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

      <ChatWidget onNotify={showToast} />
    </div>
  );
}
