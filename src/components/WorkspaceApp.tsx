'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import Link from 'next/link';
import {
  ArrowLeft,
  ArrowRight,
  Copy,
  ExternalLink,
  Eye,
  Mail,
  Plus,
  Search,
  Sparkles,
  UserCheck,
} from 'lucide-react';
import { PLANS, type OutreachItem, type UserProfile } from '@/lib/types';

type FilterKey = 'todo' | 'ready' | 'due' | 'sent' | 'replied' | 'closed' | 'all';
type MsgTab = 'email' | 'linkedin' | 'followups';

const FILTERS: [FilterKey, string][] = [
  ['todo', 'To do'],
  ['ready', 'Ready'],
  ['due', 'Due'],
  ['sent', 'Sent'],
  ['replied', 'Replied'],
  ['closed', 'Closed'],
  ['all', 'All'],
];

const GLYPH: Record<string, string> = {
  ready: '●',
  sent: '↗',
  replied: '★',
  due: '!',
  research: '◌',
  closed: '×',
};

function firstName(name: string) {
  return (name || '').split(/\s+/)[0] || '';
}

function bodyFor(item: OutreachItem, contactIdx: number): string {
  if (!contactIdx || !item.contacts[0]?.name || !item.contacts[contactIdx]?.name) {
    return item.email_body;
  }
  return item.email_body.replace(
    new RegExp(`^Hi ${firstName(item.contacts[0].name)},`),
    `Hi ${firstName(item.contacts[contactIdx].name)},`
  );
}

function noteFor(item: OutreachItem, contactIdx: number): string {
  if (!contactIdx || !item.contacts[0]?.name || !item.contacts[contactIdx]?.name) {
    return item.linkedin_note;
  }
  return item.linkedin_note.replace(
    new RegExp(`^Hi ${firstName(item.contacts[0].name)}`),
    `Hi ${firstName(item.contacts[contactIdx].name)}`
  );
}

function statusPillClasses(item: OutreachItem) {
  if (item.followup_due) return 'border-[#ff917a]/60 text-[#ff917a]';
  switch (item.status) {
    case 'ready':
      return 'border-[#7ee28c]/60 text-[#7ee28c]';
    case 'sent':
      return 'border-[#7db8ff]/60 text-[#7db8ff]';
    case 'replied':
      return 'border-[#f7c96e]/60 text-[#f7c96e]';
    default:
      return 'border-[#6c6b64]/60 text-[#9e9d95]';
  }
}

export function WorkspaceApp({
  initialMode,
  initialProfile,
  initialItems,
  availableStartupsCount,
}: {
  initialMode: 'demo' | 'live';
  initialProfile: UserProfile;
  initialItems: OutreachItem[];
  availableStartupsCount: number;
}) {
  const [profile, setProfile] = useState<UserProfile>(initialProfile);
  const [items, setItems] = useState<OutreachItem[]>(initialItems);
  const [filter, setFilter] = useState<FilterKey>('todo');
  const [view, setView] = useState<'focus' | 'table'>('focus');
  const [msgTab, setMsgTab] = useState<MsgTab>('email');
  const [query, setQuery] = useState('');
  const [selectedSlug, setSelectedSlug] = useState<string | null>(initialItems[0]?.slug || null);
  const [contactIdx, setContactIdx] = useState(0);
  const [busy, setBusy] = useState(false);
  const [drafting, setDrafting] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [upgradeBanner, setUpgradeBanner] = useState<string | null>(null);
  const [toastMsg, setToastMsg] = useState<string | null>(null);
  const [previewUrl, setPreviewUrl] = useState<{ url: string; title: string } | null>(null);

  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const searchRef = useRef<HTMLInputElement | null>(null);
  const toastTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const planSpec = PLANS[profile.plan];

  function notify(msg: string) {
    setToastMsg(msg);
    if (toastTimer.current) clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToastMsg(null), 2600);
  }

  async function copy(text: string, label: string) {
    try {
      await navigator.clipboard.writeText(text);
      notify(`Copied ${label}`);
    } catch {
      notify('Copy failed — select text manually');
    }
  }

  const matchesFilter = (c: OutreachItem, f: FilterKey) => {
    const ok =
      f === 'all' ||
      (f === 'todo'
        ? c.status === 'ready' || Boolean(c.followup_due)
        : f === 'due'
          ? Boolean(c.followup_due)
          : c.status === f);
    if (!ok) return false;
    if (!query.trim()) return true;
    const hay = [
      c.company,
      c.one_liner,
      c.stage,
      ...c.contacts.map((p) => `${p.name} ${p.title} ${p.email}`),
    ]
      .join(' ')
      .toLowerCase();
    return hay.includes(query.trim().toLowerCase());
  };

  const visible = useMemo(() => items.filter((c) => matchesFilter(c, filter)), [items, filter, query]);

  const current = useMemo(() => {
    if (!visible.length) return null;
    return visible.find((c) => c.slug === selectedSlug) || visible[0];
  }, [visible, selectedSlug]);

  const currentIdx = current ? visible.findIndex((c) => c.slug === current.slug) : -1;

  useEffect(() => {
    if (previewUrl && dialogRef.current && !dialogRef.current.open) {
      dialogRef.current.showModal();
    }
  }, [previewUrl]);

  function closePreview() {
    dialogRef.current?.close();
    setPreviewUrl(null);
  }

  function step(delta: number) {
    if (!visible.length) return;
    const next = visible[Math.max(0, Math.min(visible.length - 1, currentIdx + delta))];
    if (next) {
      setSelectedSlug(next.slug);
      setContactIdx(0);
    }
  }

  async function runAction(kind: 'SEND' | 'FOLLOWUP' | 'REPLIED' | 'CLOSE' | 'UNDO') {
    if (!current || busy) return;
    const nextCandidate = visible[currentIdx + 1]?.slug || visible[currentIdx - 1]?.slug || null;
    setBusy(true);
    try {
      const res = await fetch('/api/outreach/action', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ slug: current.slug, kind }),
      });
      const data = await res.json();
      if (!res.ok) {
        notify(data.error || 'Could not update status');
        return;
      }
      if (data.item) {
        setItems((prev) => prev.map((x) => (x.slug === data.item.slug ? data.item : x)));
      }
      if (data.applied && (kind === 'SEND' || kind === 'FOLLOWUP' || kind === 'CLOSE') && nextCandidate) {
        setSelectedSlug(nextCandidate);
        setContactIdx(0);
      }
      notify(data.applied ? `Marked ${kind.toLowerCase()}` : 'No change');
    } catch {
      notify('Network error saving status');
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveGmailDraft() {
    if (!current || !activeContact?.email || drafting) return;
    setDrafting(true);
    try {
      const res = await fetch('/api/gmail/draft', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug: current.slug,
          to: activeContact.email,
          subject: current.email_subject,
          body: emailBody,
        }),
      });
      const data = await res.json();
      if (data.upgradeRequired) {
        setUpgradeBanner(data.error);
        return;
      }
      if (!res.ok) {
        notify(data.error || 'Could not save Gmail draft');
        return;
      }
      if (data.draftId) {
        setItems((prev) => prev.map((x) => (x.slug === current.slug ? { ...x, gmail_draft_id: data.draftId } : x)));
      }
      notify(data.message || 'Saved to Gmail Drafts');
    } catch {
      notify('Network error saving Gmail draft');
    } finally {
      setDrafting(false);
    }
  }

  async function handleGenerateBatch() {
    setGenerating(true);
    setUpgradeBanner(null);
    try {
      const res = await fetch('/api/outreach/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ count: planSpec.dailyBatchLimit }),
      });
      const data = await res.json();
      if (!res.ok) {
        notify(data.error || 'Batch generation failed');
        return;
      }
      if (data.limitReached && data.reason) {
        setUpgradeBanner(data.reason);
        return;
      }
      if (Array.isArray(data.items)) {
        setItems(data.items);
      }
      if (data.profile) setProfile(data.profile);
      if (data.added?.length) {
        setFilter('todo');
        setSelectedSlug(data.added[0].slug);
        setContactIdx(0);
        notify(`Generated ${data.added.length} new tailored founder pitches`);
      } else if (data.reason) {
        notify(data.reason);
      }
    } catch {
      notify('Network error generating batch');
    } finally {
      setGenerating(false);
    }
  }

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const tag = document.activeElement?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      if (previewUrl) return;
      const k = e.key.toLowerCase();
      if (k === 'j') { e.preventDefault(); step(1); }
      else if (k === 'k') { e.preventDefault(); step(-1); }
      else if (k === 'c' && current) { e.preventDefault(); copy(bodyFor(current, contactIdx), 'email'); }
      else if (k === 'l' && current) { e.preventDefault(); copy(noteFor(current, contactIdx), 'LinkedIn note'); }
      else if (k === 's' && current?.status === 'ready') { e.preventDefault(); runAction('SEND'); }
      else if (k === '/') { e.preventDefault(); searchRef.current?.focus(); }
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  });

  const stats = useMemo(() => {
    const count = (s: string) => items.filter((c) => c.status === s).length;
    const contacted = count('sent') + count('replied') + count('closed');
    const due = items.filter((c) => c.followup_due).length;
    const todo = count('ready') + due;
    return { contacted, due, todo, replied: count('replied'), total: items.length };
  }, [items]);

  const pct = Math.min(100, (stats.contacted / (profile.campaign_goal || 100)) * 100);
  const activeContact = current?.contacts[Math.min(contactIdx, Math.max(0, (current?.contacts.length || 1) - 1))];
  const emailBody = current ? bodyFor(current, contactIdx) : '';
  const linkedinNote = current ? noteFor(current, contactIdx) : '';
  const wordCount = emailBody ? emailBody.split(/\s+/).filter(Boolean).length : 0;
  const pagePath = current ? `/u/${profile.handle}/for/${current.slug}` : '';

  return (
    <div className="min-h-dvh bg-[#0a0a09] text-[#f1f0ea]">
      {/* Top Bar */}
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[#262622] px-5 py-3.5">
        <div className="flex items-center gap-3">
          <Link href="/" className="font-serif-display text-2xl tracking-tight">jobhunter</Link>
          <span className="rounded-full border border-[#3a3a34] bg-[#161614] px-2.5 py-0.5 font-mono-code text-[11px] text-[#f7c96e]">
            {planSpec.name}
          </span>
          {initialMode === 'demo' && (
            <span className="hidden rounded-full border border-[#262622] px-2 py-0.5 font-mono-code text-[10px] text-[#9e9d95] sm:inline-block">
              Local Demo Mode
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-3 font-mono-code text-xs text-[#9e9d95]">
          <span className="inline-flex items-center gap-2.5 text-[#f1f0ea]">
            <b>{stats.contacted} / {profile.campaign_goal}</b>
            <span
              className="h-1.5 w-28 overflow-hidden rounded-full border border-[#262622] bg-[#1c1c19]"
              role="progressbar"
              aria-valuenow={stats.contacted}
              aria-valuemin={0}
              aria-valuemax={profile.campaign_goal}
              aria-label="Campaign progress"
            >
              <span
                className="block h-full bg-gradient-to-r from-[#7ee28c] via-[#7db8ff] to-[#f7c96e] transition-all"
                style={{ width: `${pct}%` }}
              />
            </span>
          </span>
          <span className="rounded-full border border-[#262622] bg-[#121210] px-2.5 py-1">
            <b className="text-[#f1f0ea]">{stats.todo}</b> to do
          </span>
          {stats.due > 0 && (
            <span className="rounded-full border border-[#ff917a]/50 bg-[#ff917a]/10 px-2.5 py-1 text-[#ff917a]">
              <b>{stats.due}</b> due
            </span>
          )}
          <span className="rounded-full border border-[#262622] bg-[#121210] px-2.5 py-1">
            <b className="text-[#f1f0ea]">{stats.replied}</b> replied
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={generating}
            onClick={handleGenerateBatch}
            className="inline-flex min-h-9 items-center gap-1.5 rounded-lg bg-[#f1f0ea] px-3.5 py-1.5 font-mono-code text-xs font-medium text-[#0a0a09] hover:bg-white disabled:opacity-60"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            {generating ? 'Matching…' : `Generate +${planSpec.dailyBatchLimit}`}
          </button>

          <Link
            href="/onboarding"
            className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#262622] bg-[#121210] px-3 py-1.5 font-mono-code text-xs text-[#d5d4cd] hover:border-[#3a3a34] hover:text-[#f1f0ea]"
          >
            <UserCheck className="h-3.5 w-3.5" aria-hidden="true" /> Proof Bank
          </Link>

          <Link
            href="/pricing"
            className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#3a3a34] bg-[#161614] px-3 py-1.5 font-mono-code text-xs text-[#f7c96e] hover:border-[#f7c96e]"
          >
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            {profile.plan === 'free' ? 'Upgrade' : 'Plan'}
          </Link>

          <div className="inline-flex rounded-lg border border-[#262622] bg-[#121210] p-0.5" role="group" aria-label="View mode">
            <button
              type="button"
              aria-pressed={view === 'focus'}
              onClick={() => setView('focus')}
              className={`rounded-md px-2.5 py-1 font-mono-code text-xs ${
                view === 'focus' ? 'bg-[#f1f0ea] font-medium text-[#0a0a09]' : 'text-[#9e9d95]'
              }`}
            >
              Queue
            </button>
            <button
              type="button"
              aria-pressed={view === 'table'}
              onClick={() => setView('table')}
              className={`rounded-md px-2.5 py-1 font-mono-code text-xs ${
                view === 'table' ? 'bg-[#f1f0ea] font-medium text-[#0a0a09]' : 'text-[#9e9d95]'
              }`}
            >
              Pipeline
            </button>
          </div>
        </div>
      </header>

      {/* Upgrade gate banner when free trial hits limit */}
      {upgradeBanner && (
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#f7c96e]/30 bg-[#f7c96e]/10 px-5 py-3">
          <p className="font-mono-code text-xs text-[#f7c96e]">{upgradeBanner}</p>
          <div className="flex items-center gap-2">
            <Link
              href="/pricing"
              className="rounded-lg bg-[#f1f0ea] px-3.5 py-1.5 font-mono-code text-xs font-medium text-[#0a0a09] hover:bg-white"
            >
              Unlock 10/day ($79/mo or $99 Sprint) →
            </Link>
            <button
              type="button"
              onClick={() => setUpgradeBanner(null)}
              className="rounded-md px-2 py-1 font-mono-code text-xs text-[#f7c96e] hover:bg-[#f7c96e]/10"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      {/* Filter Tabs + Search */}
      <section className="flex flex-wrap items-center justify-between gap-3 border-b border-[#262622] px-5">
        <div className="flex items-stretch gap-1 overflow-x-auto" role="tablist" aria-label="Status filters">
          {FILTERS.map(([key, label]) => {
            const n = items.filter((c) => matchesFilter(c, key)).length;
            const active = filter === key;
            return (
              <button
                key={key}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setFilter(key)}
                className={`relative flex min-h-11 shrink-0 items-center gap-1.5 px-3 font-mono-code text-xs transition ${
                  active ? 'text-[#f1f0ea]' : 'text-[#9e9d95] hover:text-[#f1f0ea]'
                }`}
              >
                {label}
                <span className="text-[11px] text-[#6c6b64]">{n}</span>
                {active && <span className="absolute inset-x-2 bottom-0 border-b-2 border-[#f1f0ea]" aria-hidden="true" />}
              </button>
            );
          })}
        </div>

        <div className="relative py-2">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#6c6b64]" aria-hidden="true" />
          <label htmlFor="queue-search" className="visually-hidden">Search startups</label>
          <input
            ref={searchRef}
            id="queue-search"
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search startup or founder…"
            className="w-60 rounded-lg border border-[#262622] bg-[#121210] py-1.5 pl-8 pr-3 font-mono-code text-xs text-[#f1f0ea] placeholder:text-[#6c6b64]"
          />
        </div>
      </section>

      {/* Main Content */}
      {view === 'table' ? (
        <main className="p-5">
          <div className="overflow-x-auto rounded-2xl border border-[#262622] bg-[#121210]">
            <table className="w-full min-w-[720px] border-collapse text-left">
              <caption className="visually-hidden">Full outreach pipeline</caption>
              <thead>
                <tr className="border-b border-[#262622] bg-[#161614] font-mono-code text-[11px] uppercase tracking-wider text-[#9e9d95]">
                  <th scope="col" className="px-4 py-3">Company</th>
                  <th scope="col" className="px-4 py-3">Contact</th>
                  <th scope="col" className="px-4 py-3">Email</th>
                  <th scope="col" className="px-4 py-3">Links</th>
                  <th scope="col" className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody>
                {visible.map((c) => {
                  const p = c.contacts[0];
                  return (
                    <tr
                      key={c.slug}
                      onClick={() => {
                        setSelectedSlug(c.slug);
                        setContactIdx(0);
                        setView('focus');
                      }}
                      className="cursor-pointer border-b border-[#262622] transition last:border-b-0 hover:bg-[#1a1a17]"
                    >
                      <td className="px-4 py-3.5">
                        <div className="font-medium text-[#f1f0ea]">{c.company}</div>
                        <div className="font-mono-code text-[11px] text-[#9e9d95]">{c.stage}</div>
                      </td>
                      <td className="px-4 py-3.5 text-sm">
                        <div>{p?.name || '—'}</div>
                        <div className="font-mono-code text-[11px] text-[#9e9d95]">{p?.title}</div>
                      </td>
                      <td className="px-4 py-3.5 font-mono-code text-xs">
                        {p?.email && (
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              copy(p.email, 'email');
                            }}
                            className="rounded border border-[#262622] bg-[#0a0a09] px-2 py-1 text-[#d5d4cd] hover:border-[#3a3a34]"
                          >
                            {p.email}
                          </button>
                        )}
                      </td>
                      <td className="px-4 py-3.5 font-mono-code text-xs" onClick={(e) => e.stopPropagation()}>
                        <div className="flex gap-3">
                          <Link
                            href={`/u/${profile.handle}/for/${c.slug}`}
                            target="_blank"
                            className="underline decoration-[#3a3a34] underline-offset-4 hover:decoration-[#f1f0ea]"
                          >
                            /for/{c.slug}
                          </Link>
                          {p?.linkedin && (
                            <a
                              href={p.linkedin}
                              target="_blank"
                              rel="noreferrer"
                              className="text-[#9e9d95] hover:text-[#f1f0ea]"
                            >
                              LinkedIn ↗
                            </a>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3.5">
                        <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-mono-code text-[11px] ${statusPillClasses(c)}`}>
                          <span aria-hidden="true">{c.followup_due ? GLYPH.due : GLYPH[c.status]}</span>
                          {c.followup_due ? `follow-up ${c.followup_due.n + 1} due` : c.status}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {visible.length === 0 && (
              <p className="p-10 text-center font-mono-code text-xs text-[#9e9d95]">No startups match this filter.</p>
            )}
          </div>
        </main>
      ) : (
        <main className="grid min-h-[calc(100dvh-118px)] lg:grid-cols-[330px_minmax(0,1fr)]">
          {/* Left Queue Rail */}
          <aside className="flex max-h-[320px] flex-col border-b border-[#262622] lg:sticky lg:top-0 lg:max-h-[calc(100dvh-118px)] lg:border-b-0 lg:border-r">
            <div className="flex items-center justify-between border-b border-[#262622] px-4 py-2.5 font-mono-code text-[11px] uppercase tracking-wider text-[#9e9d95]">
              <span>{FILTERS.find(([k]) => k === filter)?.[1]}</span>
              <span>{visible.length ? `${currentIdx + 1} / ${visible.length}` : `0 (${availableStartupsCount} indexed)`}</span>
            </div>
            <ul className="space-y-1.5 overflow-y-auto p-2.5" role="list">
              {visible.map((c) => {
                const p = c.contacts[0];
                const active = c.slug === current?.slug;
                return (
                  <li key={c.slug}>
                    <button
                      type="button"
                      aria-current={active ? 'true' : undefined}
                      onClick={() => {
                        setSelectedSlug(c.slug);
                        setContactIdx(0);
                      }}
                      className={`grid w-full gap-1 rounded-xl border p-3 text-left transition ${
                        active
                          ? 'border-[#3a3a34] bg-[#161614] shadow-[inset_3px_0_0_#f1f0ea]'
                          : 'border-transparent hover:border-[#262622] hover:bg-[#121210]'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-[#f1f0ea]">{c.company}</span>
                        <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono-code text-[10px] ${statusPillClasses(c)}`}>
                          <span aria-hidden="true">{c.followup_due ? GLYPH.due : GLYPH[c.status]}</span>
                          {c.followup_due ? 'due' : c.status}
                        </span>
                      </div>
                      <span className="font-mono-code text-xs text-[#d5d4cd]">
                        {p?.name}{p?.title ? ` · ${p.title}` : ''}
                      </span>
                      <span className="truncate font-mono-code text-[11px] text-[#9e9d95]">{c.stage}</span>
                    </button>
                  </li>
                );
              })}
            </ul>
            {visible.length === 0 && (
              <p className="p-6 text-center font-mono-code text-xs text-[#9e9d95]">Queue clear.</p>
            )}
          </aside>

          {/* Right Focus Stage */}
          <section className="mx-auto w-full max-w-[920px] px-5 pb-20 pt-7 sm:px-9">
            {!current ? (
              <div className="mt-8 rounded-2xl border border-dashed border-[#3a3a34] p-12 text-center">
                <h1 className="font-serif-display text-4xl">Inbox zero for today.</h1>
                <p className="mx-auto mt-3 max-w-md text-sm text-[#9e9d95]">
                  Every ready startup in this filter is handled. Click Generate to match fresh funded startups from the
                  shared index.
                </p>
                <button
                  type="button"
                  onClick={handleGenerateBatch}
                  disabled={generating}
                  className="mt-6 inline-flex items-center gap-2 rounded-xl bg-[#f1f0ea] px-5 py-2.5 font-mono-code text-xs font-medium text-[#0a0a09] hover:bg-white"
                >
                  <Plus className="h-4 w-4" /> Generate next batch (+{planSpec.dailyBatchLimit})
                </button>
              </div>
            ) : (
              <article className="space-y-6">
                {/* Company Header */}
                <div className="space-y-3 border-b border-[#262622] pb-6">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <h1 className="font-serif-display text-4xl leading-none tracking-tight sm:text-5xl">
                      {current.company}
                    </h1>
                    <div className="flex items-center gap-2">
                      <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1 font-mono-code text-[11px] ${statusPillClasses(current)}`}>
                        <span aria-hidden="true">{current.followup_due ? GLYPH.due : GLYPH[current.status]}</span>
                        {current.followup_due ? `follow-up ${current.followup_due.n + 1} due` : current.status}
                      </span>
                      <button
                        type="button"
                        disabled={currentIdx <= 0}
                        onClick={() => step(-1)}
                        aria-label="Previous startup"
                        className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#262622] text-[#d5d4cd] hover:border-[#3a3a34] disabled:opacity-40"
                      >
                        <ArrowLeft className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        disabled={currentIdx >= visible.length - 1}
                        onClick={() => step(1)}
                        aria-label="Next startup"
                        className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#262622] text-[#d5d4cd] hover:border-[#3a3a34] disabled:opacity-40"
                      >
                        <ArrowRight className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>

                  <p className="max-w-[68ch] text-[15px] leading-relaxed text-[#d5d4cd]">{current.one_liner}</p>

                  <div className="flex flex-wrap gap-2 font-mono-code text-xs text-[#9e9d95]">
                    <span className="rounded-md border border-[#262622] bg-[#121210] px-2.5 py-1">{current.stage}</span>
                    <span className="rounded-md border border-[#262622] bg-[#121210] px-2.5 py-1">{current.hq}</span>
                    {current.sent_on && (
                      <span className="rounded-md border border-[#7db8ff]/30 bg-[#7db8ff]/10 px-2.5 py-1 text-[#7db8ff]">
                        Sent {current.sent_on}
                      </span>
                    )}
                  </div>

                  {current.fit_note && (
                    <p className="rounded-lg border-l-2 border-[#3a3a34] bg-[#121210] px-3.5 py-2 font-mono-code text-xs text-[#b8b7af]">
                      {current.fit_note}
                    </p>
                  )}

                  <div className="flex flex-wrap gap-2 pt-1">
                    <button
                      type="button"
                      onClick={() => setPreviewUrl({ url: pagePath, title: `For ${current.company}` })}
                      className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#3a3a34] bg-[#161614] px-3 py-1.5 font-mono-code text-xs text-[#f1f0ea] hover:border-[#9e9d95]"
                    >
                      <Eye className="h-3.5 w-3.5" aria-hidden="true" /> Preview /for/{current.slug}
                    </button>
                    <Link
                      href={pagePath}
                      target="_blank"
                      className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#262622] px-3 py-1.5 font-mono-code text-xs text-[#d5d4cd] hover:border-[#3a3a34] hover:text-[#f1f0ea]"
                    >
                      Open pitch page <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                    </Link>
                    <a
                      href={current.website}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#262622] px-3 py-1.5 font-mono-code text-xs text-[#9e9d95] hover:border-[#3a3a34] hover:text-[#f1f0ea]"
                    >
                      Website ↗
                    </a>
                  </div>
                </div>

                {/* Founder Switcher */}
                <div>
                  <div className="mb-2.5 flex items-center justify-between font-mono-code text-[11px] uppercase tracking-widest text-[#9e9d95]">
                    <span>Recipient</span>
                    <span>{current.contacts.length} founder{current.contacts.length === 1 ? '' : 's'}</span>
                  </div>
                  <div className="grid gap-2.5 sm:grid-cols-2">
                    {current.contacts.map((person, idx) => {
                      const active = idx === contactIdx;
                      return (
                        <div
                          key={`${person.name}-${idx}`}
                          className={`rounded-xl border p-3.5 transition ${
                            active ? 'border-[#f1f0ea] bg-[#161614]' : 'border-[#262622] bg-[#121210]'
                          }`}
                        >
                          <button
                            type="button"
                            aria-pressed={active}
                            onClick={() => setContactIdx(idx)}
                            className="flex w-full items-start justify-between gap-2 text-left"
                          >
                            <span>
                              <span className="block text-sm font-semibold text-[#f1f0ea]">{person.name}</span>
                              <span className="block font-mono-code text-[11px] text-[#9e9d95]">{person.title}</span>
                            </span>
                            <span
                              className={`rounded-full border px-2 py-0.5 font-mono-code text-[10px] ${
                                person.email_confidence === 'verified'
                                  ? 'border-[#7ee28c]/50 text-[#7ee28c]'
                                  : 'border-[#f7c96e]/50 text-[#f7c96e]'
                              }`}
                            >
                              {person.email_confidence}
                            </span>
                          </button>
                          <div className="mt-2.5 flex flex-wrap items-center gap-2">
                            {person.email && (
                              <button
                                type="button"
                                onClick={() => copy(person.email, 'email address')}
                                className="rounded-md border border-[#262622] bg-[#0a0a09] px-2.5 py-1 font-mono-code text-xs text-[#d5d4cd] hover:border-[#3a3a34]"
                              >
                                {person.email}
                              </button>
                            )}
                            {person.linkedin && (
                              <a
                                href={person.linkedin}
                                target="_blank"
                                rel="noreferrer"
                                className="rounded-md border border-[#262622] px-2.5 py-1 font-mono-code text-[11px] text-[#9e9d95] hover:border-[#3a3a34] hover:text-[#f1f0ea]"
                              >
                                LinkedIn ↗
                              </a>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Tabbed Outreach Composer */}
                <div className="overflow-hidden rounded-2xl border border-[#262622] bg-[#121210]">
                  <div className="flex items-stretch gap-1 border-b border-[#262622] bg-[#161614] px-3" role="tablist" aria-label="Outreach channels">
                    {(
                      [
                        ['email', `Email · ${wordCount}w`],
                        ['linkedin', `LinkedIn · ${linkedinNote.length}/300`],
                        ['followups', `Follow-ups · ${current.followups.length}`],
                      ] as [MsgTab, string][]
                    ).map(([tabKey, label]) => {
                      const active = msgTab === tabKey;
                      return (
                        <button
                          key={tabKey}
                          type="button"
                          role="tab"
                          aria-selected={active}
                          onClick={() => setMsgTab(tabKey)}
                          className={`relative min-h-11 px-3 font-mono-code text-xs ${
                            active ? 'text-[#f1f0ea]' : 'text-[#9e9d95] hover:text-[#f1f0ea]'
                          }`}
                        >
                          {label}
                          {active && <span className="absolute inset-x-2 bottom-0 border-b-2 border-[#f1f0ea]" aria-hidden="true" />}
                        </button>
                      );
                    })}
                  </div>

                  {msgTab === 'email' && (
                    <div role="tabpanel" className="space-y-4 p-5">
                      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#262622] pb-3">
                        <div className="text-sm">
                          <span className="mr-2 font-mono-code text-[11px] uppercase tracking-wider text-[#9e9d95]">Subject</span>
                          <span className="font-medium text-[#f1f0ea]">{current.email_subject}</span>
                        </div>
                        <button
                          type="button"
                          onClick={() => copy(current.email_subject, 'subject')}
                          className="inline-flex items-center gap-1 rounded-md border border-[#262622] px-2.5 py-1 font-mono-code text-[11px] text-[#d5d4cd] hover:border-[#3a3a34]"
                        >
                          <Copy className="h-3 w-3" aria-hidden="true" /> Copy subject
                        </button>
                      </div>

                      <div className="whitespace-pre-wrap rounded-xl border border-[#262622] bg-[#0a0a09] p-5 text-[14.5px] leading-relaxed text-[#f1f0ea]">
                        {emailBody}
                      </div>

                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <span className="font-mono-code text-xs text-[#9e9d95]">
                          To: {activeContact?.email || 'no email'} · {wordCount} words
                        </span>
                        <div className="flex flex-wrap gap-2">
                          <button
                            type="button"
                            onClick={() => copy(emailBody, 'email body')}
                            className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#3a3a34] bg-[#161614] px-3.5 py-1.5 font-mono-code text-xs text-[#f1f0ea] hover:border-[#9e9d95]"
                          >
                            <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy email
                          </button>
                          {activeContact?.email && (
                            <button
                              type="button"
                              disabled={drafting}
                              onClick={handleSaveGmailDraft}
                              className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#3a3a34] bg-[#161614] px-3.5 py-1.5 font-mono-code text-xs text-[#7ee28c] hover:border-[#7ee28c] disabled:opacity-50"
                            >
                              {drafting ? 'Saving…' : current.gmail_draft_id ? '✓ Gmail Draft saved' : 'Save Gmail Draft'}
                            </button>
                          )}
                          {activeContact?.email && (
                            <a
                              href={`mailto:${encodeURIComponent(activeContact.email)}?subject=${encodeURIComponent(current.email_subject)}&body=${encodeURIComponent(emailBody)}`}
                              className="inline-flex min-h-9 items-center gap-1.5 rounded-lg bg-[#f1f0ea] px-4 py-1.5 font-mono-code text-xs font-medium text-[#0a0a09] hover:bg-white"
                            >
                              <Mail className="h-3.5 w-3.5" aria-hidden="true" /> Open in mail app ↗
                            </a>
                          )}
                        </div>
                      </div>
                    </div>
                  )}

                  {msgTab === 'linkedin' && (
                    <div role="tabpanel" className="space-y-4 p-5">
                      <div className="whitespace-pre-wrap rounded-xl border border-[#262622] bg-[#0a0a09] p-5 text-[14.5px] leading-relaxed text-[#f1f0ea]">
                        {linkedinNote}
                      </div>
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <span className="font-mono-code text-xs text-[#9e9d95]">{linkedinNote.length} / 300 chars</span>
                        <div className="flex gap-2">
                          <button
                            type="button"
                            onClick={() => copy(linkedinNote, 'LinkedIn note')}
                            className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#3a3a34] bg-[#161614] px-3.5 py-1.5 font-mono-code text-xs text-[#f1f0ea]"
                          >
                            <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy note
                          </button>
                          {activeContact?.linkedin && (
                            <a
                              href={activeContact.linkedin}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex min-h-9 items-center gap-1.5 rounded-lg bg-[#f1f0ea] px-4 py-1.5 font-mono-code text-xs font-medium text-[#0a0a09]"
                            >
                              Open LinkedIn ↗
                            </a>
                          )}
                        </div>
                      </div>
                    </div>
                  )}

                  {msgTab === 'followups' && (
                    <div role="tabpanel" className="space-y-3 p-5">
                      {current.followups.map((f, n) => {
                        const isDue = current.followup_due && current.followup_due.n === n;
                        return (
                          <div
                            key={n}
                            className={`rounded-xl border bg-[#0a0a09] p-4 ${
                              isDue ? 'border-[#ff917a]/60' : 'border-[#262622]'
                            }`}
                          >
                            <div className="flex items-center justify-between gap-2 font-mono-code text-xs text-[#9e9d95]">
                              <span>Follow-up {n + 1} · Day {n === 0 ? 4 : 10}{isDue ? ' · DUE NOW' : ''}</span>
                              <button
                                type="button"
                                onClick={() => copy(f, `follow-up ${n + 1}`)}
                                className="rounded-md border border-[#262622] px-2.5 py-1 text-[11px] text-[#f1f0ea] hover:border-[#3a3a34]"
                              >
                                Copy
                              </button>
                            </div>
                            <p className="mt-2.5 text-sm leading-relaxed text-[#f1f0ea]">{f}</p>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                {/* Action Dock */}
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#3a3a34] bg-[#161614] p-4">
                  <div className="flex flex-wrap gap-2">
                    {current.status === 'ready' && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => runAction('SEND')}
                        className="inline-flex min-h-10 items-center rounded-lg bg-[#f1f0ea] px-4 py-2 font-mono-code text-xs font-medium text-[#0a0a09] hover:bg-white disabled:opacity-50"
                      >
                        Mark sent &amp; next →
                      </button>
                    )}
                    {current.followup_due && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => runAction('FOLLOWUP')}
                        className="inline-flex min-h-10 items-center rounded-lg bg-[#ff917a] px-4 py-2 font-mono-code text-xs font-medium text-[#0a0a09]"
                      >
                        Mark follow-up {current.followup_due.n + 1} sent →
                      </button>
                    )}
                    {['ready', 'sent'].includes(current.status) && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => runAction('REPLIED')}
                        className="inline-flex min-h-10 items-center rounded-lg border border-[#3a3a34] bg-[#121210] px-3.5 py-2 font-mono-code text-xs text-[#f1f0ea] hover:border-[#9e9d95]"
                      >
                        They replied
                      </button>
                    )}
                  </div>

                  <div className="flex gap-2">
                    {current.status !== 'closed' && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => runAction('CLOSE')}
                        className="inline-flex min-h-10 items-center rounded-lg border border-[#262622] px-3.5 py-2 font-mono-code text-xs text-[#9e9d95] hover:border-[#3a3a34] hover:text-[#f1f0ea]"
                      >
                        Skip / Close
                      </button>
                    )}
                    {['sent', 'replied', 'closed'].includes(current.status) && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => runAction('UNDO')}
                        className="inline-flex min-h-10 items-center rounded-lg border border-[#262622] px-3.5 py-2 font-mono-code text-xs text-[#9e9d95] hover:border-[#3a3a34] hover:text-[#f1f0ea]"
                      >
                        Undo → ready
                      </button>
                    )}
                  </div>
                </div>

                <div className="hidden flex-wrap gap-4 font-mono-code text-[11px] text-[#6c6b64] sm:flex" aria-hidden="true">
                  <span><kbd className="rounded border border-[#3a3a34] bg-[#121210] px-1.5 py-0.5 text-[#9e9d95]">J</kbd> / <kbd className="rounded border border-[#3a3a34] bg-[#121210] px-1.5 py-0.5 text-[#9e9d95]">K</kbd> navigate</span>
                  <span><kbd className="rounded border border-[#3a3a34] bg-[#121210] px-1.5 py-0.5 text-[#9e9d95]">C</kbd> copy email</span>
                  <span><kbd className="rounded border border-[#3a3a34] bg-[#121210] px-1.5 py-0.5 text-[#9e9d95]">L</kbd> copy LinkedIn</span>
                  <span><kbd className="rounded border border-[#3a3a34] bg-[#121210] px-1.5 py-0.5 text-[#9e9d95]">S</kbd> mark sent</span>
                </div>
              </article>
            )}
          </section>
        </main>
      )}

      {/* Native <dialog> preview for /u/<handle>/for/<slug> */}
      <dialog
        ref={dialogRef}
        onCancel={closePreview}
        onClick={(e) => {
          if (e.target === e.currentTarget) closePreview();
        }}
        aria-labelledby="preview-heading"
        className="m-auto h-[84dvh] w-[min(920px,94vw)] overflow-hidden rounded-2xl border border-[#3a3a34] bg-[#0a0a09] p-0 text-[#f1f0ea] backdrop:bg-black/75 backdrop:backdrop-blur-sm"
      >
        {previewUrl && (
          <div className="flex h-full flex-col">
            <div className="flex items-center justify-between border-b border-[#262622] bg-[#161614] px-4 py-3">
              <div className="flex items-baseline gap-3">
                <h2 id="preview-heading" className="font-mono-code text-xs font-medium">{previewUrl.title}</h2>
                <Link href={previewUrl.url} target="_blank" className="font-mono-code text-xs text-[#9e9d95] underline">
                  Open live ↗
                </Link>
              </div>
              <button
                type="button"
                onClick={closePreview}
                className="rounded-md border border-[#262622] px-2.5 py-1 font-mono-code text-xs text-[#d5d4cd] hover:border-[#3a3a34]"
              >
                Close
              </button>
            </div>
            <iframe src={previewUrl.url} title={previewUrl.title} className="w-full flex-1 border-0 bg-[#0a0a09]" />
          </div>
        )}
      </dialog>

      {/* Accessible toast region */}
      <div role="region" aria-label="Notifications" className="pointer-events-none fixed bottom-5 right-5 z-50">
        {toastMsg && (
          <div
            role="status"
            aria-live="polite"
            className="pointer-events-auto inline-flex items-center gap-3 rounded-lg border border-[#3a3a34] bg-[#f1f0ea] px-4 py-2.5 font-mono-code text-xs font-medium text-[#0a0a09] shadow-2xl"
          >
            <span>{toastMsg}</span>
            <button
              type="button"
              onClick={() => setToastMsg(null)}
              aria-label="Dismiss notification"
              className="rounded px-1 text-sm hover:bg-black/10"
            >
              ×
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
