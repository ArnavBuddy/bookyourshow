const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');

function getAuthToken() {
  return localStorage.getItem('bookyourshow_token');
}

async function request(path, options = {}) {
  const token = getAuthToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail =
      typeof data?.detail === 'string'
        ? data.detail
        : Array.isArray(data?.detail)
          ? data.detail.map((err) => err.msg).join(', ')
          : `Request failed (${response.status})`;
    const error = new Error(detail);
    error.status = response.status;
    throw error;
  }
  return data;
}

export const api = {
  // Auth
  register: (payload) =>
    request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload) =>
    request('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => request('/api/auth/me'),

  // Events
  listEvents: (includePast = false) =>
    request(`/api/events${includePast ? '?include_past=true' : ''}`),
  searchEvents: (params = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) {
        query.set(key, String(value));
      }
    });
    const qs = query.toString();
    return request(`/api/events/search${qs ? `?${qs}` : ''}`);
  },
  getEventsStreamUrl: () => `${API_BASE}/api/events/stream`,
  createEvent: (payload) =>
    request('/api/events', { method: 'POST', body: JSON.stringify(payload) }),
  updateEvent: (eventId, payload) =>
    request(`/api/events/${eventId}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteEvent: (eventId) =>
    request(`/api/events/${eventId}`, { method: 'DELETE' }),
  addSeats: (eventId, seats) =>
    request(`/api/events/${eventId}/add-seats`, {
      method: 'POST',
      body: JSON.stringify({ seats: Number(seats) }),
    }),

  // Bookings
  bookTickets: (eventId, tickets) =>
    request(`/api/events/${eventId}/book`, {
      method: 'POST',
      body: JSON.stringify({ tickets: Number(tickets) }),
    }),
  getMyBookings: () => request('/api/bookings/me'),
  cancelBooking: (bookingId) =>
    request(`/api/bookings/${bookingId}/cancel`, { method: 'POST' }),

  // Waitlist & Notifications
  joinWaitlist: (eventId) =>
    request(`/api/events/${eventId}/waitlist`, { method: 'POST' }),
  leaveWaitlist: (eventId) =>
    request(`/api/events/${eventId}/waitlist`, { method: 'DELETE' }),
  getMyWaitlist: () => request('/api/waitlist/me'),
  getMyNotifications: () => request('/api/notifications/me'),
  markNotificationRead: (notificationId) =>
    request(`/api/notifications/${notificationId}/read`, { method: 'POST' }),

  // Chatbot
  sendChatMessage: (message) =>
    request('/api/chat', { method: 'POST', body: JSON.stringify({ message }) }),

  // Admin Analytics, Audit Logs & Export
  getAdminStats: () => request('/api/admin/stats'),
  getAuditLogs: (limit = 30) => request(`/api/admin/audit-logs?limit=${limit}`),
  downloadBookingsCsv: async () => {
    const token = getAuthToken();
    const response = await fetch(`${API_BASE}/api/admin/export/bookings.csv`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!response.ok) {
      throw new Error(`Failed to export CSV (${response.status})`);
    }
    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'bookyourshow-bookings.csv';
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};
