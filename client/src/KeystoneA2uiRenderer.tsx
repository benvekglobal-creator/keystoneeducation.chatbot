/**
 * Bespoke international school React renderer for the A2UI v1.0 wire protocol
 * styled for Keystone International School, Hyderabad (#9d0a28 Crimson, IGBC Eco-Green & Idea Loom Amber).
 */

import gsap from 'gsap';
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Award,
  BookOpen,
  Building2,
  Calendar,
  CalendarCheck,
  Check,
  CheckCircle2,
  ChevronRight,
  ExternalLink,
  FileText,
  Film,
  Globe,
  GraduationCap,
  HelpCircle,
  Leaf,
  Lightbulb,
  Mail,
  MapPin,
  MessageCircle,
  Newspaper,
  Phone,
  Play,
  ShieldCheck,
  Sparkles,
  Trophy,
  User,
  Users,
} from 'lucide-react';
import React, { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react';

function openExternalUrl(rawUrl: string): void {
  if (rawUrl.startsWith('mailto:') || rawUrl.startsWith('tel:')) {
    window.location.href = rawUrl;
    return;
  }
  let targetUrl = rawUrl;
  if (rawUrl.includes('web.whatsapp.com/send')) {
    const isMobile = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
    if (isMobile) {
      targetUrl = rawUrl.replace('https://web.whatsapp.com/send?phone=', 'https://wa.me/').replace('&text=', '?text=');
    }
  }
  window.open(targetUrl, '_blank', 'noopener,noreferrer');
}

export interface A2uiActionPayload {
  name: string;
  surfaceId?: string;
  sourceComponentId?: string;
  context?: Record<string, unknown>;
}

interface A2uiComponentDef {
  id: string;
  component: string;
  [key: string]: unknown;
}

interface A2uiSurfaceState {
  surfaceId: string;
  components: Map<string, A2uiComponentDef>;
  rootId: string;
  initialDataModel: Record<string, unknown>;
}

function getByPath(obj: Record<string, unknown>, path: string): unknown {
  const parts = path.replace(/^\/+/, '').split('/').filter(Boolean);
  let cur: unknown = obj;
  for (const part of parts) {
    if (cur && typeof cur === 'object' && part in (cur as Record<string, unknown>)) {
      cur = (cur as Record<string, unknown>)[part];
    } else {
      return undefined;
    }
  }
  return cur;
}

function setByPath(
  obj: Record<string, unknown>,
  path: string,
  value: unknown,
): Record<string, unknown> {
  const parts = path.replace(/^\/+/, '').split('/').filter(Boolean);
  if (parts.length === 0) return obj;
  const clone = structuredClone(obj);
  let cur: Record<string, unknown> = clone;
  for (let i = 0; i < parts.length - 1; i++) {
    const key = parts[i];
    if (!cur[key] || typeof cur[key] !== 'object') {
      cur[key] = {};
    }
    cur = cur[key] as Record<string, unknown>;
  }
  cur[parts[parts.length - 1]] = value;
  return clone;
}

function resolveDynamicValue(val: unknown, dataModel: Record<string, unknown>): unknown {
  if (val && typeof val === 'object' && !Array.isArray(val)) {
    const rec = val as Record<string, unknown>;
    if (typeof rec['@path'] === 'string') return getByPath(dataModel, rec['@path']);
    if (typeof rec.path === 'string') return getByPath(dataModel, rec.path);
  }
  return val;
}

function getBindingPath(val: unknown): string | null {
  if (val && typeof val === 'object' && !Array.isArray(val)) {
    const rec = val as Record<string, unknown>;
    if (typeof rec['@path'] === 'string') return rec['@path'];
    if (typeof rec.path === 'string') return rec.path;
  }
  return null;
}

function parseSurfaces(messages: unknown[]): A2uiSurfaceState[] {
  const map = new Map<string, A2uiSurfaceState>();
  for (const raw of messages) {
    if (!raw || typeof raw !== 'object') continue;
    const msg = raw as Record<string, unknown>;
    if (msg.createSurface && typeof msg.createSurface === 'object') {
      const cs = msg.createSurface as Record<string, unknown>;
      const surfaceId = String(cs.surfaceId || 'main');
      const comps = new Map<string, A2uiComponentDef>();
      const list = Array.isArray(cs.components) ? (cs.components as A2uiComponentDef[]) : [];
      for (const c of list) {
        if (c && c.id) comps.set(c.id, c);
      }
      const rootId = comps.has('root') ? 'root' : list[list.length - 1]?.id || 'root';
      map.set(surfaceId, {
        surfaceId,
        components: comps,
        rootId,
        initialDataModel:
          cs.dataModel && typeof cs.dataModel === 'object'
            ? (cs.dataModel as Record<string, unknown>)
            : {},
      });
    } else if (msg.updateComponents && typeof msg.updateComponents === 'object') {
      const uc = msg.updateComponents as Record<string, unknown>;
      const surfaceId = String(uc.surfaceId || 'main');
      const existing = map.get(surfaceId) || {
        surfaceId,
        components: new Map<string, A2uiComponentDef>(),
        rootId: 'root',
        initialDataModel: {},
      };
      const list = Array.isArray(uc.components) ? (uc.components as A2uiComponentDef[]) : [];
      for (const c of list) {
        if (c && c.id) existing.components.set(c.id, c);
      }
      if (existing.components.has('root')) existing.rootId = 'root';
      map.set(surfaceId, existing);
    }
  }
  return Array.from(map.values());
}

function renderInlineMarkdown(text: string): React.ReactNode {
  const lines = text.split('\n');
  return lines.map((line, li) => {
    const parts: React.ReactNode[] = [];
    const regex = /\*\*(.+?)\*\*|\*(.+?)\*|`([^`]+)`/g;
    let last = 0;
    let match: RegExpExecArray | null;
    let idx = 0;
    while ((match = regex.exec(line)) !== null) {
      if (match.index > last) parts.push(line.slice(last, match.index));
      if (match[1]) parts.push(<strong key={`b_${li}_${idx++}`}>{match[1]}</strong>);
      else if (match[2]) parts.push(<em key={`i_${li}_${idx++}`}>{match[2]}</em>);
      else if (match[3]) parts.push(<code key={`c_${li}_${idx++}`}>{match[3]}</code>);
      last = regex.lastIndex;
    }
    if (last < line.length) parts.push(line.slice(last));
    return (
      <React.Fragment key={`l_${li}`}>
        {parts}
        {li < lines.length - 1 && <br />}
      </React.Fragment>
    );
  });
}

function getCategoryVisual(label: string): { icon: React.ReactNode; theme: string } {
  const l = label.toLowerCase();
  if (l.includes('early') || l.includes('reggio') || l.includes('atelier'))
    return { icon: <Sparkles size={20} />, theme: 'cat-rose' };
  if (l.includes('primary') || l.includes('kpyp'))
    return { icon: <BookOpen size={20} />, theme: 'cat-sky' };
  if (l.includes('middle') || l.includes('kmyp'))
    return { icon: <GraduationCap size={20} />, theme: 'cat-violet' };
  if (l.includes('kipp') || l.includes('high') || l.includes('ib'))
    return { icon: <Globe size={20} />, theme: 'cat-amber' };
  if (l.includes('idea loom') || l.includes('venture'))
    return { icon: <Lightbulb size={20} />, theme: 'cat-amber' };
  if (l.includes('green') || l.includes('campus') || l.includes('eco'))
    return { icon: <Leaf size={20} />, theme: 'cat-emerald' };
  if (l.includes('sport') || l.includes('basketball') || l.includes('football'))
    return { icon: <Trophy size={20} />, theme: 'cat-teal' };
  if (l.includes('video')) return { icon: <Film size={20} />, theme: 'cat-rose' };
  if (l.includes('safety')) return { icon: <ShieldCheck size={20} />, theme: 'cat-emerald' };
  return { icon: <CalendarCheck size={20} />, theme: 'cat-rose' };
}

function pickButtonIcon(label: string) {
  const l = label.toLowerCase();
  if (l.startsWith('←')) return <ArrowLeft size={14} />;
  if (l.includes('whatsapp')) return <MessageCircle size={14} />;
  if (l.includes('email')) return <Mail size={14} />;
  if (l.includes('call')) return <Phone size={14} />;
  if (l.includes('map')) return <MapPin size={14} />;
  if (l.includes('video') || l.includes('watch') || l.includes('film')) return <Film size={14} />;
  if (l.includes('submit') || l.includes('confirm')) return <CheckCircle2 size={15} />;
  if (l.includes('apply') || l.includes('enquir') || l.includes('book') || l.includes('form'))
    return <CalendarCheck size={15} />;
  if (l.includes('faq')) return <HelpCircle size={15} />;
  if (l.includes('sport') || l.includes('academy')) return <Trophy size={15} />;
  if (l.includes('idea loom') || l.includes('venture')) return <Lightbulb size={15} />;
  if (l.includes('curricul') || l.includes('explore') || l.includes('learning') || l.includes('stage'))
    return <BookOpen size={15} />;
  if (l.includes('leader') || l.includes('org') || l.includes('founder') || l.includes('partner'))
    return <Users size={15} />;
  if (l.includes('stor') || l.includes('news')) return <Newspaper size={15} />;
  if (l.includes('doc')) return <FileText size={15} />;
  if (l.includes('↗')) return <ExternalLink size={14} />;
  return null;
}

function pickOptionIcon(_label: string, groupLabel: string) {
  const g = groupLabel.toLowerCase();
  if (g.includes('program') || g.includes('pathway')) return <GraduationCap size={13} />;
  if (g.includes('year')) return <Calendar size={13} />;
  return null;
}

function pickPhotoCardPill(title: string): string {
  const t = title.toLowerCase();
  if (t.includes('about')) return 'Est. 2016 · CIS & NEASC';
  if (t.includes('k–12') || t.includes('learning')) return 'Nursery – Grade 12';
  if (t.includes('idea loom') || t.includes('venture')) return '1st PBL in Hyderabad';
  if (t.includes('green') || t.includes('campus')) return 'IGBC Platinum Campus';
  if (t.includes('sport')) return 'FIBA & FIFA Academies';
  return 'Admissions Open';
}

interface OverviewCardData {
  id: string;
  imageUrl: string;
  title: string;
  subtitle: string;
  badge: string;
  ctaLabel: string;
  action?: Record<string, unknown>;
  buttonId: string;
}

function extractOverviewCard(
  cardNode: A2uiComponentDef,
  comps: Map<string, A2uiComponentDef>,
  dataModel: Record<string, unknown>,
): OverviewCardData | null {
  if (cardNode.component !== 'Card' || typeof cardNode.child !== 'string') return null;
  const col = comps.get(cardNode.child);
  if (!col || col.component !== 'Column' || !Array.isArray(col.children)) return null;

  let imageUrl = '';
  let title = '';
  let subtitle = '';
  let badge = '';
  let ctaLabel = '';
  let action: Record<string, unknown> | undefined;
  let buttonId = '';

  for (const cid of col.children as string[]) {
    const child = comps.get(cid);
    if (!child) continue;
    if (child.component === 'Image' && child.variant === 'mediumFeature') {
      imageUrl = String(resolveDynamicValue(child.url, dataModel) || '');
    } else if (child.component === 'Text') {
      const txt = String(resolveDynamicValue(child.text, dataModel) || '');
      if (txt.startsWith('#### ')) title = txt.slice(5);
      else if (txt.startsWith('🟢 ')) badge = txt.slice(2).trim();
      else if (!subtitle) subtitle = txt;
    } else if (child.component === 'Button') {
      const act = child.action as Record<string, unknown> | undefined;
      const ev = act?.event as Record<string, unknown> | undefined;
      if (
        ev?.name &&
        [
          'show_about',
          'show_programs',
          'show_idealoom',
          'show_campus_life',
          'show_sports',
          'start_enquiry',
        ].includes(String(ev.name))
      ) {
        action = act;
        buttonId = child.id;
        const btnTextNode = typeof child.child === 'string' ? comps.get(child.child) : undefined;
        ctaLabel = btnTextNode
          ? String(resolveDynamicValue(btnTextNode.text, dataModel) || 'Explore')
          : 'Explore';
      }
    }
  }

  if (imageUrl && title && action) {
    return { id: cardNode.id, imageUrl, title, subtitle, badge, ctaLabel, action, buttonId };
  }
  return null;
}

interface OrgChartMember {
  name: string;
  role: string;
  dept: string;
  photo: string;
  note: string;
  query: string;
}

interface OrgChartTier {
  id: string;
  level: number;
  category: string;
  title: string;
  subtitle: string;
  accent: string;
  members: OrgChartMember[];
}

const ORG_FILTERS = [
  { id: 'all', label: 'Full Org Chart' },
  { id: 'founders', label: 'Founders & Executive' },
  { id: 'academics', label: 'Wing Heads' },
  { id: 'innovation', label: 'Innovation & PD' },
  { id: 'sports', label: 'Sports Academies' },
  { id: 'admin', label: 'Partners & Admissions' },
];

const SchoolOrgChart = memo(function SchoolOrgChart({
  rawJson,
  onSelectMember,
}: {
  rawJson: string;
  onSelectMember: (member: OrgChartMember) => void;
}) {
  const parsed = useMemo(() => {
    try {
      const obj = JSON.parse(rawJson) as { focus?: string; tiers?: OrgChartTier[] };
      return { focus: obj.focus || 'all', tiers: Array.isArray(obj.tiers) ? obj.tiers : [] };
    } catch {
      return { focus: 'all', tiers: [] as OrgChartTier[] };
    }
  }, [rawJson]);

  const [activeFilter, setActiveFilter] = useState<string>(parsed.focus || 'all');
  const [brokenPhotos, setBrokenPhotos] = useState<Record<string, boolean>>({});

  const visibleTiers = useMemo(() => {
    if (activeFilter === 'all') return parsed.tiers;
    return parsed.tiers.filter((t) => t.category === activeFilter);
  }, [parsed.tiers, activeFilter]);

  if (parsed.tiers.length === 0) return null;

  return (
    <div className="gd-org-wrap">
      <div className="gd-org-filters" role="tablist" aria-label="Filter Keystone Org Chart">
        {ORG_FILTERS.map((f) => (
          <button
            key={f.id}
            type="button"
            role="tab"
            aria-selected={activeFilter === f.id}
            className={`gd-org-filter-btn ${activeFilter === f.id ? 'active' : ''}`}
            onClick={() => setActiveFilter(f.id)}
          >
            {f.label}
          </button>
        ))}
      </div>

      <div className="gd-org-tree">
        {visibleTiers.map((tier, tIdx) => {
          const isSingleHero = tier.members.length === 1;
          const isTwoCol = tier.members.length === 2;
          return (
            <div key={tier.id} className="gd-org-tier-block">
              {tIdx > 0 && (
                <div className="gd-org-connector" aria-hidden="true">
                  <span className="gd-org-stem" />
                  <span className="gd-org-dot" />
                </div>
              )}

              <div className={`gd-org-tier-header gd-accent-${tier.accent}`}>
                <span className="gd-org-level-pill">Tier {tier.level}</span>
                <div className="gd-org-tier-titles">
                  <div className="gd-org-tier-title">{tier.title}</div>
                  <div className="gd-org-tier-sub">{tier.subtitle}</div>
                </div>
              </div>

              <div
                className={`gd-org-grid ${isSingleHero ? 'gd-org-grid-hero' : isTwoCol ? 'gd-org-grid-2' : ''}`}
              >
                {tier.members.map((m) => {
                  const key = `${tier.id}_${m.name}`;
                  return (
                    <button
                      key={key}
                      type="button"
                      className={`gd-org-node gd-node-${tier.accent}`}
                      onClick={() => onSelectMember(m)}
                      title={`Tap to ask about ${m.name}`}
                    >
                      <div className="gd-org-node-top">
                        <div className="gd-org-avatar">
                          {m.photo && !brokenPhotos[key] ? (
                            <img
                              src={m.photo}
                              alt={m.name}
                              onError={() => setBrokenPhotos((p) => ({ ...p, [key]: true }))}
                            />
                          ) : (
                            <User size={22} />
                          )}
                        </div>
                        <div className="gd-org-info">
                          <div className="gd-org-name">{m.name}</div>
                          <div className="gd-org-role">{m.role}</div>
                          <div className="gd-org-dept">{m.dept}</div>
                        </div>
                      </div>
                      {m.note && <div className="gd-org-note">{m.note}</div>}
                    </button>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
});

const YouTubeCardEmbed = memo(function YouTubeCardEmbed({ videoId }: { videoId: string }) {
  const [playing, setPlaying] = useState(false);
  const thumbUrl = `https://img.youtube.com/vi/${videoId}/hqdefault.jpg`;

  if (playing) {
    return (
      <div className="gd-video-wrap">
        <iframe
          src={`https://www.youtube.com/embed/${videoId}?autoplay=1&rel=0`}
          title="Keystone International School Video"
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
          allowFullScreen
        />
      </div>
    );
  }

  return (
    <button
      type="button"
      className="gd-video-wrap gd-video-poster"
      onClick={() => setPlaying(true)}
      aria-label="Play Keystone Video"
    >
      <img src={thumbUrl} alt="Keystone International School Video Thumbnail" />
      <span className="gd-video-scrim" />
      <span className="gd-play-circle">
        <Play size={20} fill="#ffffff" />
      </span>
      <span className="gd-video-badge">Play Video</span>
    </button>
  );
});

interface SurfaceViewProps {
  surface: A2uiSurfaceState;
  onAction: (action: A2uiActionPayload) => void;
}

const SurfaceView = memo(function SurfaceView({ surface, onAction }: SurfaceViewProps) {
  const surfaceRef = useRef<HTMLDivElement>(null);
  const [dataModel, setDataModel] = useState<Record<string, unknown>>(
    () => structuredClone(surface.initialDataModel),
  );
  const [brokenImages, setBrokenImages] = useState<Record<string, boolean>>({});
  const [formError, setFormError] = useState<string>('');

  useEffect(() => {
    const el = surfaceRef.current;
    if (!el) return;
    const prefersReduced =
      typeof window !== 'undefined' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReduced) return;

    const ctx = gsap.context(() => {
      const locCards = el.querySelectorAll('.ph-location-card');
      if (locCards.length > 0) {
        gsap.fromTo(
          locCards,
          { y: 26, opacity: 0, scale: 0.93, rotateX: 8, transformPerspective: 900 },
          {
            y: 0,
            opacity: 1,
            scale: 1,
            rotateX: 0,
            duration: 0.58,
            stagger: 0.065,
            ease: 'power3.out',
            clearProps: 'transform',
          },
        );
      }

      const catTiles = el.querySelectorAll('.ph-category-tile');
      if (catTiles.length > 0) {
        gsap.fromTo(
          catTiles,
          { y: 16, opacity: 0, scale: 0.95 },
          {
            y: 0,
            opacity: 1,
            scale: 1,
            duration: 0.46,
            stagger: 0.055,
            ease: 'back.out(1.35)',
            clearProps: 'transform',
          },
        );
      }

      const cards = el.querySelectorAll('.ph-card');
      if (cards.length > 0) {
        gsap.fromTo(
          cards,
          { y: 20, opacity: 0, scale: 0.97 },
          {
            y: 0,
            opacity: 1,
            scale: 1,
            duration: 0.5,
            stagger: 0.07,
            ease: 'power3.out',
            clearProps: 'transform',
          },
        );
      }
    }, el);

    const tiltTargets = Array.from(
      el.querySelectorAll<HTMLElement>('.ph-location-card, .ph-cards-grid-3 .ph-card'),
    );
    const cleanups: Array<() => void> = [];

    for (const card of tiltTargets) {
      const innerImg = card.querySelector<HTMLElement>('.ph-location-img-wrap img, .gd-feature-photo img');

      const onMove = (e: MouseEvent) => {
        const rect = card.getBoundingClientRect();
        const relX = (e.clientX - rect.left) / rect.width - 0.5;
        const relY = (e.clientY - rect.top) / rect.height - 0.5;
        gsap.to(card, {
          rotateY: relX * 8,
          rotateX: -relY * 7,
          y: -4,
          transformPerspective: 900,
          duration: 0.32,
          ease: 'power2.out',
          overwrite: 'auto',
        });
        if (innerImg) {
          gsap.to(innerImg, {
            x: relX * -10,
            y: relY * -7,
            scale: 1.075,
            duration: 0.38,
            ease: 'power2.out',
            overwrite: 'auto',
          });
        }
      };

      const onLeave = () => {
        gsap.to(card, {
          rotateY: 0,
          rotateX: 0,
          y: 0,
          duration: 0.65,
          ease: 'elastic.out(1, 0.58)',
          overwrite: 'auto',
        });
        if (innerImg) {
          gsap.to(innerImg, {
            x: 0,
            y: 0,
            scale: 1,
            duration: 0.5,
            ease: 'power3.out',
            overwrite: 'auto',
          });
        }
      };

      card.addEventListener('mousemove', onMove);
      card.addEventListener('mouseleave', onLeave);
      cleanups.push(() => {
        card.removeEventListener('mousemove', onMove);
        card.removeEventListener('mouseleave', onLeave);
      });
    }

    return () => {
      cleanups.forEach((fn) => fn());
      ctx.revert();
    };
  }, [surface.surfaceId]);

  const updatePath = useCallback((path: string, value: unknown) => {
    setFormError('');
    setDataModel((prev) => setByPath(prev, path, value));
  }, []);

  const triggerAction = useCallback(
    (actionObj: Record<string, unknown> | undefined, sourceComponentId: string) => {
      if (!actionObj) return;
      const fnCall = (actionObj.functionCall || actionObj.function_call) as
        | Record<string, unknown>
        | undefined;
      if (fnCall) {
        const callName = String(fnCall.call || '');
        const args = (fnCall.args || {}) as Record<string, unknown>;
        const url = String(args.url || fnCall.url || '');
        if ((callName === 'openUrl' || url) && url) {
          openExternalUrl(url);
          return;
        }
      }
      const ev = actionObj.event as Record<string, unknown> | undefined;
      if (ev && typeof ev.name === 'string') {
        const rawCtx = (ev.context || {}) as Record<string, unknown>;
        const resolvedCtx: Record<string, unknown> = {};
        for (const [k, v] of Object.entries(rawCtx)) {
          resolvedCtx[k] = resolveDynamicValue(v, dataModel);
        }

        if (ev.name === 'confirm_enquiry') {
          const pname = String(resolvedCtx.parentName || '').trim();
          const sname = String(resolvedCtx.studentName || '').trim();
          const email = String(resolvedCtx.email || '').trim();
          const phoneRaw = String(resolvedCtx.mobile || '').trim();
          const digits = phoneRaw.replace(/\D/g, '');
          if (pname.length < 2) {
            setFormError('Please enter PARENT NAME to submit.');
            return;
          }
          if (sname.length < 2) {
            setFormError("Please enter CHILD'S NAME to submit.");
            return;
          }
          if (digits.length < 10) {
            setFormError('Please enter a valid 10-digit MOBILE NUMBER.');
            return;
          }
          if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
            setFormError('Please enter a valid EMAIL address.');
            return;
          }
          setFormError('');
        }

        onAction({
          name: ev.name,
          surfaceId: surface.surfaceId,
          sourceComponentId,
          context: resolvedCtx,
        });
      }
    },
    [dataModel, onAction, surface.surfaceId],
  );

  const renderNode = (id: string, index = 0): React.ReactNode => {
    const node = surface.components.get(id);
    if (!node) return null;

    switch (node.component) {
      case 'Column': {
        const children = Array.isArray(node.children) ? (node.children as string[]) : [];

        const overviewCards = children
          .map((cid) => {
            const child = surface.components.get(cid);
            return child ? extractOverviewCard(child, surface.components, dataModel) : null;
          })
          .filter((x): x is OverviewCardData => x !== null);

        if (overviewCards.length >= 2 && overviewCards.length === children.length) {
          return (
            <div key={id} className="ph-location-grid">
              {overviewCards.map((card, idx) => (
                <button
                  key={card.id}
                  type="button"
                  className="ph-location-card"
                  style={{ animationDelay: `${idx * 55}ms` }}
                  onClick={() => triggerAction(card.action, card.buttonId)}
                >
                  <div className="ph-location-img-wrap">
                    {!brokenImages[card.id] ? (
                      <img
                        src={card.imageUrl}
                        alt={card.title}
                        onError={() => setBrokenImages((p) => ({ ...p, [card.id]: true }))}
                      />
                    ) : (
                      <div className="ph-location-img-fallback">
                        <GraduationCap size={28} />
                      </div>
                    )}
                    <div className="ph-location-scrim" />
                    <span className="ph-location-live-pill">
                      <span className="ph-pulse-dot" />
                      {pickPhotoCardPill(card.title)}
                    </span>
                    <div className="ph-location-img-title">
                      <Sparkles size={11} />
                      <span>{card.title}</span>
                    </div>
                  </div>
                  <div className="ph-location-body">
                    <div className="ph-location-footer">
                      <span className="ph-location-meta">{card.badge || card.subtitle}</span>
                      <span className="ph-location-cta">
                        <ArrowRight size={11} />
                      </span>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          );
        }

        const cardChildren = children.filter((cid) => surface.components.get(cid)?.component === 'Card');
        const nonCardChildren = children.filter((cid) => surface.components.get(cid)?.component !== 'Card');
        if (cardChildren.length >= 2) {
          const gridClass = cardChildren.length === 2 ? 'ph-cards-grid-2' : 'ph-cards-grid-3';
          return (
            <div key={id} className="ph-column">
              <div className={gridClass}>
                {cardChildren.map((cid, i) => renderNode(cid, i))}
              </div>
              {nonCardChildren.map((cid, i) => renderNode(cid, i))}
            </div>
          );
        }

        const renderedChildren: React.ReactNode[] = [];
        let i = 0;
        while (i < children.length) {
          const cur = surface.components.get(children[i]);
          const next = i + 1 < children.length ? surface.components.get(children[i + 1]) : undefined;
          const isFormInput = (c?: A2uiComponentDef) =>
            c && (c.component === 'TextField' || c.component === 'DateTimeInput' || (c.component === 'ChoicePicker' && String(c.displayStyle || c.display_style || '') === 'dropdown'));
          if (isFormInput(cur) && isFormInput(next)) {
            renderedChildren.push(
              <div key={`pair_${children[i]}`} className="ph-form-grid-2">
                {renderNode(children[i], i)}
                {renderNode(children[i + 1], i + 1)}
              </div>,
            );
            i += 2;
          } else {
            renderedChildren.push(renderNode(children[i], i));
            i += 1;
          }
        }

        return (
          <div key={id} className="ph-column">
            {renderedChildren}
          </div>
        );
      }

      case 'Card': {
        const childId = typeof node.child === 'string' ? node.child : '';
        return (
          <div
            key={id}
            className="ph-card"
            style={{ animationDelay: `${Math.min(index, 5) * 55}ms` }}
          >
            {childId ? renderNode(childId) : null}
          </div>
        );
      }

      case 'Row': {
        const children = Array.isArray(node.children) ? (node.children as string[]) : [];

        const categoryItems = children
          .map((cid) => {
            const btn = surface.components.get(cid);
            if (!btn || btn.component !== 'Button') return null;
            const txtNode = typeof btn.child === 'string' ? surface.components.get(btn.child) : undefined;
            const raw = txtNode ? String(resolveDynamicValue(txtNode.text, dataModel) || '') : '';
            if (!raw.includes(' | ')) return null;
            const parts = raw.split(' | ').map((s) => s.trim());
            return {
              id: btn.id,
              label: parts[0] || '',
              badge: parts[1] || '',
              logoUrl: parts[2] || '',
              action: btn.action as Record<string, unknown>,
            };
          })
          .filter(
            (x): x is { id: string; label: string; badge: string; logoUrl: string; action: Record<string, unknown> } =>
              x !== null,
          );

        if (categoryItems.length >= 2 && categoryItems.length === children.length) {
          return (
            <div key={id} className="ph-category-grid">
              {categoryItems.map((cat, idx) => {
                const visual = getCategoryVisual(cat.label);
                return (
                  <button
                    key={cat.id}
                    type="button"
                    className="ph-category-tile"
                    style={{ animationDelay: `${idx * 45}ms` }}
                    onClick={() => triggerAction(cat.action, cat.id)}
                  >
                    {cat.logoUrl && !brokenImages[cat.id] ? (
                      <div className="ph-cat-logo-box">
                        <img
                          src={cat.logoUrl}
                          alt={cat.label}
                          onError={() => setBrokenImages((p) => ({ ...p, [cat.id]: true }))}
                        />
                      </div>
                    ) : (
                      <div className={`ph-cat-icon ${visual.theme}`}>{visual.icon}</div>
                    )}
                    <div className="ph-cat-text">
                      <div className="ph-cat-title">{cat.label}</div>
                      <div className="ph-cat-sub">{cat.badge}</div>
                    </div>
                    <ChevronRight size={16} className="ph-cat-arrow" />
                  </button>
                );
              })}
            </div>
          );
        }

        if (
          children.length === 2 &&
          children.every((cid) => surface.components.get(cid)?.component === 'ChoicePicker')
        ) {
          return (
            <div key={id} className="ph-form-grid-2">
              {renderNode(children[0], 0)}
              {renderNode(children[1], 1)}
            </div>
          );
        }

        const align = String(node.align || 'center');
        return (
          <div key={id} className={`ph-row ph-align-${align}`}>
            {children.map((cid, i) => renderNode(cid, i))}
          </div>
        );
      }

      case 'Divider':
        return <hr key={id} className="ph-divider" />;

      case 'Image': {
        const url = String(resolveDynamicValue(node.url, dataModel) || '');
        const desc = String(resolveDynamicValue(node.description, dataModel) || '');
        const variant = String(node.variant || 'mediumFeature');
        const fit = String(node.fit || 'cover');

        if (variant === 'avatar') {
          if (brokenImages[id] || !url) {
            return (
              <div key={id} className="ph-avatar-fallback" aria-label={desc}>
                <Award size={20} />
              </div>
            );
          }
          const isLogo = fit === 'contain';
          return (
            <div
              key={id}
              className={`ph-avatar-frame ${isLogo ? 'ph-avatar-logo' : ''}`}
              tabIndex={0}
              aria-label={desc}
            >
              <img
                className="ph-avatar-thumb"
                style={{ objectFit: isLogo ? 'contain' : 'cover' }}
                src={url}
                alt={desc}
                onError={() => setBrokenImages((p) => ({ ...p, [id]: true }))}
              />
              {!isLogo && (
                <div className="ph-avatar-zoom-pop" aria-hidden="true">
                  <img src={url} alt={desc} />
                  {desc && <div className="ph-avatar-zoom-name">{desc}</div>}
                </div>
              )}
            </div>
          );
        }

        if (variant === 'largeFeature' || variant === 'feature') {
          if (brokenImages[id] || !url) return null;
          return (
            <div key={id} className="gd-feature-photo">
              <img
                src={url}
                alt={desc}
                onError={() => setBrokenImages((p) => ({ ...p, [id]: true }))}
              />
            </div>
          );
        }

        return (
          <div key={id} className="ph-branch-thumb">
            {!brokenImages[id] && url ? (
              <img
                src={url}
                alt={desc}
                onError={() => setBrokenImages((p) => ({ ...p, [id]: true }))}
              />
            ) : (
              <div className="ph-branch-thumb-fallback">
                <Building2 size={24} />
              </div>
            )}
          </div>
        );
      }

      case 'Text': {
        const rawText = String(resolveDynamicValue(node.text, dataModel) || '');
        const variant = String(node.variant || 'body');

        if (rawText.startsWith('VIDEO::')) {
          const ytId = rawText.slice(7).trim();
          return <YouTubeCardEmbed key={id} videoId={ytId} />;
        }

        if (rawText.startsWith('ORGCHART::')) {
          const orgJson = rawText.slice(10).trim();
          return (
            <SchoolOrgChart
              key={id}
              rawJson={orgJson}
              onSelectMember={(member) =>
                onAction({
                  name: 'ask_leader',
                  surfaceId: surface.surfaceId,
                  sourceComponentId: id,
                  context: { query: member.query, name: member.name },
                })
              }
            />
          );
        }

        if (rawText.startsWith('### ')) {
          const heading = rawText.slice(4);
          const isConfirmed =
            heading.includes('Registered') || heading.includes('Confirmed') || heading.startsWith('✓');
          return (
            <h3 key={id} className={`ph-h3 ${isConfirmed ? 'ph-h3-success' : ''}`}>
              {renderInlineMarkdown(heading.replace(/^✓\s*/, ''))}
            </h3>
          );
        }
        if (rawText.startsWith('#### ')) {
          return (
            <h4 key={id} className="ph-h4">
              {renderInlineMarkdown(rawText.slice(5))}
            </h4>
          );
        }
        if (rawText.startsWith('🟢 ')) {
          return (
            <div key={id} className="ph-avail-row">
              <span className="ph-avail-pill">
                <span className="ph-pulse-dot" />
                {rawText.slice(2).trim()}
              </span>
            </div>
          );
        }
        return (
          <p key={id} className={variant === 'caption' ? 'ph-caption' : 'ph-body'}>
            {renderInlineMarkdown(rawText)}
          </p>
        );
      }

      case 'Button': {
        const childId = typeof node.child === 'string' ? node.child : '';
        const childNode = childId ? surface.components.get(childId) : undefined;
        const label =
          childNode && childNode.component === 'Text'
            ? String(resolveDynamicValue(childNode.text, dataModel) || '')
            : '';

        const rawVariant = String(node.variant || 'default');
        const variant = label.toLowerCase().includes('whatsapp') ? 'whatsapp' : rawVariant;
        const icon = pickButtonIcon(label);
        const cleanLabel = label.replace(/^←\s*/, '').replace(/\s*↗$/, '');

        return (
          <button
            key={id}
            type="button"
            className={`ph-btn ph-btn-${variant}`}
            onClick={() => triggerAction(node.action as Record<string, unknown>, id)}
          >
            {icon}
            <span>{cleanLabel}</span>
          </button>
        );
      }

      case 'ChoicePicker': {
        const label = String(resolveDynamicValue(node.label, dataModel) || '');
        const options = Array.isArray(node.options)
          ? (node.options as Array<{ label: unknown; value: string }>)
          : [];
        const path = getBindingPath(node.value);
        const displayStyle = String(node.displayStyle || node.display_style || 'chips');
        const currentRaw = resolveDynamicValue(node.value, dataModel);
        const selectedValues: string[] = Array.isArray(currentRaw)
          ? currentRaw.map(String)
          : currentRaw
            ? [String(currentRaw)]
            : [];

        if (displayStyle === 'dropdown' || options.length > 6) {
          const fieldId = `${surface.surfaceId}_${id}`;
          return (
            <div key={id} className="ph-field">
              {label && (
                <label className="ph-field-label" htmlFor={fieldId}>
                  {label}
                </label>
              )}
              <div className="ph-input-wrap">
                <GraduationCap size={15} className="ph-input-icon" />
                <select
                  id={fieldId}
                  name={fieldId}
                  className="ph-input ph-select"
                  value={selectedValues[0] || (options[0]?.value ?? '')}
                  onChange={(e) => {
                    if (path) updatePath(path, [e.target.value]);
                  }}
                >
                  {options.map((opt) => {
                    const optLabel = String(resolveDynamicValue(opt.label, dataModel) || opt.value);
                    return (
                      <option key={opt.value} value={opt.value}>
                        {optLabel}
                      </option>
                    );
                  })}
                </select>
              </div>
            </div>
          );
        }

        return (
          <div key={id} className="ph-field">
            {label && <label className="ph-field-label">{label}</label>}
            <div className="ph-chip-group">
              {options.map((opt) => {
                const optLabel = String(resolveDynamicValue(opt.label, dataModel) || opt.value);
                const active = selectedValues.includes(opt.value);
                const optIcon = pickOptionIcon(optLabel, label);
                return (
                  <button
                    key={opt.value}
                    type="button"
                    className={`ph-choice-chip ${active ? 'active' : ''}`}
                    onClick={() => {
                      if (path) updatePath(path, [opt.value]);
                    }}
                  >
                    {active ? <Check size={13} /> : optIcon}
                    <span>{optLabel}</span>
                  </button>
                );
              })}
            </div>
          </div>
        );
      }

      case 'DateTimeInput': {
        const label = String(resolveDynamicValue(node.label, dataModel) || '');
        const path = getBindingPath(node.value);
        const val = String(resolveDynamicValue(node.value, dataModel) || '');
        const min = node.min ? String(node.min) : undefined;
        const fieldId = `${surface.surfaceId}_${id}`;
        return (
          <div key={id} className="ph-field">
            {label && (
              <label className="ph-field-label" htmlFor={fieldId}>
                {label}
              </label>
            )}
            <div className="ph-input-wrap">
              <Calendar size={16} className="ph-input-icon" />
              <input
                id={fieldId}
                name={fieldId}
                type="date"
                className="ph-input"
                value={val}
                min={min}
                onChange={(e) => {
                  if (path) updatePath(path, e.target.value);
                }}
              />
            </div>
          </div>
        );
      }

      case 'TextField': {
        const label = String(resolveDynamicValue(node.label, dataModel) || '');
        const placeholder = String(resolveDynamicValue(node.placeholder, dataModel) || '');
        const path = getBindingPath(node.value);
        const val = String(resolveDynamicValue(node.value, dataModel) || '');
        const lowerLabel = label.toLowerCase();
        const isPhone = lowerLabel.includes('mobile') || lowerLabel.includes('phone');
        const isEmail = lowerLabel.includes('email');
        const isStudent = lowerLabel.includes('student') || lowerLabel.includes('child');
        const isNotes = lowerLabel.includes('message') || lowerLabel.includes('question');
        const inputType = isPhone ? 'tel' : isEmail ? 'email' : 'text';
        const fieldId = `${surface.surfaceId}_${id}`;

        return (
          <div key={id} className="ph-field">
            {label && (
              <label className="ph-field-label" htmlFor={fieldId}>
                {label}
              </label>
            )}
            <div className="ph-input-wrap">
              {isPhone ? (
                <Phone size={15} className="ph-input-icon" />
              ) : isEmail ? (
                <Mail size={15} className="ph-input-icon" />
              ) : isStudent ? (
                <GraduationCap size={15} className="ph-input-icon" />
              ) : isNotes ? (
                <FileText size={15} className="ph-input-icon" />
              ) : (
                <User size={15} className="ph-input-icon" />
              )}
              <input
                id={fieldId}
                name={fieldId}
                type={inputType}
                className="ph-input"
                value={val}
                placeholder={placeholder}
                onChange={(e) => {
                  if (path) updatePath(path, e.target.value);
                }}
              />
            </div>
          </div>
        );
      }

      default:
        return null;
    }
  };

  return (
    <div ref={surfaceRef} className="ph-surface">
      {renderNode(surface.rootId)}
      {formError && (
        <div className="ph-form-error" role="alert">
          <AlertCircle size={15} />
          <span>{formError}</span>
        </div>
      )}
    </div>
  );
});

export interface A2uiSurfaceRendererProps {
  messages: unknown[];
  onAction: (action: A2uiActionPayload) => void;
}

export const KeystoneA2uiRenderer = memo(function KeystoneA2uiRenderer({
  messages,
  onAction,
}: A2uiSurfaceRendererProps) {
  const surfaces = useMemo(() => parseSurfaces(messages), [messages]);
  if (surfaces.length === 0) return null;

  return (
    <div className="ph-surface-stack">
      {surfaces.map((s) => (
        <SurfaceView key={s.surfaceId} surface={s} onAction={onAction} />
      ))}
    </div>
  );
});
