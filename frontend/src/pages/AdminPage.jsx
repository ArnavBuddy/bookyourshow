import React, { useCallback, useEffect, useState } from 'react';
import { Pencil, Plus, PlusCircle, Trash2 } from 'lucide-react';
import { api } from '../api/client';
import AddSeatsModal from '../components/AddSeatsModal';
import EventFormModal from '../components/EventFormModal';

export default function AdminPage({ onNotify }) {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [editingEvent, setEditingEvent] = useState(null);
  const [seatsEvent, setSeatsEvent] = useState(null);

  const loadAllEvents = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.listEvents(true);
      setEvents(data);
    } catch (err) {
      setError(err.message || 'Could not load events.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAllEvents();
  }, [loadAllEvents]);

  const handleDelete = async (ev) => {
    if (!window.confirm(`Delete "${ev.name}" (${ev.event_code})? This cannot be undone.`)) {
      return;
    }
    try {
      await api.deleteEvent(ev.id);
      onNotify(`Deleted event "${ev.name}".`);
      await loadAllEvents();
    } catch (err) {
      setError(err.message || 'Failed to delete event.');
    }
  };

  const now = new Date();
  const upcomingCount = events.filter((e) => new Date(e.date_time) > now).length;
  const totalSeats = events.reduce((acc, e) => acc + Number(e.seats_available || 0), 0);
  const soldOutCount = events.filter((e) => e.seats_available === 0).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">
            Admin Event Console
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Create, update, and remove events or release additional seat inventory.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowCreateModal(true)}
          className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" />
          Add New Event
        </button>
      </div>

      {/* KPI cards */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Total Events</p>
          <p className="mt-1 text-2xl font-extrabold text-slate-900">{events.length}</p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Upcoming</p>
          <p className="mt-1 text-2xl font-extrabold text-indigo-600">{upcomingCount}</p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Seats Remaining</p>
          <p className="mt-1 text-2xl font-extrabold text-emerald-600">
            {totalSeats.toLocaleString('en-IN')}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Sold Out</p>
          <p className="mt-1 text-2xl font-extrabold text-rose-600">{soldOutCount}</p>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-5 py-3.5">Code &amp; Event</th>
                <th className="px-5 py-3.5">Category</th>
                <th className="px-5 py-3.5">Date &amp; Venue</th>
                <th className="px-5 py-3.5 text-right">Price</th>
                <th className="px-5 py-3.5 text-right">Seats</th>
                <th className="px-5 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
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
                  <tr key={ev.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-slate-900">{ev.name}</p>
                      <p className="font-mono text-xs text-slate-400">{ev.event_code}</p>
                    </td>
                    <td className="px-5 py-3.5">
                      <span className="inline-flex rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium capitalize text-slate-700">
                        {ev.category}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-slate-600">
                      <p>{new Date(ev.date_time).toLocaleString()}</p>
                      <p className="text-xs text-slate-400">{ev.venue}</p>
                    </td>
                    <td className="px-5 py-3.5 text-right font-semibold text-slate-900">
                      ₹{Number(ev.ticket_price).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <span
                        className={`font-bold ${
                          ev.seats_available === 0 ? 'text-rose-600' : 'text-emerald-700'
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
                          className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
                        >
                          <PlusCircle className="h-3.5 w-3.5" />
                          Seats
                        </button>
                        <button
                          type="button"
                          onClick={() => setEditingEvent(ev)}
                          title="Edit Event"
                          className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(ev)}
                          title="Delete Event"
                          className="rounded-lg border border-rose-200 p-1.5 text-rose-600 hover:bg-rose-50"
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

      {showCreateModal && (
        <EventFormModal
          onClose={() => setShowCreateModal(false)}
          onSaved={(saved) => {
            setShowCreateModal(false);
            onNotify(`Created event "${saved.name}" (${saved.event_code}).`);
            loadAllEvents();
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
            loadAllEvents();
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
          loadAllEvents();
        }}
      />
    </div>
  );
}
