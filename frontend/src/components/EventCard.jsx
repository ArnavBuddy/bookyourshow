import React from 'react';
import { BellRing, Calendar, MapPin, Tag, Users } from 'lucide-react';

const CATEGORY_STYLES = {
  concert: 'bg-violet-50 text-violet-700 ring-violet-200 dark:bg-violet-950/60 dark:text-violet-300 dark:ring-violet-800',
  conference: 'bg-sky-50 text-sky-700 ring-sky-200 dark:bg-sky-950/60 dark:text-sky-300 dark:ring-sky-800',
  sports: 'bg-emerald-50 text-emerald-700 ring-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:ring-emerald-800',
  theatre: 'bg-amber-50 text-amber-700 ring-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:ring-amber-800',
};

function formatDateTime(isoString) {
  const date = new Date(isoString);
  return date.toLocaleString(undefined, {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function EventCard({
  event,
  onBookClick,
  waitlistEntry,
  waitlistBusy,
  onJoinWaitlist,
  onLeaveWaitlist,
}) {
  const hasStarted = new Date(event.date_time) <= new Date();
  const isSoldOut = event.seats_available <= 0;
  const isWaiting = waitlistEntry?.status === 'waiting';

  const badgeStyle =
    CATEGORY_STYLES[event.category?.toLowerCase()] ||
    'bg-slate-100 text-slate-700 ring-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:ring-slate-700';

  return (
    <article className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-indigo-200 hover:shadow-md dark:border-slate-800 dark:bg-slate-900 dark:hover:border-indigo-700">
      <div>
        <div className="mb-3 flex items-center justify-between gap-2">
          <span
            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ring-1 ring-inset ${badgeStyle}`}
          >
            <Tag className="h-3 w-3" />
            {event.category}
          </span>
          <span className="font-mono text-xs font-medium text-slate-400">
            {event.event_code}
          </span>
        </div>

        <h3 className="text-lg font-bold leading-snug text-slate-900 dark:text-white">
          {event.name}
        </h3>

        <div className="mt-3 space-y-2 text-sm text-slate-600 dark:text-slate-300">
          <div className="flex items-start gap-2">
            <Calendar className="mt-0.5 h-4 w-4 shrink-0 text-indigo-500 dark:text-indigo-400" />
            <span>{formatDateTime(event.date_time)}</span>
          </div>
          <div className="flex items-start gap-2">
            <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-indigo-500 dark:text-indigo-400" />
            <span>{event.venue}</span>
          </div>
          <div className="flex items-center gap-2">
            <Users className="h-4 w-4 shrink-0 text-indigo-500 dark:text-indigo-400" />
            <span
              className={
                isSoldOut
                  ? 'font-semibold text-rose-600 dark:text-rose-400'
                  : event.seats_available <= 20
                    ? 'font-semibold text-amber-600 dark:text-amber-400'
                    : 'text-slate-600 dark:text-slate-300'
              }
            >
              {isSoldOut ? 'Sold out' : `${event.seats_available} seats available`}
            </span>
          </div>
        </div>
      </div>

      <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4 dark:border-slate-800">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-wide text-slate-400">
            Per Ticket
          </p>
          <p className="text-xl font-extrabold text-slate-900 dark:text-white">
            ₹{Number(event.ticket_price).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
          </p>
        </div>

        {hasStarted ? (
          <button
            type="button"
            disabled
            className="cursor-not-allowed rounded-xl bg-slate-100 px-4 py-2.5 text-sm font-semibold text-slate-400 dark:bg-slate-800 dark:text-slate-500"
          >
            Event Started
          </button>
        ) : isSoldOut ? (
          isWaiting ? (
            <button
              type="button"
              disabled={waitlistBusy}
              onClick={() => onLeaveWaitlist?.(event)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-amber-300 bg-amber-50 px-3.5 py-2.5 text-xs font-semibold text-amber-800 transition hover:bg-amber-100 disabled:opacity-50 dark:border-amber-700 dark:bg-amber-950/60 dark:text-amber-300 dark:hover:bg-amber-900/60"
            >
              <BellRing className="h-3.5 w-3.5" />
              {waitlistBusy ? 'Updating...' : `Waitlist #${waitlistEntry.position || 1} · Leave`}
            </button>
          ) : (
            <button
              type="button"
              disabled={waitlistBusy}
              onClick={() => onJoinWaitlist?.(event)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-3.5 py-2.5 text-sm font-semibold text-indigo-700 transition hover:bg-indigo-100 disabled:opacity-50 dark:border-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300 dark:hover:bg-indigo-900/60"
            >
              <BellRing className="h-4 w-4" />
              {waitlistBusy ? 'Joining...' : 'Join Waitlist'}
            </button>
          )
        ) : (
          <button
            type="button"
            onClick={() => onBookClick(event)}
            className="rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
          >
            Book Tickets
          </button>
        )}
      </div>
    </article>
  );
}
