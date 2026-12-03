'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Plus, Sparkles, Trash2 } from 'lucide-react';
import { withBase } from '@/lib/base-path';
import { loadLocalDemo, saveLocalDemo } from '@/lib/demo-client';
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

  useEffect(() => {
    const saved = loadLocalDemo();
    if (saved?.profile) setProfile(saved.profile);
  }, []);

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
      const res = await fetch(withBase('/api/proof/extract'), {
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
        setStatus({ kind: 'ok', msg: `Extracted ${data.items.length} grounded proof items. Verify every number before saving.` });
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
      const res = await fetch(withBase('/api/profile'), {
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
      const existing = loadLocalDemo();
      if (existing) {
        saveLocalDemo({ ...profile, proof_items: validProof }, existing.items);
      }
      setStatus({ kind: 'ok', msg: 'Proof Bank saved. Opening your queue…' });
      router.push('/app');
      router.refresh();
    } catch {
      setStatus({ kind: 'err', msg: 'Network error saving profile.' });
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-8">
      {status && (
        <div
          role={status.kind === 'err' ? 'alert' : 'status'}
          className={`rounded-lg border px-4 py-3 text-xs font-medium ${
            status.kind === 'err'
              ? 'border-red-200 bg-red-50 text-red-700'
              : 'border-[#bbf7d0] bg-[#ecfdf5] text-[#15803d]'
          }`}
        >
          {status.msg}
        </div>
      )}

      {/* Identity & Public Handle */}
      <section className="rounded-xl border border-[#e6e3db] bg-white p-6 shadow-2xs">
        <h2 className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#f26522]">
          01 · Identity &amp; Logistics
        </h2>
        <div className="mt-5 grid gap-5 md:grid-cols-2">
          <div>
            <label htmlFor="full_name" className="block text-xs font-medium text-[#141413]">Full name</label>
            <input
              id="full_name"
              required
              autoComplete="name"
              value={profile.full_name}
              onChange={(e) => updateField('full_name', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#e6e3db] bg-[#fbfaf8] px-3 py-2 text-sm text-[#141413]"
            />
            <p className="field-error">Please enter your full name.</p>
          </div>

          <div>
            <label htmlFor="email" className="block text-xs font-medium text-[#141413]">Outreach email</label>
            <span id="email-hint" className="mt-0.5 block font-mono-code text-[11px] text-[#696862]">
              Used for reply-to CTA on your /for briefs
            </span>
            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              aria-describedby="email-hint"
              value={profile.email}
              onChange={(e) => updateField('email', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#e6e3db] bg-[#fbfaf8] px-3 py-2 text-sm text-[#141413]"
            />
            <p className="field-error">Enter a valid email address like you@university.edu.</p>
          </div>

          <div>
            <label htmlFor="handle" className="block text-xs font-medium text-[#141413]">Public brief handle</label>
            <span id="handle-hint" className="mt-0.5 block font-mono-code text-[11px] text-[#696862]">
              Hosted at iyildiz.me/warmdoor/u/{profile.handle || 'handle'}/for/&lt;company&gt;
            </span>
            <input
              id="handle"
              required
              pattern="[a-z0-9-]{2,32}"
              aria-describedby="handle-hint"
              value={profile.handle}
              onChange={(e) => updateField('handle', e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, ''))}
              className="field-input mt-1.5 w-full rounded-lg border border-[#e6e3db] bg-[#fbfaf8] px-3 py-2 font-mono-code text-sm text-[#141413]"
            />
            <p className="field-error">Use 2–32 lowercase letters, numbers, or dashes.</p>
          </div>

          <div>
            <label htmlFor="school" className="block text-xs font-medium text-[#141413]">University &amp; major</label>
            <input
              id="school"
              value={profile.school}
              onChange={(e) => updateField('school', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#e6e3db] bg-[#fbfaf8] px-3 py-2 text-sm text-[#141413]"
            />
          </div>

          <div>
            <label htmlFor="location" className="block text-xs font-medium text-[#141413]">Target city / HQ</label>
            <input
              id="location"
              value={profile.location}
              onChange={(e) => updateField('location', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#e6e3db] bg-[#fbfaf8] px-3 py-2 text-sm text-[#141413]"
            />
          </div>

          <div>
            <label htmlFor="availability" className="block text-xs font-medium text-[#141413]">Availability</label>
            <input
              id="availability"
              value={profile.availability}
              onChange={(e) => updateField('availability', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#e6e3db] bg-[#fbfaf8] px-3 py-2 text-sm text-[#141413]"
            />
          </div>

          <div>
            <label htmlFor="work_auth" className="block text-xs font-medium text-[#141413]">Work authorization</label>
            <input
              id="work_auth"
              value={profile.work_auth}
              onChange={(e) => updateField('work_auth', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#e6e3db] bg-[#fbfaf8] px-3 py-2 text-sm text-[#141413]"
            />
          </div>

          <div>
            <label htmlFor="portfolio_url" className="block text-xs font-medium text-[#141413]">Portfolio / website URL</label>
            <input
              id="portfolio_url"
              type="url"
              value={profile.portfolio_url}
              onChange={(e) => updateField('portfolio_url', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#e6e3db] bg-[#fbfaf8] px-3 py-2 text-sm text-[#141413]"
            />
          </div>

          <div>
            <label htmlFor="resume_url" className="block text-xs font-medium text-[#141413]">Resume PDF URL</label>
            <input
              id="resume_url"
              type="url"
              value={profile.resume_url}
              onChange={(e) => updateField('resume_url', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#e6e3db] bg-[#fbfaf8] px-3 py-2 text-sm text-[#141413]"
            />
          </div>

          <div>
            <label htmlFor="github_url" className="block text-xs font-medium text-[#141413]">GitHub URL</label>
            <input
              id="github_url"
              type="url"
              value={profile.github_url}
              onChange={(e) => updateField('github_url', e.target.value)}
              className="field-input mt-1.5 w-full rounded-lg border border-[#e6e3db] bg-[#fbfaf8] px-3 py-2 text-sm text-[#141413]"
            />
          </div>
        </div>

        <div className="mt-6">
          <p className="text-xs font-medium text-[#141413]">Target startup sectors</p>
          <div className="mt-2.5 flex flex-wrap gap-2">
            {DOMAIN_OPTIONS.map((d) => {
              const active = profile.target_domains.includes(d);
              return (
                <button
                  key={d}
                  type="button"
                  aria-pressed={active}
                  onClick={() => toggleDomain(d)}
                  className={`rounded-full border px-3 py-1.5 font-mono-code text-xs transition ${
                    active
                      ? 'border-[#141413] bg-[#141413] text-white'
                      : 'border-[#e6e3db] bg-[#fbfaf8] text-[#52514d] hover:border-[#cfcbc0] hover:text-[#141413]'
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
      <section className="rounded-xl border border-[#e6e3db] bg-white p-6 shadow-2xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#f26522]">
            02 · Verified Proof Bank
          </h2>
          <span className="rounded-full border border-[#bbf7d0] bg-[#ecfdf5] px-2.5 py-0.5 font-mono-code text-[11px] font-medium text-[#15803d]">
            AI strictly locked to these facts
          </span>
        </div>

        <div className="mt-4 rounded-lg border border-[#e6e3db] bg-[#fbfaf8] p-4">
          <label htmlFor="resume-paste" className="block text-xs font-medium text-[#141413]">
            Paste resume bullets or GitHub bio to auto-extract quantified proof
          </label>
          <textarea
            id="resume-paste"
            rows={4}
            value={resumePaste}
            onChange={(e) => setResumePaste(e.target.value)}
            placeholder="e.g. Co-founded Tourfly B2B SaaS ($6K MRR, 5 paying clients)…"
            className="mt-2 w-full rounded-lg border border-[#e6e3db] bg-white p-3 text-sm text-[#141413] placeholder:text-[#9a9890]"
          />
          <div className="mt-3 flex justify-end">
            <button
              type="button"
              disabled={extracting}
              onClick={handleExtract}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#cfcbc0] bg-white px-3.5 py-2 text-xs font-medium text-[#141413] hover:border-[#141413]"
            >
              <Sparkles className="h-3.5 w-3.5 text-[#f26522]" aria-hidden="true" />
              {extracting ? 'Extracting…' : 'Extract proof items'}
            </button>
          </div>
        </div>

        <div className="mt-5 space-y-3">
          {profile.proof_items.map((item, idx) => (
            <div key={item.id} className="rounded-lg border border-[#e6e3db] bg-[#fbfaf8] p-4">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono-code text-[11px] text-[#696862]">Proof #{idx + 1}</span>
                <button
                  type="button"
                  onClick={() => removeProof(item.id)}
                  aria-label={`Remove proof item ${item.title || idx + 1}`}
                  className="inline-flex items-center gap-1 rounded px-2 py-1 font-mono-code text-[11px] text-[#696862] hover:bg-red-50 hover:text-red-700"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" /> Remove
                </button>
              </div>
              <div className="mt-2.5 grid gap-2.5 sm:grid-cols-3">
                <input
                  aria-label="Category"
                  placeholder="Category (Founder, ML)"
                  value={item.category}
                  onChange={(e) => updateProof(item.id, { category: e.target.value })}
                  className="rounded-lg border border-[#e6e3db] bg-white px-3 py-2 font-mono-code text-xs text-[#141413]"
                />
                <input
                  aria-label="Project or role title"
                  placeholder="Title (e.g. Tourfly)"
                  value={item.title}
                  onChange={(e) => updateProof(item.id, { title: e.target.value })}
                  className="rounded-lg border border-[#e6e3db] bg-white px-3 py-2 text-sm font-medium text-[#141413]"
                />
                <input
                  aria-label="Quantified metric"
                  placeholder="Metric (e.g. $6K MRR)"
                  value={item.metric}
                  onChange={(e) => updateProof(item.id, { metric: e.target.value })}
                  className="rounded-lg border border-[#e6e3db] bg-white px-3 py-2 font-mono-code text-xs font-medium text-[#15803d]"
                />
              </div>
              <textarea
                aria-label="Description"
                rows={2}
                placeholder="1–2 factual sentences explaining what you shipped and the outcome."
                value={item.description}
                onChange={(e) => updateProof(item.id, { description: e.target.value })}
                className="mt-2.5 w-full rounded-lg border border-[#e6e3db] bg-white px-3 py-2 text-sm text-[#3d3c39]"
              />
            </div>
          ))}
        </div>

        <button
          type="button"
          onClick={addProof}
          className="mt-4 inline-flex items-center gap-1.5 rounded-lg border border-dashed border-[#cfcbc0] px-4 py-2 text-xs font-medium text-[#3d3c39] hover:border-[#141413] hover:text-[#141413]"
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" /> Add proof item
        </button>
      </section>

      <div className="flex flex-wrap items-center justify-between gap-4">
        <p className="font-mono-code text-xs text-[#696862]">
          Applies immediately to your hosted /for briefs and future startup matches.
        </p>
        <button
          type="submit"
          disabled={saving}
          className="inline-flex min-h-11 items-center rounded-lg bg-[#f26522] px-6 py-2.5 text-sm font-medium text-white shadow-xs hover:bg-[#d95314]"
        >
          {saving ? 'Saving…' : 'Save Proof Bank & Open Queue →'}
        </button>
      </div>
    </form>
  );
}
