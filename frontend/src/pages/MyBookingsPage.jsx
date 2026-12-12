import React, { useCallback, useEffect, useState } from 'react';
import { Calendar, CheckCircle2, MapPin, Ticket, XCircle } from 'lucide-react';
import { api } from '../api/client';

export default function MyBookingsPage({ onNotify }) {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [cancellingId, setCancellingId] = useState(null);
  const [error, setError] = useState('');

  const loadBookings = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getMyBookings();
      setBookings(data);
    } catch (err) {
      setError(err.message || 'Could not load your bookings.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadBookings();
  }, [loadBookings]);

  const handleCancel = async (booking) => {
    setCancellingId(booking.id);
    setError('');
    try {
      await api.cancelBooking(booking.id);
      onNotify(
        `Cancelled booking #${booking.id} for "${booking.event_name}" — ${booking.tickets} seat(s) returned.`
      );
      await loadBookings();
    } catch (err) {
      setError(err.message || 'Could not cancel booking.');
    } finally {
      setCancellingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">My Bookings</h1>
        <p className="mt-1 text-sm text-slate-500">
          Review your confirmed tickets and cancel upcoming reservations before the event starts.
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="space-y-4">
          {[1, 2].map((i) => (
            <div
              key={i}
              className="h-32 animate-pulse rounded-2xl border border-slate-200 bg-white"
            />
          ))}
        </div>
      ) : bookings.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center">
          <Ticket className="h-10 w-10 text-slate-300" />
          <h3 className="mt-3 text-base font-semibold text-slate-800">No bookings yet</h3>
          <p className="mt-1 text-sm text-slate-500">
            Browse Upcoming Events to book your first ticket.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {bookings.map((booking) => {
            const isConfirmed = booking.status === 'confirmed';
            return (
              <div
                key={booking.id}
                className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center"
              >
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        isConfirmed
                          ? 'bg-emerald-50 text-emerald-700 ring-1 ring-inset ring-emerald-200'
                          : 'bg-slate-100 text-slate-600 ring-1 ring-inset ring-slate-200'
                      }`}
                    >
                      {isConfirmed ? (
                        <CheckCircle2 className="h-3.5 w-3.5" />
                      ) : (
                        <XCircle className="h-3.5 w-3.5" />
                      )}
                      {isConfirmed ? 'Confirmed' : 'Cancelled'}
                    </span>
                    <span className="font-mono text-xs text-slate-400">
                      Booking #{booking.id} · {booking.event_code}
                    </span>
                  </div>

                  <h3 className="text-lg font-bold text-slate-900">{booking.event_name}</h3>

                  <div className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-slate-600">
                    <span className="inline-flex items-center gap-1.5">
                      <Calendar className="h-4 w-4 text-indigo-500" />
                      {new Date(booking.event_date_time).toLocaleString()}
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <MapPin className="h-4 w-4 text-indigo-500" />
                      {booking.event_venue}
                    </span>
                  </div>

                  <p className="text-xs text-slate-400">
                    Booked on {new Date(booking.booked_at).toLocaleString()} · {booking.tickets}{' '}
                    ticket{booking.tickets > 1 ? 's' : ''} × ₹
                    {Number(booking.unit_price).toLocaleString('en-IN', {
                      minimumFractionDigits: 2,
                    })}
                  </p>
                </div>

                <div className="flex items-center justify-between gap-4 border-t border-slate-100 pt-3 sm:flex-col sm:items-end sm:border-0 sm:pt-0">
                  <div className="text-left sm:text-right">
                    <p className="text-[11px] font-medium uppercase tracking-wide text-slate-400">
                      Total Paid
                    </p>
                    <p className="text-xl font-extrabold text-slate-900">
                      ₹
                      {Number(booking.total_price).toLocaleString('en-IN', {
                        minimumFractionDigits: 2,
                      })}
                    </p>
                  </div>

                  {booking.can_cancel && (
                    <button
                      type="button"
                      disabled={cancellingId === booking.id}
                      onClick={() => handleCancel(booking)}
                      className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs font-semibold text-rose-700 transition hover:bg-rose-100 disabled:opacity-50"
                    >
                      {cancellingId === booking.id ? 'Cancelling...' : 'Cancel Booking'}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
