'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Plus, Sparkles, Trash2 } from 'lucide-react';
import type { ProofItem, UserProfile } from '@/lib/types';

const DOMAIN_OPTIONS = [
  'AI agents',
  'AI infra',
  'Fintech',
  'Prediction markets',
  'Dev tools',
  'Data & analytics',
  'Marketplaces',
  'Security',
];

export function OnboardingForm({ initialProfile }: { initialProfile: UserProfile }) {
  const router = useRouter();
  const [profile, setProfile] = useState<UserProfile>(initialProfile);
  const [resumePaste, setResumePaste] = useState('');
  const [extracting, setExtracting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [status, setStatus] = useState<{ kind: 'ok' | 'err'; msg: string } | null>(null);

  function updateField<K extends keyof UserProfile>(key: K, value: UserProfile[K]) {
    setProfile((prev) => ({ ...prev, [key]: value }));
  }

  function toggleDomain(domain: string) {
    setProfile((prev) => {
      const has = prev.target_domains.includes(domain);
      const next = has
        ? prev.target_domains.filter((d) => d !== domain)
        : [...prev.target_domains, domain];
      return { ...prev, target_domains: next.length ? next : [domain] };
    });
  }

  function updateProof(id: string, patch: Partial<ProofItem>) {
    setProfile((prev) => ({
      ...prev,
      proof_items: prev.proof_items.map((p) => (p.id === id ? { ...p, ...patch } : p)),
    }));
  }

  function addProof() {
    const item: ProofItem = {
      id: `proof-${Date.now()}`,
      category: 'Project',
      title: '',
      metric: '',
      description: '',
      url: '',
    };
    setProfile((prev) => ({ ...prev, proof_items: [...prev.proof_items, item] }));
  }

  function removeProof(id: string) {
    setProfile((prev) => ({
      ...prev,
      proof_items: prev.proof_items.filter((p) => p.id !== id),
    }));
  }

  async function handleExtract() {
    if (resumePaste.trim().length < 20) {
      setStatus({ kind: 'err', msg: 'Paste at least a few resume bullets or project lines first.' });
      return;
    }
    setExtracting(true);
    setStatus(null);
    try {
      const res = await fetch('/api/proof/extract', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: resumePaste }),
      });
      const data = await res.json();
      if (!res.ok) {
        setStatus({ kind: 'err', msg: data.error || 'Extraction failed' });
        return;
      }
      if (Array.isArray(data.items) && data.items.length > 0) {
        setProfile((prev) => ({ ...prev, proof_items: [...data.items, ...prev.proof_items] }));
        setResumePaste('');
        setStatus({ kind: 'ok', msg: `Extracted ${data.items.length} grounded proof items. Review every metric before saving.` });
      }
    } catch {
      setStatus({ kind: 'err', msg: 'Network error extracting proof items.' });
    } finally {
      setExtracting(false);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setStatus(null);
    try {
      const validProof = profile.proof_items.filter((p) => p.title.trim() && p.description.trim());
      const res = await fetch('/api/profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          handle: profile.handle,
          full_name: profile.full_name,
          email: profile.email,
          school: profile.school,
          graduation_year: profile.graduation_year,
          location: profile.location,
          work_auth: profile.work_auth,
          availability: profile.availability,
          headline: profile.headline,
          resume_url: profile.resume_url,
          portfolio_url: profile.portfolio_url,
          github_url: profile.github_url,
          linkedin_url: profile.linkedin_url,
          target_domains: profile.target_domains,
          campaign_goal: profile.campaign_goal,
          proof_items: validProof,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setStatus({ kind: 'err', msg: data.error || 'Could not save profile' });
        return;
      }
      setStatus({ kind: 'ok', msg: 'Proof Bank saved. Redirecting to your Focus Queue…' });
      router.push('/app');
      router.refresh();
    } catch {
      setStatus({ kind: 'err', msg: 'Network error saving profile.' });
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-10">
      {status && (
        <div
          role={status.kind === 'err' ? 'alert' : 'status'}
          className={`rounded-xl border px-4 py-3 font-mono-code text-xs ${
            status.kind === 'err'
              ? 'border-[#ff917a]/40 bg-[#ff917a]/10 text-[#ff917a]'
              : 'border-[#7ee28c]/40 bg-[#7ee28c]/10 text-[#7ee28c]'
          }`}
        >
          {status.msg}
        </div>
      )}

      {/* Identity & Public Handle */}
      <section className="rounded-2xl border border-[#262622] bg-[#121210] p-6">
        <h2 className="font-mono-code text-xs uppercase tracking-widest text-[#9e9d95]">01 · Identity &amp; Logistics</h2>
        <div className="mt-5 grid gap-5 md:grid-cols-2">
          <div>
            <label htmlFor="full_name" className="block font-mono-code text-xs text-[#d5d4cd]">Full name</label>
            <input
              id="full_name"
              required
              autoComplete="name"
              value={profile.full_name}
              onChange={(e) => updateField('full_name', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#262622] bg-[#0a0a09] px-3.5 py-2.5 text-sm text-[#f1f0ea]"
            />
            <p className="field-error">Please enter your full name.</p>
          </div>

          <div>
            <label htmlFor="email" className="block font-mono-code text-xs text-[#d5d4cd]">Outreach email</label>
            <span id="email-hint" className="mt-0.5 block font-mono-code text-[11px] text-[#9e9d95]">
              Used for reply-to links on your /for pages
            </span>
            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              aria-describedby="email-hint"
              value={profile.email}
              onChange={(e) => updateField('email', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#262622] bg-[#0a0a09] px-3.5 py-2.5 text-sm text-[#f1f0ea]"
            />
            <p className="field-error">Enter a valid email address like you@university.edu.</p>
          </div>

          <div>
            <label htmlFor="handle" className="block font-mono-code text-xs text-[#d5d4cd]">Public pitch handle</label>
            <span id="handle-hint" className="mt-0.5 block font-mono-code text-[11px] text-[#9e9d95]">
              Your hosted pages live at /u/{profile.handle || 'handle'}/for/&lt;company&gt;
            </span>
            <input
              id="handle"
              required
              pattern="[a-z0-9-]{2,32}"
              aria-describedby="handle-hint"
              value={profile.handle}
              onChange={(e) => updateField('handle', e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, ''))}
              className="field-input mt-1.5 w-full rounded-lg border border-[#262622] bg-[#0a0a09] px-3.5 py-2.5 font-mono-code text-sm text-[#f1f0ea]"
            />
            <p className="field-error">Use 2–32 lowercase letters, numbers, or dashes.</p>
          </div>

          <div>
            <label htmlFor="school" className="block font-mono-code text-xs text-[#d5d4cd]">University &amp; major</label>
            <input
              id="school"
              value={profile.school}
              onChange={(e) => updateField('school', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#262622] bg-[#0a0a09] px-3.5 py-2.5 text-sm text-[#f1f0ea]"
            />
          </div>

          <div>
            <label htmlFor="location" className="block font-mono-code text-xs text-[#d5d4cd]">Target city / HQ</label>
            <input
              id="location"
              value={profile.location}
              onChange={(e) => updateField('location', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#262622] bg-[#0a0a09] px-3.5 py-2.5 text-sm text-[#f1f0ea]"
            />
          </div>

          <div>
            <label htmlFor="availability" className="block font-mono-code text-xs text-[#d5d4cd]">Availability</label>
            <input
              id="availability"
              value={profile.availability}
              onChange={(e) => updateField('availability', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#262622] bg-[#0a0a09] px-3.5 py-2.5 text-sm text-[#f1f0ea]"
            />
          </div>

          <div>
            <label htmlFor="work_auth" className="block font-mono-code text-xs text-[#d5d4cd]">Work authorization</label>
            <input
              id="work_auth"
              value={profile.work_auth}
              onChange={(e) => updateField('work_auth', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#262622] bg-[#0a0a09] px-3.5 py-2.5 text-sm text-[#f1f0ea]"
            />
          </div>

          <div>
            <label htmlFor="portfolio_url" className="block font-mono-code text-xs text-[#d5d4cd]">Portfolio / website URL</label>
            <input
              id="portfolio_url"
              type="url"
              value={profile.portfolio_url}
              onChange={(e) => updateField('portfolio_url', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#262622] bg-[#0a0a09] px-3.5 py-2.5 text-sm text-[#f1f0ea]"
            />
          </div>

          <div>
            <label htmlFor="resume_url" className="block font-mono-code text-xs text-[#d5d4cd]">Resume PDF URL</label>
            <input
              id="resume_url"
              type="url"
              value={profile.resume_url}
              onChange={(e) => updateField('resume_url', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#262622] bg-[#0a0a09] px-3.5 py-2.5 text-sm text-[#f1f0ea]"
            />
          </div>

          <div>
            <label htmlFor="github_url" className="block font-mono-code text-xs text-[#d5d4cd]">GitHub URL</label>
            <input
              id="github_url"
              type="url"
              value={profile.github_url}
              onChange={(e) => updateField('github_url', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#262622] bg-[#0a0a09] px-3.5 py-2.5 text-sm text-[#f1f0ea]"
            />
          </div>
        </div>

        <div className="mt-6">
          <p className="font-mono-code text-xs text-[#d5d4cd]">Target startup sectors</p>
          <div className="mt-2.5 flex flex-wrap gap-2">
            {DOMAIN_OPTIONS.map((d) => {
              const active = profile.target_domains.includes(d);
              return (
                <button
                  key={d}
                  type="button"
                  aria-pressed={active}
                  onClick={() => toggleDomain(d)}
                  className={`rounded-full border px-3.5 py-1.5 font-mono-code text-xs transition ${
                    active
                      ? 'border-[#f1f0ea] bg-[#f1f0ea] text-[#0a0a09]'
                      : 'border-[#262622] bg-[#0a0a09] text-[#9e9d95] hover:border-[#3a3a34] hover:text-[#f1f0ea]'
                  }`}
                >
                  {d}
                </button>
              );
            })}
          </div>
        </div>
      </section>

      {/* AI Resume Extractor */}
      <section className="rounded-2xl border border-[#262622] bg-[#121210] p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-mono-code text-xs uppercase tracking-widest text-[#9e9d95]">
            02 · Verified Proof Bank (Zero-Hallucination Guardrail)
          </h2>
          <span className="font-mono-code text-[11px] text-[#7ee28c]">AI may only cite facts listed here</span>
        </div>

        <div className="mt-4 rounded-xl border border-[#262622] bg-[#0a0a09] p-4">
          <label htmlFor="resume-paste" className="block font-mono-code text-xs text-[#d5d4cd]">
            Paste resume bullets or GitHub bio to auto-extract proof items
          </label>
          <textarea
            id="resume-paste"
            rows={4}
            value={resumePaste}
            onChange={(e) => setResumePaste(e.target.value)}
            placeholder="e.g. Co-founded Tourfly B2B SaaS ($6K MRR, 5 paying clients)…"
            className="mt-2 w-full rounded-lg border border-[#262622] bg-[#121210] p-3 text-sm text-[#f1f0ea] placeholder:text-[#6c6b64]"
          />
          <div className="mt-3 flex justify-end">
            <button
              type="button"
              disabled={extracting}
              onClick={handleExtract}
              className="inline-flex items-center gap-2 rounded-lg border border-[#3a3a34] bg-[#191916] px-4 py-2 font-mono-code text-xs text-[#f1f0ea] hover:border-[#9e9d95]"
            >
              <Sparkles className="h-3.5 w-3.5 text-[#f7c96e]" aria-hidden="true" />
              {extracting ? 'Extracting…' : 'Extract proof items'}
            </button>
          </div>
        </div>

        <div className="mt-5 space-y-3">
          {profile.proof_items.map((item, idx) => (
            <div key={item.id} className="rounded-xl border border-[#262622] bg-[#0a0a09] p-4">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono-code text-[11px] text-[#9e9d95]">Proof #{idx + 1}</span>
                <button
                  type="button"
                  onClick={() => removeProof(item.id)}
                  aria-label={`Remove proof item ${item.title || idx + 1}`}
                  className="inline-flex items-center gap-1 rounded-md px-2 py-1 font-mono-code text-[11px] text-[#9e9d95] hover:bg-[#191916] hover:text-[#ff917a]"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" /> Remove
                </button>
              </div>
              <div className="mt-3 grid gap-3 sm:grid-cols-3">
                <input
                  aria-label="Category"
                  placeholder="Category (e.g. Founder, ML)"
                  value={item.category}
                  onChange={(e) => updateProof(item.id, { category: e.target.value })}
                  className="rounded-lg border border-[#262622] bg-[#121210] px-3 py-2 font-mono-code text-xs text-[#f1f0ea]"
                />
                <input
                  aria-label="Project or role title"
                  placeholder="Title (e.g. Tourfly)"
                  value={item.title}
                  onChange={(e) => updateProof(item.id, { title: e.target.value })}
                  className="rounded-lg border border-[#262622] bg-[#121210] px-3 py-2 text-sm text-[#f1f0ea]"
                />
                <input
                  aria-label="Quantified metric"
                  placeholder="Metric (e.g. $6K MRR, 90% faster)"
                  value={item.metric}
                  onChange={(e) => updateProof(item.id, { metric: e.target.value })}
                  className="rounded-lg border border-[#262622] bg-[#121210] px-3 py-2 font-mono-code text-xs text-[#7ee28c]"
                />
              </div>
              <textarea
                aria-label="Description"
                rows={2}
                placeholder="1–2 factual sentences explaining what you shipped and the real outcome."
                value={item.description}
                onChange={(e) => updateProof(item.id, { description: e.target.value })}
                className="mt-2.5 w-full rounded-lg border border-[#262622] bg-[#121210] px-3 py-2 text-sm text-[#d5d4cd]"
              />
            </div>
          ))}
        </div>

        <button
          type="button"
          onClick={addProof}
          className="mt-4 inline-flex items-center gap-1.5 rounded-lg border border-dashed border-[#3a3a34] px-4 py-2 font-mono-code text-xs text-[#d5d4cd] hover:border-[#9e9d95] hover:text-[#f1f0ea]"
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" /> Add proof item
        </button>
      </section>

      <div className="flex flex-wrap items-center justify-between gap-4">
        <p className="font-mono-code text-xs text-[#9e9d95]">
          Changes apply immediately to your hosted /for pages and all future generated batches.
        </p>
        <button
          type="submit"
          disabled={saving}
          className="inline-flex min-h-11 items-center rounded-xl bg-[#f1f0ea] px-6 py-2.5 font-mono-code text-xs font-medium text-[#0a0a09] hover:bg-white"
        >
          {saving ? 'Saving…' : 'Save Proof Bank & Open Queue →'}
        </button>
      </div>
    </form>
  );
}
