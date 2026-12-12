import React, { useCallback, useEffect, useState } from 'react';
import { ClipboardList, Download, Pencil, Plus, PlusCircle, Trash2 } from 'lucide-react';
import { api } from '../api/client';
import AddSeatsModal from '../components/AddSeatsModal';
import AdminAnalytics from '../components/AdminAnalytics';
import EventFormModal from '../components/EventFormModal';

const ACTION_BADGE = {
  EVENT_CREATED: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  EVENT_UPDATED: 'bg-indigo-50 text-indigo-700 ring-indigo-200',
  EVENT_DELETED: 'bg-rose-50 text-rose-700 ring-rose-200',
  SEATS_ADDED: 'bg-amber-50 text-amber-700 ring-amber-200',
};

export default function AdminPage({ onNotify }) {
  const [events, setEvents] = useState([]);
  const [stats, setStats] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState('');
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [editingEvent, setEditingEvent] = useState(null);
  const [seatsEvent, setSeatsEvent] = useState(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [eventsData, statsData, logsData] = await Promise.all([
        api.listEvents(true),
        api.getAdminStats(),
        api.getAuditLogs(25),
      ]);
      setEvents(eventsData);
      setStats(statsData);
      setAuditLogs(logsData);
    } catch (err) {
      setError(err.message || 'Could not load admin dashboard.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleExportCsv = async () => {
    setExporting(true);
    setError('');
    try {
      await api.downloadBookingsCsv();
      onNotify('Exported bookings roster to bookyourshow-bookings.csv.');
    } catch (err) {
      setError(err.message || 'Could not export bookings CSV.');
    } finally {
      setExporting(false);
    }
  };

  const handleDelete = async (ev) => {
    if (!window.confirm(`Delete "${ev.name}" (${ev.event_code})? This cannot be undone.`)) {
      return;
    }
    try {
      await api.deleteEvent(ev.id);
      onNotify(`Deleted event "${ev.name}".`);
      await loadDashboard();
    } catch (err) {
      setError(err.message || 'Failed to delete event.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Admin Event Console
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Monitor live ticket sales, seat occupancy, audit logs, and manage events or seat inventory.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            disabled={exporting}
            onClick={handleExportCsv}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
          >
            <Download className="h-4 w-4" />
            {exporting ? 'Exporting...' : 'Export CSV'}
          </button>
          <button
            type="button"
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
          >
            <Plus className="h-4 w-4" />
            Add New Event
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* Visual Analytics Dashboard */}
      <AdminAnalytics stats={stats} loading={loading} />

      {/* Event Management Table */}
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="border-b border-slate-100 px-5 py-3.5 dark:border-slate-800">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">
            Manage Events &amp; Seat Inventory
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm dark:divide-slate-800">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:bg-slate-800/60 dark:text-slate-400">
              <tr>
                <th className="px-5 py-3.5">Code &amp; Event</th>
                <th className="px-5 py-3.5">Category</th>
                <th className="px-5 py-3.5">Date &amp; Venue</th>
                <th className="px-5 py-3.5 text-right">Price</th>
                <th className="px-5 py-3.5 text-right">Seats</th>
                <th className="px-5 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-5 py-10 text-center text-slate-400">
                    Loading events...
                  </td>
                </tr>
              ) : events.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-10 text-center text-slate-400">
                    No events created yet. Click &ldquo;Add New Event&rdquo; to get started.
                  </td>
                </tr>
              ) : (
                events.map((ev) => (
                  <tr key={ev.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-slate-900 dark:text-white">{ev.name}</p>
                      <p className="font-mono text-xs text-slate-400">{ev.event_code}</p>
                    </td>
                    <td className="px-5 py-3.5">
                      <span className="inline-flex rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium capitalize text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                        {ev.category}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-slate-600 dark:text-slate-300">
                      <p>{new Date(ev.date_time).toLocaleString()}</p>
                      <p className="text-xs text-slate-400">{ev.venue}</p>
                    </td>
                    <td className="px-5 py-3.5 text-right font-semibold text-slate-900 dark:text-white">
                      ₹{Number(ev.ticket_price).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <span
                        className={`font-bold ${
                          ev.seats_available === 0 ? 'text-rose-600' : 'text-emerald-700 dark:text-emerald-400'
                        }`}
                      >
                        {ev.seats_available}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => setSeatsEvent(ev)}
                          title="Add Seats"
                          className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs font-semibold text-emerald-700 hover:bg-emerald-100 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300"
                        >
                          <PlusCircle className="h-3.5 w-3.5" />
                          Seats
                        </button>
                        <button
                          type="button"
                          onClick={() => setEditingEvent(ev)}
                          title="Edit Event"
                          className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(ev)}
                          title="Delete Event"
                          className="rounded-lg border border-rose-200 p-1.5 text-rose-600 hover:bg-rose-50 dark:border-rose-800 dark:text-rose-400 dark:hover:bg-rose-950/50"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Admin Audit Trail */}
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5 dark:border-slate-800">
          <div className="flex items-center gap-2">
            <ClipboardList className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">
              Admin Audit Log
            </h2>
          </div>
          <span className="text-xs text-slate-400">
            {auditLogs.length} recent action{auditLogs.length === 1 ? '' : 's'}
          </span>
        </div>
        {auditLogs.length === 0 ? (
          <p className="px-5 py-8 text-center text-sm text-slate-400">
            No administrative actions logged yet. Create, update, delete an event, or add seats to record an entry.
          </p>
        ) : (
          <ul className="divide-y divide-slate-100 dark:divide-slate-800">
            {auditLogs.map((entry) => (
              <li
                key={entry.id}
                className="flex flex-col justify-between gap-2 px-5 py-3 text-sm sm:flex-row sm:items-center"
              >
                <div className="flex flex-wrap items-center gap-2.5">
                  <span
                    className={`inline-flex rounded-full px-2.5 py-0.5 text-[11px] font-semibold ring-1 ring-inset ${
                      ACTION_BADGE[entry.action] || 'bg-slate-100 text-slate-700 ring-slate-200'
                    }`}
                  >
                    {entry.action}
                  </span>
                  <span className="font-medium text-slate-800 dark:text-slate-200">
                    {entry.details}
                  </span>
                </div>
                <div className="text-xs text-slate-400 sm:text-right">
                  <span className="font-medium text-slate-600 dark:text-slate-300">
                    {entry.actor_name}
                  </span>{' '}
                  · {new Date(entry.created_at).toLocaleString()}
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      {showCreateModal && (
        <EventFormModal
          onClose={() => setShowCreateModal(false)}
          onSaved={(saved) => {
            setShowCreateModal(false);
            onNotify(`Created event "${saved.name}" (${saved.event_code}).`);
            loadDashboard();
          }}
        />
      )}

      {editingEvent && (
        <EventFormModal
          initialEvent={editingEvent}
          onClose={() => setEditingEvent(null)}
          onSaved={(saved) => {
            setEditingEvent(null);
            onNotify(`Updated event "${saved.name}".`);
            loadDashboard();
          }}
        />
      )}

      <AddSeatsModal
        event={seatsEvent}
        onClose={() => setSeatsEvent(null)}
        onAdded={(updated) => {
          setSeatsEvent(null);
          onNotify(
            `Added seats to "${updated.name}" — now ${updated.seats_available} seats available.`
          );
          loadDashboard();
        }}
      />
    </div>
  );
}
