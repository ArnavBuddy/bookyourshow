import React, { useCallback, useEffect, useState } from 'react';
import { CalendarX2, Radio } from 'lucide-react';
import { api } from '../api/client';
import BookingModal from '../components/BookingModal';
import EventCard from '../components/EventCard';
import SearchFilterBar from '../components/SearchFilterBar';

const EMPTY_FILTERS = {
  name: '',
  venue: '',
  category: '',
  start_date: '',
  end_date: '',
  min_price: '',
  max_price: '',
};

export default function EventsPage({ onNotify }) {
  const [events, setEvents] = useState([]);
  const [waitlistByEvent, setWaitlistByEvent] = useState({});
  const [waitlistBusyId, setWaitlistBusyId] = useState(null);
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [liveConnected, setLiveConnected] = useState(false);

  const loadWaitlist = useCallback(async () => {
    try {
      const entries = await api.getMyWaitlist();
      const map = {};
      entries.forEach((entry) => {
        if (entry.status === 'waiting') {
          map[entry.event_id] = entry;
        }
      });
      setWaitlistByEvent(map);
    } catch {
      // Ignore transient waitlist lookup failures
    }
  }, []);

  const loadEvents = useCallback(async (activeFilters = EMPTY_FILTERS) => {
    setLoading(true);
    setError('');
    try {
      const hasFilters = Object.values(activeFilters).some((v) => v !== '');
      const data = hasFilters
        ? await api.searchEvents(activeFilters)
        : await api.listEvents(false);
      setEvents(data);
    } catch (err) {
      setError(err.message || 'Could not load upcoming events.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadEvents();
    loadWaitlist();
  }, [loadEvents, loadWaitlist]);

  // Real-time seat availability subscription via Server-Sent Events (SSE)
  useEffect(() => {
    if (typeof window === 'undefined' || !window.EventSource) {
      return undefined;
    }
    const source = new EventSource(api.getEventsStreamUrl());

    const handleConnected = () => setLiveConnected(true);
    const handleSeatUpdate = (evt) => {
      try {
        const update = JSON.parse(evt.data);
        setEvents((prev) =>
          prev.map((ev) =>
            ev.id === update.event_id
              ? { ...ev, seats_available: update.seats_available }
              : ev
          )
        );
        if (update.action === 'waitlist_notified') {
          loadWaitlist();
        }
      } catch {
        // Ignore malformed payloads
      }
    };

    source.addEventListener('connected', handleConnected);
    source.addEventListener('seat_update', handleSeatUpdate);
    source.onerror = () => setLiveConnected(false);

    return () => {
      source.removeEventListener('connected', handleConnected);
      source.removeEventListener('seat_update', handleSeatUpdate);
      source.close();
    };
  }, [loadWaitlist]);

  const handleReset = () => {
    setFilters(EMPTY_FILTERS);
    loadEvents(EMPTY_FILTERS);
  };

  const handleBooked = (booking) => {
    setSelectedEvent(null);
    onNotify(
      `Booked ${booking.tickets} ticket(s) for "${booking.event_name}" — Total ₹${Number(
        booking.total_price
      ).toLocaleString('en-IN', { minimumFractionDigits: 2 })}`
    );
    loadEvents(filters);
  };

  const handleJoinWaitlist = async (ev) => {
    setWaitlistBusyId(ev.id);
    setError('');
    try {
      const entry = await api.joinWaitlist(ev.id);
      setWaitlistByEvent((prev) => ({ ...prev, [ev.id]: entry }));
      onNotify(
        `Joined waitlist for "${ev.name}" (Queue #${entry.position}). We'll alert you as soon as seats open up.`
      );
    } catch (err) {
      setError(err.message || 'Could not join waitlist.');
    } finally {
      setWaitlistBusyId(null);
    }
  };

  const handleLeaveWaitlist = async (ev) => {
    setWaitlistBusyId(ev.id);
    setError('');
    try {
      await api.leaveWaitlist(ev.id);
      setWaitlistByEvent((prev) => {
        const next = { ...prev };
        delete next[ev.id];
        return next;
      });
      onNotify(`Removed from waitlist for "${ev.name}".`);
    } catch (err) {
      setError(err.message || 'Could not leave waitlist.');
    } finally {
      setWaitlistBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Upcoming Events
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Explore live concerts, conferences, sports, and theatre shows ready to book or join waitlists.
          </p>
        </div>
        <div className="flex items-center gap-3">
          {liveConnected && (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300">
              <Radio className="h-3 w-3 animate-pulse" />
              Live Seats
            </span>
          )}
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            {events.length} event{events.length === 1 ? '' : 's'} shown
          </span>
        </div>
      </div>

      <SearchFilterBar
        filters={filters}
        onChange={setFilters}
        onSearch={() => loadEvents(filters)}
        onReset={handleReset}
      />

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300">
          {error}
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div
              key={i}
              className="h-64 animate-pulse rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
            />
          ))}
        </div>
      ) : events.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center dark:border-slate-700 dark:bg-slate-900">
          <CalendarX2 className="h-10 w-10 text-slate-300 dark:text-slate-600" />
          <h3 className="mt-3 text-base font-semibold text-slate-800 dark:text-slate-200">
            No matching events found
          </h3>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Try adjusting or resetting your search filters.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
          {events.map((ev) => (
            <EventCard
              key={ev.id}
              event={ev}
              onBookClick={setSelectedEvent}
              waitlistEntry={waitlistByEvent[ev.id]}
              waitlistBusy={waitlistBusyId === ev.id}
              onJoinWaitlist={handleJoinWaitlist}
              onLeaveWaitlist={handleLeaveWaitlist}
            />
          ))}
        </div>
      )}

      <BookingModal
        event={selectedEvent}
        onClose={() => setSelectedEvent(null)}
        onBooked={handleBooked}
      />
    </div>
  );
}
