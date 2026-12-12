import React, { useEffect, useRef, useState } from 'react';
import { CheckCircle2, MessageCircle, Send, Sparkles, Ticket, X } from 'lucide-react';
import { api } from '../api/client';

const INITIAL_MESSAGES = [
  {
    id: 'welcome',
    sender: 'bot',
    text: 'Hi! I am your BookYourShow Assistant. Ask me anything about upcoming events, compare options for a group/budget, check your bookings, or type "Book 2 tickets for <EVENT_CODE>" to reserve seats.',
    suggested: [
      'List sport events',
      'Compare best events under 2500 for 3 friends',
      'Show my bookings',
    ],
  },
];

export default function ChatWidget({ onNotify }) {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState(INITIAL_MESSAGES);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [confirmingMsgId, setConfirmingMsgId] = useState(null);
  const [chatMode, setChatMode] = useState('local');
  const [activeModel, setActiveModel] = useState('local-engine');
  const [activeRoute, setActiveRoute] = useState('local');
  const [fallbackUsed, setFallbackUsed] = useState(false);
  const endRef = useRef(null);

  useEffect(() => {
    if (open) {
      endRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, open]);

  const sendMessage = async (textOverride) => {
    const trimmed = (textOverride ?? input).trim();
    if (!trimmed || sending) return;

    const userMsg = { id: `u-${Date.now()}`, sender: 'user', text: trimmed };
    setMessages((prev) => [...prev, userMsg]);
    if (!textOverride) setInput('');
    setSending(true);

    try {
      const res = await api.sendChatMessage(trimmed);
      setChatMode(res.mode || 'local');
      setActiveModel(res.model_used || 'local-engine');
      setActiveRoute(res.route || 'local');
      setFallbackUsed(Boolean(res.fallback_used));
      setMessages((prev) => [
        ...prev,
        {
          id: `b-${Date.now()}`,
          sender: 'bot',
          text: res.reply,
          proposal: res.booking_proposal || null,
          booked: false,
          suggested: res.suggested_prompts || [],
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `e-${Date.now()}`,
          sender: 'bot',
          text: err.message || 'Sorry, I could not reach the assistant right now.',
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  const handleConfirmProposal = async (msgId, proposal) => {
    setConfirmingMsgId(msgId);
    try {
      const booking = await api.bookTickets(proposal.event_id, proposal.tickets);
      setMessages((prev) => [
        ...prev.map((m) => (m.id === msgId ? { ...m, booked: true } : m)),
        {
          id: `c-${Date.now()}`,
          sender: 'bot',
          text: `Booking #${booking.id} confirmed! Reserved ${booking.tickets} ticket(s) for ${booking.event_name} — Total ₹${Number(
            booking.total_price
          ).toLocaleString('en-IN', { minimumFractionDigits: 2 })}.`,
          suggested: ['Show my bookings', 'Show upcoming events'],
        },
      ]);
      onNotify?.(
        `Booked ${booking.tickets} ticket(s) for "${booking.event_name}" via BookYourShow Assistant.`
      );
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          sender: 'bot',
          text: `Could not complete booking: ${err.message}`,
        },
      ]);
    } finally {
      setConfirmingMsgId(null);
    }
  };

  const renderSubtitle = () => {
    if (chatMode === 'gemini' || chatMode === 'groq') {
      const providerLabel = chatMode === 'gemini' ? 'Gemini' : 'Groq';
      const routeTag = activeRoute === 'complex' ? ' · Best Model' : '';
      const failoverTag = fallbackUsed ? ' · Failover' : '';
      return `${providerLabel} · ${activeModel}${routeTag}${failoverTag}`;
    }
    return 'Live Event & Booking Assistant';
  };

  return (
    <div className="fixed bottom-5 right-5 z-40">
      {open ? (
        <div className="flex h-[520px] w-[360px] max-w-[calc(100vw-2.5rem)] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-slate-700 dark:bg-slate-900">
          {/* Header */}
          <div className="flex items-center justify-between bg-indigo-600 px-4 py-3 text-white">
            <div className="flex items-center gap-2 min-w-0">
              <Sparkles className="h-4 w-4 shrink-0 text-indigo-200" />
              <div className="min-w-0">
                <p className="text-sm font-bold leading-tight">BookYourShow Assistant</p>
                <p className="truncate text-[10px] text-indigo-200" title={renderSubtitle()}>
                  {renderSubtitle()}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close chat"
              className="rounded-lg p-1 text-indigo-100 hover:bg-indigo-500/60 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {/* Messages */}
          <div className="flex-1 space-y-3 overflow-y-auto p-4">
            {messages.map((msg) => {
              const isUser = msg.sender === 'user';
              return (
                <div key={msg.id} className={`flex flex-col ${isUser ? 'items-end' : 'items-start'}`}>
                  <div
                    className={`max-w-[85%] whitespace-pre-line rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                      isUser
                        ? 'bg-indigo-600 text-white'
                        : 'bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-100'
                    }`}
                  >
                    {msg.text}
                  </div>

                  {/* Guided Booking Confirmation Card */}
                  {msg.proposal && (
                    <div className="mt-2 w-[88%] rounded-xl border border-indigo-200 bg-indigo-50/70 p-3 text-xs dark:border-indigo-800 dark:bg-indigo-950/50">
                      <div className="flex items-center gap-1.5 font-bold text-indigo-900 dark:text-indigo-200">
                        <Ticket className="h-3.5 w-3.5" />
                        <span>{msg.proposal.event_name}</span>
                      </div>
                      <p className="mt-1 text-[11px] text-slate-600 dark:text-slate-300">
                        {msg.proposal.event_code} · {msg.proposal.tickets} ticket(s) · ₹
                        {Number(msg.proposal.total_price).toLocaleString('en-IN', {
                          minimumFractionDigits: 2,
                        })}
                      </p>
                      {msg.booked ? (
                        <div className="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700 dark:text-emerald-400">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Confirmed
                        </div>
                      ) : (
                        <button
                          type="button"
                          disabled={confirmingMsgId === msg.id}
                          onClick={() => handleConfirmProposal(msg.id, msg.proposal)}
                          className="mt-2.5 w-full rounded-lg bg-indigo-600 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-60"
                        >
                          {confirmingMsgId === msg.id ? 'Booking...' : 'Confirm & Book Tickets'}
                        </button>
                      )}
                    </div>
                  )}

                  {/* Quick-reply chips */}
                  {!isUser && msg.suggested?.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {msg.suggested.map((prompt) => (
                        <button
                          key={prompt}
                          type="button"
                          onClick={() => sendMessage(prompt)}
                          className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-indigo-700 transition hover:border-indigo-300 hover:bg-indigo-50 dark:border-slate-700 dark:bg-slate-800 dark:text-indigo-300 dark:hover:bg-slate-700"
                        >
                          {prompt}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
            {sending && (
              <div className="text-xs italic text-slate-400">Assistant is thinking...</div>
            )}
            <div ref={endRef} />
          </div>

          {/* Input Bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="flex items-center gap-2 border-t border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about events or book tickets..."
              className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:placeholder:text-slate-400"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              aria-label="Send message"
              className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-600 text-white transition hover:bg-indigo-700 disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
            </button>
          </form>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="inline-flex items-center gap-2 rounded-full bg-indigo-600 px-4 py-3 text-sm font-semibold text-white shadow-lg transition hover:bg-indigo-700"
        >
          <MessageCircle className="h-5 w-5" />
          <span>Event Assistant</span>
        </button>
      )}
    </div>
  );
}
