import React from 'react';
import { Calendar, MapPin, Tag, Users } from 'lucide-react';

const CATEGORY_STYLES = {
  concert: 'bg-violet-50 text-violet-700 ring-violet-200',
  conference: 'bg-sky-50 text-sky-700 ring-sky-200',
  sports: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  theatre: 'bg-amber-50 text-amber-700 ring-amber-200',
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

export default function EventCard({ event, onBookClick }) {
  const hasStarted = new Date(event.date_time) <= new Date();
  const isSoldOut = event.seats_available <= 0;
  const disabled = hasStarted || isSoldOut;

  const badgeStyle =
    CATEGORY_STYLES[event.category?.toLowerCase()] ||
    'bg-slate-100 text-slate-700 ring-slate-200';

  return (
    <article className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-indigo-200 hover:shadow-md">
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

        <h3 className="text-lg font-bold leading-snug text-slate-900">{event.name}</h3>

        <div className="mt-3 space-y-2 text-sm text-slate-600">
          <div className="flex items-start gap-2">
            <Calendar className="mt-0.5 h-4 w-4 shrink-0 text-indigo-500" />
            <span>{formatDateTime(event.date_time)}</span>
          </div>
          <div className="flex items-start gap-2">
            <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-indigo-500" />
            <span>{event.venue}</span>
          </div>
          <div className="flex items-center gap-2">
            <Users className="h-4 w-4 shrink-0 text-indigo-500" />
            <span
              className={
                isSoldOut
                  ? 'font-semibold text-rose-600'
                  : event.seats_available <= 20
                    ? 'font-semibold text-amber-600'
                    : 'text-slate-600'
              }
            >
              {isSoldOut ? 'Sold out' : `${event.seats_available} seats available`}
            </span>
          </div>
        </div>
      </div>

      <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-wide text-slate-400">
            Per Ticket
          </p>
          <p className="text-xl font-extrabold text-slate-900">
            ₹{Number(event.ticket_price).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
          </p>
        </div>

        <button
          type="button"
          disabled={disabled}
          onClick={() => onBookClick(event)}
          className={`rounded-xl px-4 py-2.5 text-sm font-semibold transition ${
            disabled
              ? 'cursor-not-allowed bg-slate-100 text-slate-400'
              : 'bg-indigo-600 text-white shadow-sm hover:bg-indigo-700'
          }`}
        >
          {hasStarted ? 'Event Started' : isSoldOut ? 'Sold Out' : 'Book Tickets'}
        </button>
      </div>
    </article>
  );
}
