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
  UserCheck,
} from 'lucide-react';
import { WarmdoorLogo } from '@/components/BrandMark';
import { withBase } from '@/lib/base-path';
import { loadLocalDemo, saveLocalDemo } from '@/lib/demo-client';
import { computeFollowupDue, PLANS, type OutreachItem, type UserProfile } from '@/lib/types';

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
  if (item.followup_due) return 'border-[#fed7aa] bg-[#fff7ed] text-[#c2410c]';
  switch (item.status) {
    case 'ready':
      return 'border-[#bbf7d0] bg-[#ecfdf5] text-[#15803d]';
    case 'sent':
      return 'border-[#bfdbfe] bg-[#eff6ff] text-[#1d4ed8]';
    case 'replied':
      return 'border-[#fde68a] bg-[#fffbeb] text-[#b45309]';
    default:
      return 'border-[#e6e3db] bg-[#f4f2ec] text-[#696862]';
  }
}

function applyLocalStatus(item: OutreachItem, kind: 'SEND' | 'FOLLOWUP' | 'REPLIED' | 'CLOSE' | 'UNDO'): OutreachItem {
  const today = new Date().toISOString().slice(0, 10);
  const copy: OutreachItem = { ...item, followups_sent: [...(item.followups_sent || [])] };
  if (kind === 'SEND' && copy.status === 'ready') {
    copy.status = 'sent';
    copy.sent_on = today;
  } else if (kind === 'FOLLOWUP' && copy.followup_due) {
    copy.followups_sent.push(today);
  } else if (kind === 'REPLIED' && ['ready', 'sent'].includes(copy.status)) {
    copy.status = 'replied';
    copy.replied_on = today;
  } else if (kind === 'CLOSE') {
    copy.status = 'closed';
  } else if (kind === 'UNDO' && ['sent', 'replied', 'closed'].includes(copy.status)) {
    copy.status = 'ready';
    copy.sent_on = null;
    copy.replied_on = null;
    copy.followups_sent = [];
  }
  copy.followup_due = computeFollowupDue(copy, today);
  return copy;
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
  const [savingEdit, setSavingEdit] = useState(false);
  const [upgradeBanner, setUpgradeBanner] = useState<string | null>(null);
  const [toastMsg, setToastMsg] = useState<string | null>(null);
  const [previewUrl, setPreviewUrl] = useState<{ url: string; title: string } | null>(null);

  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const searchRef = useRef<HTMLInputElement | null>(null);
  const toastTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Hydrate visitor-specific workspace in Demo Mode (prevents Vercel /tmp resets across visits)
  useEffect(() => {
    if (initialMode !== 'demo') return;
    const saved = loadLocalDemo();
    if (saved) {
      setProfile(saved.profile);
      setItems(saved.items);
      if (saved.items[0]?.slug) setSelectedSlug(saved.items[0].slug);
    } else {
      saveLocalDemo(initialProfile, initialItems);
    }
  }, [initialMode, initialProfile, initialItems]);

  const planSpec = PLANS[profile.plan];

  function persistDemo(nextProfile: UserProfile, nextItems: OutreachItem[]) {
    if (initialMode === 'demo') saveLocalDemo(nextProfile, nextItems);
  }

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

  function updateCurrentInline(patch: Partial<Pick<OutreachItem, 'email_subject' | 'email_body' | 'linkedin_note'>>) {
    if (!current) return;
    const nextItems = items.map((x) => (x.slug === current.slug ? { ...x, ...patch } : x));
    setItems(nextItems);
    persistDemo(profile, nextItems);
  }

  async function saveInlineEdit(itemToSave: OutreachItem) {
    if (savingEdit) return;
    setSavingEdit(true);
    try {
      await fetch(withBase('/api/outreach/edit'), {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug: itemToSave.slug,
          email_subject: itemToSave.email_subject,
          email_body: itemToSave.email_body,
          linkedin_note: itemToSave.linkedin_note,
        }),
      });
    } finally {
      setSavingEdit(false);
    }
  }

  async function runAction(kind: 'SEND' | 'FOLLOWUP' | 'REPLIED' | 'CLOSE' | 'UNDO') {
    if (!current || busy) return;
    const nextCandidate = visible[currentIdx + 1]?.slug || visible[currentIdx - 1]?.slug || null;
    setBusy(true);
    try {
      if (initialMode === 'demo') {
        const updated = applyLocalStatus(current, kind);
        const nextItems = items.map((x) => (x.slug === current.slug ? updated : x));
        setItems(nextItems);
        persistDemo(profile, nextItems);
        if ((kind === 'SEND' || kind === 'FOLLOWUP' || kind === 'CLOSE') && nextCandidate) {
          setSelectedSlug(nextCandidate);
          setContactIdx(0);
        }
        notify(`Marked ${kind.toLowerCase()}`);
        return;
      }

      const res = await fetch(withBase('/api/outreach/action'), {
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
      const res = await fetch(withBase('/api/gmail/draft'), {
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
        const nextItems = items.map((x) => (x.slug === current.slug ? { ...x, gmail_draft_id: data.draftId } : x));
        setItems(nextItems);
        persistDemo(profile, nextItems);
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
      const res = await fetch(withBase('/api/outreach/generate'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          count: planSpec.dailyBatchLimit,
          ...(initialMode === 'demo'
            ? { profileOverride: profile, existingSlugs: items.map((i) => i.slug) }
            : {}),
        }),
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
      if (initialMode === 'demo' && Array.isArray(data.added) && data.added.length > 0) {
        const merged = [...data.added, ...items];
        setItems(merged);
        persistDemo(profile, merged);
        setFilter('todo');
        setSelectedSlug(data.added[0].slug);
        setContactIdx(0);
        notify(`Matched ${data.added.length} new funded startups`);
      } else if (Array.isArray(data.items) && initialMode === 'live') {
        setItems(data.items);
        if (data.profile) setProfile(data.profile);
        if (data.added?.length) {
          setFilter('todo');
          setSelectedSlug(data.added[0].slug);
          setContactIdx(0);
          notify(`Matched ${data.added.length} new funded startups`);
        }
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
    <div className="min-h-dvh bg-[#fbfaf8] text-[#141413]">
      {/* Clean 5-control Top Bar */}
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e6e3db] bg-white px-5 py-3">
        <div className="flex items-center gap-3">
          <WarmdoorLogo />
          <Link
            href="/pricing"
            className="rounded-full border border-[#fed7aa] bg-[#fff7ed] px-2.5 py-0.5 font-mono-code text-[11px] font-medium text-[#c2410c] hover:border-[#f26522]"
          >
            {planSpec.name}{profile.plan === 'free' ? ' · Upgrade' : ''}
          </Link>
        </div>

        <div className="flex items-center gap-3 font-mono-code text-xs text-[#696862]">
          <span className="inline-flex items-center gap-2 text-[#141413]">
            <b>{stats.contacted}/{profile.campaign_goal}</b>
            <span
              className="h-1.5 w-24 overflow-hidden rounded-full bg-[#e6e3db]"
              role="progressbar"
              aria-valuenow={stats.contacted}
              aria-valuemin={0}
              aria-valuemax={profile.campaign_goal}
              aria-label="Campaign progress"
            >
              <span className="block h-full bg-[#f26522] transition-all" style={{ width: `${pct}%` }} />
            </span>
          </span>
          <span className="hidden sm:inline">{stats.todo} to do · {stats.replied} replied</span>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={generating}
            onClick={handleGenerateBatch}
            className="inline-flex min-h-9 items-center gap-1.5 rounded-lg bg-[#f26522] px-3.5 py-1.5 text-xs font-medium text-white shadow-2xs hover:bg-[#d95314] disabled:opacity-60"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            {generating ? 'Matching…' : `Match +${planSpec.dailyBatchLimit}`}
          </button>

          <Link
            href="/onboarding"
            className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#e6e3db] bg-white px-3 py-1.5 text-xs font-medium text-[#3d3c39] hover:border-[#cfcbc0] hover:text-[#141413]"
          >
            <UserCheck className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="hidden sm:inline">{firstName(profile.full_name)}&apos;s Proof</span>
          </Link>

          <div className="inline-flex rounded-lg border border-[#e6e3db] bg-[#f4f2ec] p-0.5" role="group" aria-label="View mode">
            <button
              type="button"
              aria-pressed={view === 'focus'}
              onClick={() => setView('focus')}
              className={`rounded-md px-2.5 py-1 text-xs font-medium ${
                view === 'focus' ? 'bg-white text-[#141413] shadow-2xs' : 'text-[#696862]'
              }`}
            >
              Queue
            </button>
            <button
              type="button"
              aria-pressed={view === 'table'}
              onClick={() => setView('table')}
              className={`rounded-md px-2.5 py-1 text-xs font-medium ${
                view === 'table' ? 'bg-white text-[#141413] shadow-2xs' : 'text-[#696862]'
              }`}
            >
              Pipeline
            </button>
          </div>
        </div>
      </header>

      {/* Upgrade gate banner */}
      {upgradeBanner && (
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#fed7aa] bg-[#fff7ed] px-5 py-2.5">
          <p className="text-xs font-medium text-[#9a3412]">{upgradeBanner}</p>
          <div className="flex items-center gap-2">
            <Link
              href="/pricing"
              className="rounded-lg bg-[#f26522] px-3 py-1.5 text-xs font-medium text-white hover:bg-[#d95314]"
            >
              Unlock 10/day ($49/mo or $69 Sprint) →
            </Link>
            <button
              type="button"
              onClick={() => setUpgradeBanner(null)}
              className="rounded-md px-2 py-1 text-xs text-[#9a3412] hover:bg-[#ffedd5]"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      {/* Filter Tabs + Search */}
      <section className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e6e3db] bg-[#fbfaf8] px-5">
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
                className={`relative flex min-h-11 shrink-0 items-center gap-1.5 px-3 text-xs font-medium transition ${
                  active ? 'text-[#141413]' : 'text-[#696862] hover:text-[#141413]'
                }`}
              >
                {label}
                <span className="font-mono-code text-[11px] text-[#9a9890]">{n}</span>
                {active && <span className="absolute inset-x-2 bottom-0 border-b-2 border-[#f26522]" aria-hidden="true" />}
              </button>
            );
          })}
        </div>

        <div className="relative py-2">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#9a9890]" aria-hidden="true" />
          <label htmlFor="queue-search" className="visually-hidden">Search startups</label>
          <input
            ref={searchRef}
            id="queue-search"
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search startup or founder…"
            className="w-56 rounded-lg border border-[#e6e3db] bg-white py-1.5 pl-8 pr-3 text-xs text-[#141413] placeholder:text-[#9a9890]"
          />
        </div>
      </section>

      {/* Main Content */}
      {view === 'table' ? (
        <main className="p-5">
          <div className="overflow-x-auto rounded-xl border border-[#e6e3db] bg-white shadow-2xs">
            <table className="w-full min-w-[720px] border-collapse text-left">
              <caption className="visually-hidden">Full outreach pipeline</caption>
              <thead>
                <tr className="border-b border-[#e6e3db] bg-[#fbfaf8] font-mono-code text-[11px] uppercase tracking-wider text-[#696862]">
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
                      className="cursor-pointer border-b border-[#efede7] transition last:border-b-0 hover:bg-[#fbfaf8]"
                    >
                      <td className="px-4 py-3.5">
                        <div className="font-semibold text-[#141413]">{c.company}</div>
                        <div className="font-mono-code text-[11px] text-[#696862]">{c.stage}</div>
                      </td>
                      <td className="px-4 py-3.5 text-sm">
                        <div className="font-medium">{p?.name || '—'}</div>
                        <div className="font-mono-code text-[11px] text-[#696862]">{p?.title}</div>
                      </td>
                      <td className="px-4 py-3.5 font-mono-code text-xs">
                        {p?.email && (
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              copy(p.email, 'email');
                            }}
                            className="rounded border border-[#e6e3db] bg-[#fbfaf8] px-2 py-1 text-[#141413] hover:border-[#cfcbc0]"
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
                            className="text-[#f26522] underline underline-offset-4"
                          >
                            /for/{c.slug}
                          </Link>
                          {p?.linkedin && (
                            <a
                              href={p.linkedin}
                              target="_blank"
                              rel="noreferrer"
                              className="text-[#696862] hover:text-[#141413]"
                            >
                              LinkedIn ↗
                            </a>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3.5">
                        <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-mono-code text-[11px] font-medium ${statusPillClasses(c)}`}>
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
              <p className="p-10 text-center font-mono-code text-xs text-[#696862]">No startups match this filter.</p>
            )}
          </div>
        </main>
      ) : (
        <main className="grid min-h-[calc(100dvh-108px)] lg:grid-cols-[310px_minmax(0,1fr)]">
          {/* Left Queue Rail */}
          <aside className="flex max-h-[290px] flex-col border-b border-[#e6e3db] bg-white lg:sticky lg:top-0 lg:max-h-[calc(100dvh-108px)] lg:border-b-0 lg:border-r">
            <div className="flex items-center justify-between border-b border-[#efede7] px-4 py-2.5 font-mono-code text-[11px] uppercase tracking-wider text-[#696862]">
              <span>{FILTERS.find(([k]) => k === filter)?.[1]}</span>
              <span>{visible.length ? `${currentIdx + 1} / ${visible.length}` : `0 (${availableStartupsCount} indexed)`}</span>
            </div>
            <ul className="space-y-1 overflow-y-auto p-2" role="list">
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
                      className={`grid w-full gap-1 rounded-lg border p-3 text-left transition ${
                        active
                          ? 'border-[#cfcbc0] bg-[#fbfaf8] shadow-[inset_3px_0_0_#f26522]'
                          : 'border-transparent hover:border-[#efede7] hover:bg-[#fbfaf8]'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-[#141413]">{c.company}</span>
                        <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono-code text-[10px] font-medium ${statusPillClasses(c)}`}>
                          <span aria-hidden="true">{c.followup_due ? GLYPH.due : GLYPH[c.status]}</span>
                          {c.followup_due ? 'due' : c.status}
                        </span>
                      </div>
                      <span className="text-xs text-[#3d3c39]">
                        {p?.name}{p?.title ? ` · ${p.title}` : ''}
                      </span>
                      <span className="truncate font-mono-code text-[11px] text-[#696862]">{c.stage}</span>
                    </button>
                  </li>
                );
              })}
            </ul>
            {visible.length === 0 && (
              <p className="p-6 text-center font-mono-code text-xs text-[#696862]">Queue clear.</p>
            )}
          </aside>

          {/* Right Focus Stage */}
          <section className="mx-auto w-full max-w-[900px] px-5 pb-20 pt-6 sm:px-8">
            {!current ? (
              <div className="mt-8 rounded-xl border border-dashed border-[#cfcbc0] bg-white p-12 text-center">
                <h1 className="text-2xl font-semibold tracking-tight">Queue clear for today.</h1>
                <p className="mx-auto mt-2 max-w-md text-sm text-[#696862]">
                  Every startup in this view is handled. Match fresh funded startups from the shared index to keep
                  moving.
                </p>
                <button
                  type="button"
                  onClick={handleGenerateBatch}
                  disabled={generating}
                  className="mt-5 inline-flex items-center gap-2 rounded-lg bg-[#f26522] px-4 py-2 text-xs font-medium text-white hover:bg-[#d95314]"
                >
                  <Plus className="h-4 w-4" /> Match next batch (+{planSpec.dailyBatchLimit})
                </button>
              </div>
            ) : (
              <article className="space-y-5">
                {/* Company Header */}
                <div className="rounded-xl border border-[#e6e3db] bg-white p-5 shadow-2xs">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h1 className="text-3xl font-semibold leading-tight tracking-[-0.03em] text-[#141413]">
                        {current.company}
                      </h1>
                      <p className="mt-1.5 max-w-[66ch] text-sm leading-relaxed text-[#52514d]">{current.one_liner}</p>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1 font-mono-code text-[11px] font-medium ${statusPillClasses(current)}`}>
                        <span aria-hidden="true">{current.followup_due ? GLYPH.due : GLYPH[current.status]}</span>
                        {current.followup_due ? `follow-up ${current.followup_due.n + 1} due` : current.status}
                      </span>
                      <button
                        type="button"
                        disabled={currentIdx <= 0}
                        onClick={() => step(-1)}
                        aria-label="Previous startup"
                        className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#e6e3db] bg-white text-[#3d3c39] hover:border-[#cfcbc0] disabled:opacity-40"
                      >
                        <ArrowLeft className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        disabled={currentIdx >= visible.length - 1}
                        onClick={() => step(1)}
                        aria-label="Next startup"
                        className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#e6e3db] bg-white text-[#3d3c39] hover:border-[#cfcbc0] disabled:opacity-40"
                      >
                        <ArrowRight className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>

                  <div className="mt-3.5 flex flex-wrap gap-2 font-mono-code text-[11px] text-[#52514d]">
                    <span className="rounded-md border border-[#efede7] bg-[#fbfaf8] px-2.5 py-1">{current.stage}</span>
                    <span className="rounded-md border border-[#efede7] bg-[#fbfaf8] px-2.5 py-1">{current.hq}</span>
                    {current.sent_on && (
                      <span className="rounded-md border border-[#bfdbfe] bg-[#eff6ff] px-2.5 py-1 text-[#1d4ed8]">
                        Sent {current.sent_on}
                      </span>
                    )}
                  </div>

                  {current.fit_note && (
                    <p className="mt-3 rounded-lg border-l-2 border-[#f26522] bg-[#fffaf6] px-3 py-2 font-mono-code text-xs text-[#52514d]">
                      {current.fit_note}
                    </p>
                  )}

                  <div className="mt-4 flex flex-wrap gap-2 border-t border-[#efede7] pt-3.5">
                    <button
                      type="button"
                      onClick={() => setPreviewUrl({ url: pagePath, title: `Brief for ${current.company}` })}
                      className="inline-flex min-h-8 items-center gap-1.5 rounded-lg border border-[#cfcbc0] bg-white px-3 py-1.5 text-xs font-medium text-[#141413] hover:border-[#141413]"
                    >
                      <Eye className="h-3.5 w-3.5" aria-hidden="true" /> Preview /for/{current.slug}
                    </button>
                    <Link
                      href={pagePath}
                      target="_blank"
                      className="inline-flex min-h-8 items-center gap-1.5 rounded-lg border border-[#e6e3db] bg-[#fbfaf8] px-3 py-1.5 text-xs font-medium text-[#3d3c39] hover:border-[#cfcbc0] hover:text-[#141413]"
                    >
                      Open live brief <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                    </Link>
                    <a
                      href={current.website}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex min-h-8 items-center gap-1.5 rounded-lg border border-[#e6e3db] px-3 py-1.5 text-xs text-[#696862] hover:border-[#cfcbc0] hover:text-[#141413]"
                    >
                      Website ↗
                    </a>
                  </div>
                </div>

                {/* Founder Switcher */}
                <div className="grid gap-2.5 sm:grid-cols-2">
                  {current.contacts.map((person, idx) => {
                    const active = idx === contactIdx;
                    return (
                      <div
                        key={`${person.name}-${idx}`}
                        className={`rounded-xl border p-3.5 transition ${
                          active ? 'border-[#141413] bg-white shadow-2xs' : 'border-[#e6e3db] bg-white/60'
                        }`}
                      >
                        <button
                          type="button"
                          aria-pressed={active}
                          onClick={() => setContactIdx(idx)}
                          className="flex w-full items-start justify-between gap-2 text-left"
                        >
                          <span>
                            <span className="block text-sm font-semibold text-[#141413]">{person.name}</span>
                            <span className="block font-mono-code text-[11px] text-[#696862]">{person.title}</span>
                          </span>
                          <span
                            className={`rounded-full border px-2 py-0.5 font-mono-code text-[10px] font-medium ${
                              person.email_confidence === 'verified'
                                ? 'border-[#bbf7d0] bg-[#ecfdf5] text-[#15803d]'
                                : 'border-[#fde68a] bg-[#fffbeb] text-[#b45309]'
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
                              className="rounded-md border border-[#e6e3db] bg-[#fbfaf8] px-2.5 py-1 font-mono-code text-xs text-[#141413] hover:border-[#cfcbc0]"
                            >
                              {person.email}
                            </button>
                          )}
                          {person.linkedin && (
                            <a
                              href={person.linkedin}
                              target="_blank"
                              rel="noreferrer"
                              className="rounded-md border border-[#e6e3db] px-2.5 py-1 font-mono-code text-[11px] text-[#696862] hover:border-[#cfcbc0] hover:text-[#141413]"
                            >
                              LinkedIn ↗
                            </a>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Inline-Editable Tabbed Outreach Composer */}
                <div className="overflow-hidden rounded-xl border border-[#e6e3db] bg-white shadow-2xs">
                  <div className="flex items-center justify-between border-b border-[#e6e3db] bg-[#fbfaf8] px-3">
                    <div className="flex items-stretch gap-1" role="tablist" aria-label="Outreach channels">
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
                            className={`relative min-h-11 px-3 text-xs font-medium ${
                              active ? 'text-[#141413]' : 'text-[#696862] hover:text-[#141413]'
                            }`}
                          >
                            {label}
                            {active && <span className="absolute inset-x-2 bottom-0 border-b-2 border-[#f26522]" aria-hidden="true" />}
                          </button>
                        );
                      })}
                    </div>
                    <span className="hidden font-mono-code text-[10px] text-[#696862] sm:inline">
                      {savingEdit ? 'Saving…' : 'Click any text to edit inline'}
                    </span>
                  </div>

                  {msgTab === 'email' && (
                    <div role="tabpanel" className="space-y-3.5 p-5">
                      <div className="flex items-center gap-2 border-b border-[#efede7] pb-3">
                        <label htmlFor="edit-subject" className="font-mono-code text-[11px] uppercase tracking-wider text-[#696862]">
                          Subject
                        </label>
                        <input
                          id="edit-subject"
                          value={current.email_subject}
                          onChange={(e) => updateCurrentInline({ email_subject: e.target.value })}
                          onBlur={() => saveInlineEdit(current)}
                          className="min-w-0 flex-1 rounded-md border border-transparent bg-transparent px-2 py-1 text-sm font-medium text-[#141413] hover:border-[#e6e3db] focus:border-[#cfcbc0] focus:bg-[#fbfaf8]"
                        />
                        <button
                          type="button"
                          onClick={() => copy(current.email_subject, 'subject')}
                          className="inline-flex shrink-0 items-center gap-1 rounded-md border border-[#e6e3db] px-2.5 py-1 text-[11px] font-medium text-[#3d3c39] hover:border-[#cfcbc0]"
                        >
                          <Copy className="h-3 w-3" aria-hidden="true" /> Copy
                        </button>
                      </div>

                      <label htmlFor="edit-body" className="visually-hidden">Email body</label>
                      <textarea
                        id="edit-body"
                        rows={10}
                        value={emailBody}
                        onChange={(e) => updateCurrentInline({ email_body: e.target.value })}
                        onBlur={() => saveInlineEdit(current)}
                        className="w-full resize-y rounded-lg border border-[#e6e3db] bg-[#fbfaf8] p-4 text-[14px] leading-relaxed text-[#141413] focus:border-[#141413] focus:bg-white"
                      />

                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <span className="font-mono-code text-xs text-[#696862]">
                          To: {activeContact?.email || 'no email'} · {wordCount} words
                        </span>
                        <div className="flex flex-wrap gap-2">
                          <button
                            type="button"
                            onClick={() => copy(emailBody, 'email body')}
                            className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#cfcbc0] bg-white px-3.5 py-1.5 text-xs font-medium text-[#141413] hover:border-[#141413]"
                          >
                            <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy email
                          </button>
                          {activeContact?.email && (
                            <button
                              type="button"
                              disabled={drafting}
                              onClick={handleSaveGmailDraft}
                              className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#bbf7d0] bg-[#ecfdf5] px-3.5 py-1.5 text-xs font-medium text-[#15803d] hover:border-[#15803d] disabled:opacity-50"
                            >
                              {drafting ? 'Saving…' : current.gmail_draft_id ? '✓ Gmail Draft saved' : 'Save Gmail Draft'}
                            </button>
                          )}
                          {activeContact?.email && (
                            <a
                              href={`mailto:${encodeURIComponent(activeContact.email)}?subject=${encodeURIComponent(current.email_subject)}&body=${encodeURIComponent(emailBody)}`}
                              className="inline-flex min-h-9 items-center gap-1.5 rounded-lg bg-[#141413] px-4 py-1.5 text-xs font-medium text-white hover:bg-[#2b2a28]"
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
                      <label htmlFor="edit-linkedin" className="visually-hidden">LinkedIn connection note</label>
                      <textarea
                        id="edit-linkedin"
                        rows={4}
                        maxLength={300}
                        value={linkedinNote}
                        onChange={(e) => updateCurrentInline({ linkedin_note: e.target.value })}
                        onBlur={() => saveInlineEdit(current)}
                        className="w-full resize-y rounded-lg border border-[#e6e3db] bg-[#fbfaf8] p-4 text-[14px] leading-relaxed text-[#141413] focus:border-[#141413] focus:bg-white"
                      />
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <span className="font-mono-code text-xs text-[#696862]">{linkedinNote.length} / 300 chars</span>
                        <div className="flex gap-2">
                          <button
                            type="button"
                            onClick={() => copy(linkedinNote, 'LinkedIn note')}
                            className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#cfcbc0] bg-white px-3.5 py-1.5 text-xs font-medium text-[#141413]"
                          >
                            <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy note
                          </button>
                          {activeContact?.linkedin && (
                            <a
                              href={activeContact.linkedin}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex min-h-9 items-center gap-1.5 rounded-lg bg-[#141413] px-4 py-1.5 text-xs font-medium text-white"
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
                            className={`rounded-lg border bg-[#fbfaf8] p-4 ${
                              isDue ? 'border-[#f26522]' : 'border-[#e6e3db]'
                            }`}
                          >
                            <div className="flex items-center justify-between gap-2 font-mono-code text-xs text-[#696862]">
                              <span>Follow-up {n + 1} · Day {n === 0 ? 4 : 10}{isDue ? ' · DUE NOW' : ''}</span>
                              <button
                                type="button"
                                onClick={() => copy(f, `follow-up ${n + 1}`)}
                                className="rounded-md border border-[#e6e3db] bg-white px-2.5 py-1 text-[11px] font-medium text-[#141413] hover:border-[#cfcbc0]"
                              >
                                Copy
                              </button>
                            </div>
                            <p className="mt-2 text-sm leading-relaxed text-[#141413]">{f}</p>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                {/* Action Dock */}
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#e6e3db] bg-white p-4 shadow-2xs">
                  <div className="flex flex-wrap gap-2">
                    {current.status === 'ready' && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => runAction('SEND')}
                        className="inline-flex min-h-10 items-center rounded-lg bg-[#f26522] px-4 py-2 text-xs font-medium text-white shadow-2xs hover:bg-[#d95314] disabled:opacity-50"
                      >
                        Mark sent &amp; next →
                      </button>
                    )}
                    {current.followup_due && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => runAction('FOLLOWUP')}
                        className="inline-flex min-h-10 items-center rounded-lg bg-[#f26522] px-4 py-2 text-xs font-medium text-white"
                      >
                        Mark follow-up {current.followup_due.n + 1} sent →
                      </button>
                    )}
                    {['ready', 'sent'].includes(current.status) && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => runAction('REPLIED')}
                        className="inline-flex min-h-10 items-center rounded-lg border border-[#cfcbc0] bg-white px-3.5 py-2 text-xs font-medium text-[#141413] hover:border-[#141413]"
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
                        className="inline-flex min-h-10 items-center rounded-lg border border-[#e6e3db] px-3.5 py-2 text-xs text-[#696862] hover:border-[#cfcbc0] hover:text-[#141413]"
                      >
                        Skip / Close
                      </button>
                    )}
                    {['sent', 'replied', 'closed'].includes(current.status) && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => runAction('UNDO')}
                        className="inline-flex min-h-10 items-center rounded-lg border border-[#e6e3db] px-3.5 py-2 text-xs text-[#696862] hover:border-[#cfcbc0] hover:text-[#141413]"
                      >
                        Undo → ready
                      </button>
                    )}
                  </div>
                </div>

                <div className="hidden flex-wrap gap-4 font-mono-code text-[11px] text-[#696862] sm:flex" aria-hidden="true">
                  <span><kbd className="rounded border border-[#e6e3db] bg-white px-1.5 py-0.5 text-[#3d3c39]">J</kbd> / <kbd className="rounded border border-[#e6e3db] bg-white px-1.5 py-0.5 text-[#3d3c39]">K</kbd> navigate</span>
                  <span><kbd className="rounded border border-[#e6e3db] bg-white px-1.5 py-0.5 text-[#3d3c39]">C</kbd> copy email</span>
                  <span><kbd className="rounded border border-[#e6e3db] bg-white px-1.5 py-0.5 text-[#3d3c39]">L</kbd> copy LinkedIn</span>
                  <span><kbd className="rounded border border-[#e6e3db] bg-white px-1.5 py-0.5 text-[#3d3c39]">S</kbd> mark sent</span>
                </div>
              </article>
            )}
          </section>
        </main>
      )}

      {/* Native <dialog> preview */}
      <dialog
        ref={dialogRef}
        onCancel={closePreview}
        onClick={(e) => {
          if (e.target === e.currentTarget) closePreview();
        }}
        aria-labelledby="preview-heading"
        className="m-auto h-[84dvh] w-[min(920px,94vw)] overflow-hidden rounded-xl border border-[#cfcbc0] bg-white p-0 text-[#141413] shadow-2xl backdrop:bg-black/45 backdrop:backdrop-blur-xs"
      >
        {previewUrl && (
          <div className="flex h-full flex-col">
            <div className="flex items-center justify-between border-b border-[#e6e3db] bg-[#fbfaf8] px-4 py-3">
              <div className="flex items-baseline gap-3">
                <h2 id="preview-heading" className="text-xs font-semibold">{previewUrl.title}</h2>
                <Link href={previewUrl.url} target="_blank" className="font-mono-code text-xs text-[#f26522] underline">
                  Open live ↗
                </Link>
              </div>
              <button
                type="button"
                onClick={closePreview}
                className="rounded-md border border-[#e6e3db] bg-white px-2.5 py-1 text-xs font-medium text-[#3d3c39] hover:border-[#cfcbc0]"
              >
                Close
              </button>
            </div>
            {initialMode === 'demo' && current ? (
              <div className="flex-1 overflow-y-auto bg-[#fbfaf8] p-6 sm:p-8">
                <div className="mx-auto max-w-[660px] rounded-2xl border border-[#e6e3db] bg-white p-6 sm:p-8">
                  <div className="flex items-center justify-between border-b border-[#efede7] pb-4">
                    <span className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#52514d]">
                      {profile.full_name}
                    </span>
                    <span className="rounded-full border border-[#fed7aa] bg-[#fff7ed] px-2.5 py-0.5 font-mono-code text-[11px] font-medium text-[#c2410c]">
                      Brief for {current.company}
                    </span>
                  </div>
                  <h3 className="mt-6 text-3xl font-semibold leading-tight tracking-[-0.03em] text-[#141413]">
                    Hi {firstName(activeContact?.name || 'there')} — I want to build at {current.company} this summer.
                  </h3>
                  <p className="mt-3 text-sm leading-relaxed text-[#52514d]">{current.one_liner}</p>
                  <div className="mt-5 grid grid-cols-2 gap-2 font-mono-code text-[11px] sm:grid-cols-4">
                    <div className="rounded-lg border border-[#efede7] bg-[#fbfaf8] p-2.5">
                      <span className="block text-[#696862]">Location</span>{profile.location}
                    </div>
                    <div className="rounded-lg border border-[#efede7] bg-[#fbfaf8] p-2.5">
                      <span className="block text-[#696862]">Availability</span>{profile.availability}
                    </div>
                    <div className="rounded-lg border border-[#efede7] bg-[#fbfaf8] p-2.5">
                      <span className="block text-[#696862]">Work auth</span>{profile.work_auth}
                    </div>
                    <div className="rounded-lg border border-[#efede7] bg-[#fbfaf8] p-2.5">
                      <span className="block text-[#696862]">School</span>{profile.school || 'CS Student'}
                    </div>
                  </div>
                  <div className="mt-6">
                    <p className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#f26522]">01 · Why {current.company}</p>
                    <p className="mt-2 text-sm leading-relaxed text-[#262624]">{current.page_data.why}</p>
                  </div>
                  <div className="mt-6">
                    <p className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#f26522]">02 · Verified proof</p>
                    <ul className="mt-2 space-y-2" role="list">
                      {(current.page_data.bring || []).map((b, idx) => (
                        <li key={idx} className="rounded-lg border border-[#efede7] bg-[#fbfaf8] px-3.5 py-2.5 text-sm text-[#262624]">
                          → {b}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div className="mt-6 rounded-xl border border-[#fed7aa] bg-[#fffaf6] p-4">
                    <p className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#c2410c]">
                      03 · First 2-week project: {current.page_data.first_project_title}
                    </p>
                    <div className="mt-2 space-y-2 text-sm leading-relaxed text-[#262624]">
                      {(current.page_data.first_project || []).map((p, idx) => <p key={idx}>{p}</p>)}
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <iframe src={withBase(previewUrl.url)} title={previewUrl.title} className="w-full flex-1 border-0 bg-[#fbfaf8]" />
            )}
          </div>
        )}
      </dialog>

      {/* Accessible toast */}
      <div role="region" aria-label="Notifications" className="pointer-events-none fixed bottom-5 right-5 z-50">
        {toastMsg && (
          <div
            role="status"
            aria-live="polite"
            className="pointer-events-auto inline-flex items-center gap-3 rounded-lg bg-[#141413] px-4 py-2.5 font-mono-code text-xs font-medium text-white shadow-xl"
          >
            <span>{toastMsg}</span>
            <button
              type="button"
              onClick={() => setToastMsg(null)}
              aria-label="Dismiss notification"
              className="rounded px-1 text-sm hover:bg-white/15"
            >
              ×
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
