import gsap from 'gsap';
import {
  ArrowLeft,
  BookOpen,
  CalendarCheck,
  ExternalLink,
  Home,
  Leaf,
  Lightbulb,
  MapPin,
  MessageCircle,
  PhoneCall,
  Send,
  Trophy,
  Users,
} from 'lucide-react';
import { FormEvent, useCallback, useEffect, useRef, useState } from 'react';
import {
  type A2uiActionPayload,
  KeystoneA2uiRenderer,
} from './KeystoneA2uiRenderer';
import { ThreeBackdrop } from './ThreeBackdrop';

interface ActiveView {
  id: string;
  userPrompt?: string;
  replyText: string;
  a2uiMessages: unknown[];
  syncedTime?: string;
  faqsCount?: number;
  isHome?: boolean;
}

const PARENT_QUICK_CHIPS = [
  { label: 'Org Chart', prompt: 'Show school org chart', icon: Users },
  { label: 'Idea Loom & Venture Lab', prompt: 'Tell me about Idea Loom and Keystone Venture Lab', icon: Lightbulb },
  { label: 'IB · IGCSE · A Levels', prompt: 'Compare IGCSE, IBDP and A Levels', icon: BookOpen },
  { label: 'Green Campus & Labs', prompt: 'Show IGBC Platinum green campus and labs', icon: Leaf },
  { label: 'FIBA & FIFA Sports', prompt: 'Tell me about Basketball and Football academies', icon: Trophy },
  { label: 'Book a Visit', prompt: 'Open admissions enquiry form', icon: CalendarCheck },
];

const KEYSTONE_LOGO =
  'https://static.wixstatic.com/media/7567e7_856ad60212f245558a17959ba9c357f4~mv2.png/v1/fit/w_192,h_192,al_c/7567e7_856ad60212f245558a17959ba9c357f4~mv2.png';

function openWhatsApp(prefillText?: string): void {
  const isMobile = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
  const base = isMobile
    ? 'https://wa.me/917337326439'
    : 'https://web.whatsapp.com/send?phone=917337326439';
  const url = prefillText
    ? `${base}${base.includes('?') ? '&' : '?'}text=${encodeURIComponent(prefillText)}`
    : base;
  window.open(url, '_blank', 'noopener,noreferrer');
}

function formatSimpleMarkdown(text: string) {
  const html = text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\n/g, '<br/>');
  return { __html: html };
}

function formatSyncTime(iso?: string): string {
  if (!iso) return '';
  try {
    return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch {
    return '';
  }
}

export default function App() {
  const [view, setView] = useState<ActiveView | null>(null);
  const [history, setHistory] = useState<ActiveView[]>([]);
  const [pendingPrompt, setPendingPrompt] = useState<string | null>(null);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const frameRef = useRef<HTMLDivElement>(null);
  const viewRowRef = useRef<HTMLDivElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const ctx = gsap.context(() => {
      gsap.fromTo(
        '.chat-frame',
        { y: 18, opacity: 0, scale: 0.985 },
        { y: 0, opacity: 1, scale: 1, duration: 0.65, ease: 'power3.out' },
      );
      gsap.fromTo(
        '.brand-logo-box',
        { rotate: -14, scale: 0.8, opacity: 0 },
        { rotate: 0, scale: 1, opacity: 1, duration: 0.55, delay: 0.12, ease: 'back.out(1.7)' },
      );
      gsap.fromTo(
        '.chip-btn',
        { y: 10, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.4, stagger: 0.045, delay: 0.22, ease: 'power2.out' },
      );
    }, frameRef);
    return () => ctx.revert();
  }, []);

  useEffect(() => {
    if (!view || !viewRowRef.current) return;
    const ctx = gsap.context(() => {
      gsap.fromTo(
        '.text-bubble',
        { y: 10, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.36, ease: 'power2.out' },
      );
      gsap.fromTo(
        '.active-step-pill',
        { x: 14, opacity: 0, scale: 0.92 },
        { x: 0, opacity: 1, scale: 1, duration: 0.36, ease: 'back.out(1.4)' },
      );
    }, viewRowRef);
    return () => ctx.revert();
  }, [view]);

  const resetScrollTop = useCallback(() => {
    requestAnimationFrame(() => {
      if (scrollRef.current) {
        scrollRef.current.scrollTo({ top: 0, behavior: 'smooth' });
      }
    });
  }, []);

  const sendRequest = useCallback(
    async (
      payload: { message?: string; action?: A2uiActionPayload },
      userDisplay?: string,
      opts?: { resetHistory?: boolean },
    ) => {
      setPendingPrompt(userDisplay || null);
      setLoading(true);
      try {
        const res = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        const isHome = Boolean(
          opts?.resetHistory ||
            payload.message === 'welcome' ||
            payload.action?.name === 'show_home',
        );
        const nextView: ActiveView = {
          id: `v_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
          userPrompt: userDisplay,
          replyText: data.reply_text || '',
          a2uiMessages: data.a2ui_messages || [],
          syncedTime: formatSyncTime(data.sync_stats?.synced_at),
          faqsCount: data.sync_stats?.faqs_count,
          isHome,
        };
        setView((prev) => {
          if (isHome) {
            setHistory([]);
          } else if (prev) {
            setHistory((h) => [...h.slice(-14), prev]);
          }
          return nextView;
        });
        resetScrollTop();
      } catch {
        setView({
          id: `err_${Date.now()}`,
          userPrompt: userDisplay,
          replyText:
            'Sorry, I had trouble connecting to the Keystone Knowledge Repository right now. Please try again or call Admissions at **+91 73063 04444**.',
          a2uiMessages: [],
        });
      } finally {
        setPendingPrompt(null);
        setLoading(false);
        requestAnimationFrame(() => inputRef.current?.focus());
      }
    },
    [resetScrollTop],
  );

  useEffect(() => {
    void sendRequest({ message: 'welcome' }, undefined, { resetHistory: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleBack = useCallback(() => {
    if (loading || history.length === 0) return;
    const prevView = history[history.length - 1];
    setHistory((h) => h.slice(0, -1));
    setView(prevView);
    resetScrollTop();
  }, [history, loading, resetScrollTop]);

  const handleHome = useCallback(() => {
    if (loading) return;
    void sendRequest({ message: 'welcome' }, undefined, { resetHistory: true });
  }, [loading, sendRequest]);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading) return;
    setInput('');
    void sendRequest({ message: text }, text);
  };

  const handleA2uiAction = useCallback(
    (action: A2uiActionPayload) => {
      const ctx = (action.context || {}) as Record<string, unknown>;
      let label: string | undefined;
      let resetHistory = false;

      if (action.name === 'ask_leader') {
        const q = String(ctx.query || ctx.name || '').trim();
        if (q) {
          void sendRequest({ message: q }, String(ctx.name || q));
        }
        return;
      }

      if (action.name === 'show_home' || action.name === 'show_overview') {
        label = undefined;
        resetHistory = true;
      } else if (action.name === 'show_about') {
        label = 'About Keystone & Philosophy';
      } else if (action.name === 'show_programs') {
        label = 'K–12 Learning Stages';
      } else if (action.name === 'select_program') {
        const map: Record<string, string> = {
          early_years: 'Early Years (KEYP · Atelier)',
          primary: 'Primary (KPYP · Gr 1–5)',
          middle: 'Middle School (KMYP · Gr 6–8)',
          kipp: 'High School (KIPP · Gr 9–12)',
        };
        label = map[String(ctx.stage || '').toLowerCase()] || String(ctx.stage || 'Learning Stage');
      } else if (action.name === 'select_curriculum') {
        const map: Record<string, string> = {
          cambridge: 'Cambridge IGCSE',
          ibdp: 'IB Diploma Programme (IBDP)',
          alevels: 'Cambridge AS & A Levels',
        };
        label = map[String(ctx.curriculum || '').toLowerCase()] || String(ctx.curriculum || 'Curriculum');
      } else if (action.name === 'show_curricula') {
        label = 'Cambridge IGCSE · IBDP · A Levels';
      } else if (action.name === 'show_idealoom') {
        label = 'Idea Loom · Venture Lab · Becoming';
      } else if (action.name === 'show_campus_life') {
        label = 'IGBC Platinum Green Campus & Labs';
      } else if (action.name === 'show_sports') {
        label = 'FIBA Basketball & FIFA Football Academies';
      } else if (action.name === 'show_videos') {
        label = 'Parent Voices & Campus Films';
      } else if (action.name === 'show_leadership') {
        label = 'Founders & School Org Chart';
      } else if (action.name === 'show_faculty') {
        label = 'Educators & PD Center';
      } else if (action.name === 'show_news') {
        label = 'Student Innovations & Stories';
      } else if (action.name === 'show_faqs') {
        label = ctx.topic ? `FAQs · ${ctx.topic}` : 'Official FAQs';
      } else if (action.name === 'show_contacts') {
        label = 'Contacts, Maps & Documents';
      } else if (action.name === 'start_enquiry') {
        label = 'Book a Keystone Experience';
      } else if (action.name === 'confirm_enquiry') {
        label = `Enquiry Registered · ${ctx.studentName || ctx.parentName || 'Student'}`;
      }
      void sendRequest({ action }, label, { resetHistory });
    },
    [sendRequest],
  );

  return (
    <div className="page-backdrop" ref={frameRef}>
      <ThreeBackdrop />
      <div className="chat-frame">
        <header className="topbar">
          <div className="brand-group">
            <div className="brand-logo-box">
              <img className="brand-logo" src={KEYSTONE_LOGO} alt="Keystone International School" />
            </div>
            <div>
              <h1 className="brand-title">Keystone International School</h1>
              <p className="brand-status">
                <span className="online-dot" />
                Admissions &amp; Parent Concierge · Idea Loom · Cambridge · IBDP
              </p>
            </div>
          </div>

          <div className="topbar-actions">
            <a
              className="emergency-pill"
              href="tel:+917306304444"
              title="Call Admissions: +91 73063 04444"
            >
              <PhoneCall size={12} />
              <span>+91 73063 04444</span>
            </a>

            <button
              type="button"
              className="whatsapp-hdr-btn"
              onClick={() =>
                openWhatsApp('Hello Keystone International School Admissions Team, I would like to book a Keystone Experience.')
              }
              title="Web WhatsApp: +91 73373 26439"
            >
              <MessageCircle size={12} />
              <span>WhatsApp</span>
            </button>

            <span className="topbar-sep" aria-hidden="true" />

            <button
              type="button"
              className="nav-right-btn"
              disabled={loading || history.length === 0}
              onClick={handleBack}
              title="Go Back to Previous Screen"
            >
              <ArrowLeft size={12} />
              <span>Back</span>
            </button>

            <button
              type="button"
              className="nav-right-btn nav-home-btn"
              disabled={loading}
              onClick={handleHome}
              title="Return to Home Overview"
            >
              <Home size={12} />
              <span>Home</span>
            </button>
          </div>
        </header>

        <div className="messages-scroll" ref={scrollRef}>
          {loading ? (
            <div className="chat-row assistant">
              <div className="assistant-avatar">
                <img src={KEYSTONE_LOGO} alt="Keystone" />
              </div>
              <div className="bubble-col">
                <div className="typing-bubble">
                  <span className="dot-pulse">
                    <span />
                    <span />
                    <span />
                  </span>
                  <span>
                    {pendingPrompt
                      ? `Loading "${pendingPrompt}" from Keystone Knowledge Repo…`
                      : 'Loading verified details from keystoneeducation.in…'}
                  </span>
                </div>
              </div>
            </div>
          ) : (
            view && (
              <div key={view.id} ref={viewRowRef} className="chat-row assistant">
                <div className="assistant-avatar">
                  <img src={KEYSTONE_LOGO} alt="Keystone" />
                </div>
                <div className="bubble-col">
                  <div className="active-header-bar">
                    {view.replyText && (
                      <div
                        className="text-bubble"
                        style={{ flex: 1 }}
                        dangerouslySetInnerHTML={formatSimpleMarkdown(view.replyText)}
                      />
                    )}
                    {view.userPrompt && (
                      <span className="active-step-pill">{view.userPrompt}</span>
                    )}
                  </div>
                  {view.a2uiMessages.length > 0 && (
                    <KeystoneA2uiRenderer
                      messages={view.a2uiMessages}
                      onAction={handleA2uiAction}
                    />
                  )}
                </div>
              </div>
            )
          )}
        </div>

        <div className="composer-area">
          <div className="composer-inner">
            <div className="quick-chips">
              {PARENT_QUICK_CHIPS.map((q) => {
                const IconComp = q.icon;
                return (
                  <button
                    key={q.label}
                    type="button"
                    className="chip-btn"
                    disabled={loading}
                    onClick={() => void sendRequest({ message: q.prompt }, q.prompt)}
                  >
                    <IconComp size={12} />
                    {q.label}
                  </button>
                );
              })}
            </div>

            <form className="input-form" onSubmit={handleSubmit}>
              <input
                ref={inputRef}
                id="keystone-chat-input"
                name="message"
                aria-label="Ask Keystone International School Concierge"
                type="text"
                className="chat-input"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about Keystone (Idea Loom, KIPP, IBDP, Reggio, Basketball, Founders)…"
                autoComplete="off"
              />
              <button className="send-btn" type="submit" disabled={loading || !input.trim()}>
                <Send size={14} />
                <span>Send</span>
              </button>
            </form>

            <div className="helper-footer">
              <span className="footer-contact-line">
                Call:{' '}
                <a href="tel:+917306304444" className="main-site-link">
                  +91 73063 04444
                </a>{' '}
                · Web WhatsApp:{' '}
                <button
                  type="button"
                  className="inline-wa-link"
                  onClick={() => openWhatsApp('Hello Keystone Admissions Team!')}
                >
                  +91 73373 26439
                </button>{' '}
                · Email:{' '}
                <a href="mailto:admissions@keystoneeducation.in" className="main-site-link">
                  admissions@keystoneeducation.in
                </a>
              </span>
              <span className="footer-right-links">
                <a
                  href="https://goo.gl/maps/k1iFKjiT9SjotPMv5"
                  target="_blank"
                  rel="noreferrer"
                  className="main-site-link"
                >
                  <MapPin size={11} /> Financial District Map
                </a>
                <a
                  href="https://www.keystoneeducation.in/about"
                  target="_blank"
                  rel="noreferrer"
                  className="main-site-link"
                >
                  keystoneeducation.in <ExternalLink size={11} />
                </a>
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
