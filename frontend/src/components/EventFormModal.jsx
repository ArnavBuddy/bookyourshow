import React, { useState } from 'react';
import { X } from 'lucide-react';
import { api } from '../api/client';

function toLocalDateTimeInput(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(
    d.getHours()
  )}:${pad(d.getMinutes())}`;
}

export default function EventFormModal({ initialEvent, onClose, onSaved }) {
  const isEditing = Boolean(initialEvent);
  const [form, setForm] = useState({
    event_code: initialEvent?.event_code || '',
    name: initialEvent?.name || '',
    venue: initialEvent?.venue || '',
    category: initialEvent?.category || 'concert',
    date_time: toLocalDateTimeInput(initialEvent?.date_time),
    ticket_price: initialEvent?.ticket_price ?? '',
    seats_available: initialEvent?.seats_available ?? '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleField = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const payload = {
        event_code: form.event_code.trim(),
        name: form.name.trim(),
        venue: form.venue.trim(),
        category: form.category,
        date_time: new Date(form.date_time).toISOString(),
        ticket_price: Number(form.ticket_price),
        seats_available: parseInt(form.seats_available, 10),
      };
      const saved = isEditing
        ? await api.updateEvent(initialEvent.id, payload)
        : await api.createEvent(payload);
      onSaved(saved);
    } catch (err) {
      setError(err.message || 'Failed to save event.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-900">
            {isEditing ? 'Edit Event' : 'Create New Event'}
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Unique Event Code
              </label>
              <input
                required
                type="text"
                value={form.event_code}
                onChange={handleField('event_code')}
                placeholder="e.g. CON-2026-10"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Category</label>
              <select
                value={form.category}
                onChange={handleField('category')}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              >
                <option value="concert">Concert</option>
                <option value="conference">Conference</option>
                <option value="sports">Sports</option>
                <option value="theatre">Theatre</option>
              </select>
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Event Name</label>
            <input
              required
              type="text"
              value={form.name}
              onChange={handleField('name')}
              placeholder="e.g. Annual Tech Summit"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Venue</label>
            <input
              required
              type="text"
              value={form.venue}
              onChange={handleField('venue')}
              placeholder="e.g. Grand Auditorium, Bengaluru"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="sm:col-span-1">
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Ticket Price (₹)
              </label>
              <input
                required
                type="number"
                min="0"
                step="0.01"
                value={form.ticket_price}
                onChange={handleField('ticket_price')}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div className="sm:col-span-1">
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Seats Available
              </label>
              <input
                required
                type="number"
                min="0"
                step="1"
                value={form.seats_available}
                onChange={handleField('seats_available')}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div className="sm:col-span-1">
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Date &amp; Time
              </label>
              <input
                required
                type="datetime-local"
                value={form.date_time}
                onChange={handleField('date_time')}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          {error && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">
              {error}
            </div>
          )}

          <div className="flex items-center justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-indigo-600 px-5 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:opacity-60"
            >
              {submitting ? 'Saving...' : isEditing ? 'Update Event' : 'Create Event'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
