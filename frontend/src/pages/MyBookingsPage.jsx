import React, { useCallback, useEffect, useState } from 'react';
import { BellRing, Calendar, CheckCircle2, MapPin, QrCode, Ticket, XCircle } from 'lucide-react';
import { api } from '../api/client';

/**
 * Generates a deterministic 21x21 SVG QR-style check-in matrix from a ticket verification token.
 */
function buildTicketQrSvg(code) {
  const size = 21;
  let hash = 2166136261;
  for (let i = 0; i < code.length; i += 1) {
    hash ^= code.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }

  const isFinder = (r, c) => {
    const inBox = (br, bc) => r >= br && r < br + 7 && c >= bc && c < bc + 7;
    const isBorder = (br, bc) =>
      r === br || r === br + 6 || c === bc || c === bc + 6 || (r >= br + 2 && r <= br + 4 && c >= bc + 2 && c <= bc + 4);
    if (inBox(0, 0)) return isBorder(0, 0);
    if (inBox(0, size - 7)) return isBorder(0, size - 7);
    if (inBox(size - 7, 0)) return isBorder(size - 7, 0);
    return null;
  };

  const rects = [];
  for (let r = 0; r < size; r += 1) {
    for (let c = 0; c < size; c += 1) {
      const finder = isFinder(r, c);
      let dark = false;
      if (finder !== null) {
        dark = finder;
      } else {
        const bitSeed = Math.imul(hash ^ (r * 31 + c * 17), 2654435761) >>> 0;
        dark = (bitSeed & 1) === 1;
      }
      if (dark) {
        rects.push(`<rect x="${c * 6}" y="${r * 6}" width="6" height="6" fill="#0f172a"/>`);
      }
    }
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size * 6} ${size * 6}" width="136" height="136">${rects.join('')}</svg>`;
}

function openPrintableTicketPass(booking) {
  const token = `BOOKYOURSHOW|B${booking.id}|${booking.event_code}|QTY${booking.tickets}`;
  const qrSvg = buildTicketQrSvg(token);
  const win = window.open('', '_blank', 'width=720,height=640');
  if (!win) {
    return;
  }
  win.document.write(`<!doctype html>
<html>
<head>
  <title>BookYourShow E-Ticket #${booking.id}</title>
  <style>
    body { font-family: Inter, system-ui, -apple-system, sans-serif; background: #f8fafc; margin: 0; padding: 32px; color: #0f172a; }
    .pass { max-width: 580px; margin: 0 auto; background: #fff; border: 1px solid #e2e8f0; border-radius: 18px; overflow: hidden; box-shadow: 0 12px 32px rgba(15,23,42,.08); }
    .header { background: linear-gradient(135deg, #4f46e5, #3730a3); color: #fff; padding: 24px 28px; display: flex; justify-content: space-between; align-items: center; }
    .brand { font-size: 20px; font-weight: 800; letter-spacing: -0.02em; }
    .badge { background: rgba(255,255,255,.18); padding: 5px 12px; border-radius: 999px; font-size: 12px; font-weight: 700; }
    .body { padding: 28px; display: flex; justify-content: space-between; gap: 24px; align-items: center; }
    h1 { margin: 0 0 10px; font-size: 22px; }
    .meta { font-size: 13px; color: #475569; line-height: 1.7; }
    .qr { text-align: center; padding: 12px; border: 1px dashed #cbd5e1; border-radius: 14px; background: #f8fafc; }
    .token { font-family: monospace; font-size: 10px; color: #64748b; margin-top: 8px; }
    .footer { border-top: 1px dashed #cbd5e1; padding: 16px 28px; display: flex; justify-content: space-between; font-size: 13px; background: #f8fafc; }
    @media print { body { background: #fff; padding: 0; } .pass { box-shadow: none; } }
  </style>
</head>
<body>
  <div class="pass">
    <div class="header">
      <div class="brand">BookYourShow E-Ticket</div>
      <div class="badge">CONFIRMED · #${booking.id}</div>
    </div>
    <div class="body">
      <div>
        <h1>${booking.event_name}</h1>
        <div class="meta">
          <div><strong>Event Code:</strong> ${booking.event_code}</div>
          <div><strong>Date &amp; Time:</strong> ${new Date(booking.event_date_time).toLocaleString()}</div>
          <div><strong>Venue:</strong> ${booking.event_venue}</div>
          <div><strong>Admit:</strong> ${booking.tickets} Ticket(s)</div>
        </div>
      </div>
      <div class="qr">
        ${qrSvg}
        <div class="token">${token}</div>
      </div>
    </div>
    <div class="footer">
      <span>Booked on ${new Date(booking.booked_at).toLocaleString()}</span>
      <strong>Total Paid: ₹${Number(booking.total_price).toLocaleString('en-IN', { minimumFractionDigits: 2 })}</strong>
    </div>
  </div>
  <script>window.onload = function () { window.print(); };</script>
</body>
</html>`);
  win.document.close();
}

export default function MyBookingsPage({ onNotify }) {
  const [bookings, setBookings] = useState([]);
  const [waitlist, setWaitlist] = useState([]);
  const [loading, setLoading] = useState(true);
  const [cancellingId, setCancellingId] = useState(null);
  const [leavingEventId, setLeavingEventId] = useState(null);
  const [error, setError] = useState('');

  const loadBookingsAndWaitlist = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [bookingsData, waitlistData] = await Promise.all([
        api.getMyBookings(),
        api.getMyWaitlist(),
      ]);
      setBookings(bookingsData);
      setWaitlist(waitlistData);
    } catch (err) {
      setError(err.message || 'Could not load your bookings.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadBookingsAndWaitlist();
  }, [loadBookingsAndWaitlist]);

  const handleCancel = async (booking) => {
    setCancellingId(booking.id);
    setError('');
    try {
      await api.cancelBooking(booking.id);
      onNotify(
        `Cancelled booking #${booking.id} for "${booking.event_name}" — ${booking.tickets} seat(s) returned.`
      );
      await loadBookingsAndWaitlist();
    } catch (err) {
      setError(err.message || 'Could not cancel booking.');
    } finally {
      setCancellingId(null);
    }
  };

  const handleLeaveWaitlist = async (entry) => {
    setLeavingEventId(entry.event_id);
    setError('');
    try {
      await api.leaveWaitlist(entry.event_id);
      onNotify(`Left waitlist for "${entry.event_name}".`);
      await loadBookingsAndWaitlist();
    } catch (err) {
      setError(err.message || 'Could not leave waitlist.');
    } finally {
      setLeavingEventId(null);
    }
  };

  return (
    <div className="space-y-8">
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            My Bookings
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Review your confirmed tickets, download QR check-in passes, or cancel upcoming reservations.
          </p>
        </div>

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300">
            {error}
          </div>
        )}

        {loading ? (
          <div className="space-y-4">
            {[1, 2].map((i) => (
              <div
                key={i}
                className="h-32 animate-pulse rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900"
              />
            ))}
          </div>
        ) : bookings.length === 0 ? (
          <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center dark:border-slate-700 dark:bg-slate-900">
            <Ticket className="h-10 w-10 text-slate-300 dark:text-slate-600" />
            <h3 className="mt-3 text-base font-semibold text-slate-800 dark:text-slate-200">
              No bookings yet
            </h3>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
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
                  className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:flex-row sm:items-center"
                >
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          isConfirmed
                            ? 'bg-emerald-50 text-emerald-700 ring-1 ring-inset ring-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:ring-emerald-800'
                            : 'bg-slate-100 text-slate-600 ring-1 ring-inset ring-slate-200 dark:bg-slate-800 dark:text-slate-400 dark:ring-slate-700'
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

                    <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                      {booking.event_name}
                    </h3>

                    <div className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-slate-600 dark:text-slate-300">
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

                  <div className="flex items-center justify-between gap-3 border-t border-slate-100 pt-3 dark:border-slate-800 sm:flex-col sm:items-end sm:border-0 sm:pt-0">
                    <div className="text-left sm:text-right">
                      <p className="text-[11px] font-medium uppercase tracking-wide text-slate-400">
                        Total Paid
                      </p>
                      <p className="text-xl font-extrabold text-slate-900 dark:text-white">
                        ₹
                        {Number(booking.total_price).toLocaleString('en-IN', {
                          minimumFractionDigits: 2,
                        })}
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      {isConfirmed && (
                        <button
                          type="button"
                          onClick={() => openPrintableTicketPass(booking)}
                          className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs font-semibold text-indigo-700 transition hover:bg-indigo-100 dark:border-indigo-800 dark:bg-indigo-950/60 dark:text-indigo-300 dark:hover:bg-indigo-900/60"
                        >
                          <QrCode className="h-3.5 w-3.5" />
                          Download Pass
                        </button>
                      )}

                      {booking.can_cancel && (
                        <button
                          type="button"
                          disabled={cancellingId === booking.id}
                          onClick={() => handleCancel(booking)}
                          className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs font-semibold text-rose-700 transition hover:bg-rose-100 disabled:opacity-50 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-300 dark:hover:bg-rose-900/50"
                        >
                          {cancellingId === booking.id ? 'Cancelling...' : 'Cancel Booking'}
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* My Waitlist Section */}
      {waitlist.length > 0 && (
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <BellRing className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">My Waitlist</h2>
          </div>
          <div className="space-y-3">
            {waitlist.map((entry) => {
              const notified = entry.status === 'notified';
              return (
                <div
                  key={entry.id}
                  className="flex flex-col justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:flex-row sm:items-center"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${
                          notified
                            ? 'bg-emerald-50 text-emerald-700 ring-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:ring-emerald-800'
                            : 'bg-amber-50 text-amber-700 ring-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:ring-amber-800'
                        }`}
                      >
                        {notified
                          ? `Seats Open (${entry.seats_available} available)`
                          : `Waiting · Queue #${entry.position || 1}`}
                      </span>
                      <span className="font-mono text-xs text-slate-400">{entry.event_code}</span>
                    </div>
                    <h3 className="text-base font-bold text-slate-900 dark:text-white">
                      {entry.event_name}
                    </h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {new Date(entry.event_date_time).toLocaleString()} · {entry.event_venue}
                    </p>
                  </div>

                  {!notified && (
                    <button
                      type="button"
                      disabled={leavingEventId === entry.event_id}
                      onClick={() => handleLeaveWaitlist(entry)}
                      className="self-start rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-600 transition hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 sm:self-center"
                    >
                      {leavingEventId === entry.event_id ? 'Removing...' : 'Leave Waitlist'}
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
