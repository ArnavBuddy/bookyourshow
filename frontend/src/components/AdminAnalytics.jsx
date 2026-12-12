import React from 'react';
import {
  Activity,
  BarChart3,
  CheckCircle2,
  IndianRupee,
  PieChart,
  Ticket,
  TrendingUp,
  Users,
  XCircle,
} from 'lucide-react';

const CATEGORY_COLORS = {
  concert: { stroke: '#6366f1', dot: 'bg-indigo-500' },
  conference: { stroke: '#0ea5e9', dot: 'bg-sky-500' },
  sports: { stroke: '#10b981', dot: 'bg-emerald-500' },
  theatre: { stroke: '#f59e0b', dot: 'bg-amber-500' },
};

function formatINR(amount) {
  return `₹${Number(amount || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })}`;
}

export default function AdminAnalytics({ stats, loading }) {
  if (loading || !stats) {
    return (
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {[1, 2, 3, 4].map((i) => (
          <div
            key={i}
            className="h-48 animate-pulse rounded-2xl border border-slate-200 bg-white"
          />
        ))}
      </div>
    );
  }

  const { summary, revenue_by_event, category_breakdown, recent_bookings } = stats;
  const totalCapacity = summary.total_tickets_sold + summary.total_seats_available;
  const overallOccupancy =
    totalCapacity > 0 ? ((summary.total_tickets_sold / totalCapacity) * 100).toFixed(1) : '0.0';

  const maxRevenue = Math.max(...revenue_by_event.map((e) => e.revenue), 1);

  // SVG Donut chart geometry (radius = 44, circumference ≈ 276.46)
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const totalCatEvents = category_breakdown.reduce((acc, c) => acc + c.event_count, 0) || 1;
  let cumulativeOffset = 0;

  return (
    <div className="space-y-6">
      {/* Top KPI Cards */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold text-slate-500">Total Revenue</p>
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
              <IndianRupee className="h-4 w-4" />
            </span>
          </div>
          <p className="mt-2 text-2xl font-extrabold text-slate-900">
            {formatINR(summary.total_revenue)}
          </p>
          <p className="mt-1 text-xs text-slate-400">
            From {summary.confirmed_bookings} confirmed booking
            {summary.confirmed_bookings === 1 ? '' : 's'}
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold text-slate-500">Tickets Sold</p>
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
              <Ticket className="h-4 w-4" />
            </span>
          </div>
          <p className="mt-2 text-2xl font-extrabold text-emerald-600">
            {summary.total_tickets_sold.toLocaleString('en-IN')}
          </p>
          <p className="mt-1 text-xs text-slate-400">
            {summary.cancelled_bookings} cancelled · {summary.total_seats_available} seats open
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold text-slate-500">Seat Occupancy</p>
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-sky-50 text-sky-600">
              <TrendingUp className="h-4 w-4" />
            </span>
          </div>
          <p className="mt-2 text-2xl font-extrabold text-sky-600">{overallOccupancy}%</p>
          <p className="mt-1 text-xs text-slate-400">
            Across {totalCapacity.toLocaleString('en-IN')} total seat capacity
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold text-slate-500">Active Events</p>
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-50 text-amber-600">
              <Users className="h-4 w-4" />
            </span>
          </div>
          <p className="mt-2 text-2xl font-extrabold text-slate-900">
            {summary.upcoming_events}{' '}
            <span className="text-sm font-medium text-slate-400">/ {summary.total_events}</span>
          </p>
          <p className="mt-1 text-xs text-rose-600 font-medium">
            {summary.sold_out_events} sold out
          </p>
        </div>
      </div>

      {/* Charts Row 1: Revenue by Event + Seat Occupancy */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Revenue Bar Chart */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-indigo-600" />
              <h2 className="text-sm font-bold text-slate-900">Sales &amp; Revenue by Event</h2>
            </div>
            <span className="text-xs text-slate-400">Confirmed sales</span>
          </div>

          {revenue_by_event.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-400">No event sales data yet.</p>
          ) : (
            <div className="space-y-3.5">
              {revenue_by_event.slice(0, 6).map((item) => {
                const widthPct = Math.max(
                  item.revenue > 0 ? 6 : 2,
                  Math.round((item.revenue / maxRevenue) * 100)
                );
                return (
                  <div key={item.event_id}>
                    <div className="mb-1 flex items-center justify-between gap-2 text-xs">
                      <span className="truncate font-semibold text-slate-800">
                        {item.event_name}
                      </span>
                      <span className="shrink-0 font-bold text-slate-900">
                        {formatINR(item.revenue)}
                      </span>
                    </div>
                    <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-indigo-600 transition-all"
                        style={{ width: `${widthPct}%` }}
                      />
                    </div>
                    <div className="mt-0.5 flex justify-between text-[11px] text-slate-400">
                      <span className="font-mono">{item.event_code}</span>
                      <span>
                        {item.tickets_sold} ticket{item.tickets_sold === 1 ? '' : 's'} sold
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>

        {/* Seat Occupancy Chart */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-emerald-600" />
              <h2 className="text-sm font-bold text-slate-900">Seat Occupancy per Event</h2>
            </div>
            <span className="text-xs text-slate-400">Booked vs. Available</span>
          </div>

          {revenue_by_event.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-400">No events to track yet.</p>
          ) : (
            <div className="space-y-3.5">
              {revenue_by_event.slice(0, 6).map((item) => {
                const occ = item.occupancy_pct;
                const barColor =
                  occ >= 85 ? 'bg-rose-500' : occ >= 50 ? 'bg-amber-500' : 'bg-emerald-500';
                return (
                  <div key={item.event_id}>
                    <div className="mb-1 flex items-center justify-between gap-2 text-xs">
                      <span className="truncate font-semibold text-slate-800">
                        {item.event_name}
                      </span>
                      <span className="shrink-0 font-bold text-slate-700">{occ}%</span>
                    </div>
                    <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={`h-full rounded-full transition-all ${barColor}`}
                        style={{ width: `${Math.min(100, occ)}%` }}
                      />
                    </div>
                    <div className="mt-0.5 flex justify-between text-[11px] text-slate-400">
                      <span>{item.tickets_sold} booked</span>
                      <span>{item.seats_available} available</span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      </div>

      {/* Charts Row 2: Category Breakdown Donut + Recent Booking Activity */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Category Breakdown Donut */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center gap-2">
            <PieChart className="h-4 w-4 text-indigo-600" />
            <h2 className="text-sm font-bold text-slate-900">Category Breakdown</h2>
          </div>

          {category_breakdown.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-400">No categories yet.</p>
          ) : (
            <div className="flex flex-col items-center gap-6 sm:flex-row">
              <div className="relative flex h-36 w-36 shrink-0 items-center justify-center">
                <svg viewBox="0 0 110 110" className="h-36 w-36 -rotate-90">
                  <circle
                    cx="55"
                    cy="55"
                    r={radius}
                    fill="none"
                    stroke="#f1f5f9"
                    strokeWidth="14"
                  />
                  {category_breakdown.map((cat) => {
                    const fraction = cat.event_count / totalCatEvents;
                    const dashLength = fraction * circumference;
                    const dashOffset = -cumulativeOffset;
                    cumulativeOffset += dashLength;
                    const stroke =
                      CATEGORY_COLORS[cat.category?.toLowerCase()]?.stroke || '#64748b';
                    return (
                      <circle
                        key={cat.category}
                        cx="55"
                        cy="55"
                        r={radius}
                        fill="none"
                        stroke={stroke}
                        strokeWidth="14"
                        strokeDasharray={`${dashLength} ${circumference}`}
                        strokeDashoffset={dashOffset}
                      />
                    );
                  })}
                </svg>
                <div className="absolute text-center">
                  <p className="text-xl font-extrabold text-slate-900">{summary.total_events}</p>
                  <p className="text-[10px] font-semibold uppercase text-slate-400">Events</p>
                </div>
              </div>

              <div className="w-full space-y-2.5">
                {category_breakdown.map((cat) => {
                  const dot =
                    CATEGORY_COLORS[cat.category?.toLowerCase()]?.dot || 'bg-slate-400';
                  const pct = Math.round((cat.event_count / totalCatEvents) * 100);
                  return (
                    <div
                      key={cat.category}
                      className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs"
                    >
                      <div className="flex items-center gap-2">
                        <span className={`h-2.5 w-2.5 rounded-full ${dot}`} />
                        <span className="font-semibold capitalize text-slate-800">
                          {cat.category}
                        </span>
                        <span className="text-slate-400">
                          ({cat.event_count} · {pct}%)
                        </span>
                      </div>
                      <span className="font-bold text-slate-900">{formatINR(cat.revenue)}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </section>

        {/* Recent Booking Activity */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-indigo-600" />
              <h2 className="text-sm font-bold text-slate-900">Recent Booking Activity</h2>
            </div>
            <span className="text-xs text-slate-400">Latest 10</span>
          </div>

          {recent_bookings.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-400">No bookings recorded yet.</p>
          ) : (
            <div className="max-h-56 space-y-2.5 overflow-y-auto pr-1">
              {recent_bookings.map((b) => {
                const confirmed = b.status === 'confirmed';
                return (
                  <div
                    key={b.id}
                    className="flex items-center justify-between gap-3 rounded-xl border border-slate-100 bg-slate-50/70 px-3.5 py-2.5 text-xs"
                  >
                    <div className="min-w-0">
                      <p className="truncate font-semibold text-slate-900">
                        {b.user_name}{' '}
                        <span className="font-normal text-slate-500">booked {b.tickets}×</span>{' '}
                        {b.event_name}
                      </p>
                      <p className="mt-0.5 text-[11px] text-slate-400">
                        #{b.id} · {b.event_code} · {new Date(b.booked_at).toLocaleString()}
                      </p>
                    </div>
                    <div className="flex shrink-0 flex-col items-end gap-1">
                      <span className="font-bold text-slate-900">{formatINR(b.total_price)}</span>
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                          confirmed
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-slate-200 text-slate-600'
                        }`}
                      >
                        {confirmed ? (
                          <CheckCircle2 className="h-3 w-3" />
                        ) : (
                          <XCircle className="h-3 w-3" />
                        )}
                        {b.status}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
