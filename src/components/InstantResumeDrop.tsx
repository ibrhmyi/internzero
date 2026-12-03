'use client';

import { useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import { ArrowRight, FileText, Upload } from 'lucide-react';
import { withBase } from '@/lib/base-path';
import { saveLocalDemo } from '@/lib/demo-client';

export function InstantResumeDrop() {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [showPaste, setShowPaste] = useState(false);
  const [pasteText, setPasteText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function processFormData(body: FormData | string, isJson = false) {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(withBase('/api/resume/parse'), {
        method: 'POST',
        headers: isJson ? { 'Content-Type': 'application/json' } : undefined,
        body,
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || 'Could not parse resume');
        return;
      }
      if (data.profile && Array.isArray(data.items)) {
        saveLocalDemo(data.profile, data.items);
        router.push('/app?welcome=1');
      }
    } catch {
      setError('Network error parsing resume.');
    } finally {
      setLoading(false);
    }
  }

  function handleFile(file: File | undefined | null) {
    if (!file) return;
    const form = new FormData();
    form.append('file', file);
    processFormData(form);
  }

  function handlePasteSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (pasteText.trim().length < 25) {
      setError('Paste at least 2–3 lines from your resume or GitHub bio.');
      return;
    }
    processFormData(JSON.stringify({ text: pasteText }), true);
  }

  return (
    <div className="mt-7 max-w-2xl rounded-xl border border-[#e6e3db] bg-white p-4 shadow-2xs">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFile(e.dataTransfer.files?.[0]);
        }}
        className={`flex flex-col items-start justify-between gap-4 rounded-lg border border-dashed p-4 transition sm:flex-row sm:items-center ${
          dragging ? 'border-[#f26522] bg-[#fff7ed]' : 'border-[#cfcbc0] bg-[#fbfaf8]'
        }`}
      >
        <div className="flex items-start gap-3">
          <span className="mt-0.5 inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-[#e6e3db] bg-white text-[#f26522]">
            <FileText className="h-4 w-4" aria-hidden="true" />
          </span>
          <div>
            <p className="text-sm font-semibold text-[#141413]">
              Drop your PDF resume — get 3 tailored founder pitches in 10s
            </p>
            <p className="mt-0.5 font-mono-code text-[11px] text-[#696862]">
              No signup required · extracts your Proof Bank + generates your first 3 /for briefs
            </p>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.txt,.md,application/pdf,text/plain"
            className="hidden"
            onChange={(e) => handleFile(e.target.files?.[0])}
          />
          <button
            type="button"
            disabled={loading}
            onClick={() => inputRef.current?.click()}
            className="inline-flex min-h-9 items-center gap-1.5 rounded-lg bg-[#f26522] px-4 py-2 text-xs font-medium text-white shadow-2xs hover:bg-[#d95314] disabled:opacity-60"
          >
            <Upload className="h-3.5 w-3.5" aria-hidden="true" />
            {loading ? 'Building your pitches…' : 'Upload PDF'}
          </button>
        </div>
      </div>

      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 px-1">
        <button
          type="button"
          onClick={() => setShowPaste((v) => !v)}
          className="font-mono-code text-[11px] text-[#696862] underline underline-offset-4 hover:text-[#141413]"
        >
          {showPaste ? 'Hide text input' : 'Or paste 3 resume bullets instead'}
        </button>
        <button
          type="button"
          onClick={() => router.push('/app')}
          className="inline-flex items-center gap-1 font-mono-code text-[11px] font-medium text-[#141413] hover:text-[#f26522]"
        >
          Or browse sample queue <ArrowRight className="h-3 w-3" aria-hidden="true" />
        </button>
      </div>

      {showPaste && (
        <form onSubmit={handlePasteSubmit} className="mt-3 space-y-2.5 border-t border-[#efede7] pt-3">
          <label htmlFor="hero-resume-paste" className="visually-hidden">Paste resume bullets</label>
          <textarea
            id="hero-resume-paste"
            rows={3}
            value={pasteText}
            onChange={(e) => setPasteText(e.target.value)}
            placeholder="Alex Chen · CS @ UC Berkeley&#10;- Built distributed cache in Rust cutting p99 latency by 62%&#10;- Interned at Stripe on Checkout webhooks (Python, TypeScript, Postgres)"
            className="w-full rounded-lg border border-[#e6e3db] bg-[#fbfaf8] p-3 text-xs text-[#141413] placeholder:text-[#9a9890]"
          />
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#141413] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#2b2a28] disabled:opacity-60"
            >
              {loading ? 'Generating…' : 'Generate my 3 founder pitches →'}
            </button>
          </div>
        </form>
      )}

      {error && (
        <p role="alert" className="mt-2.5 rounded-lg border border-red-200 bg-red-50 px-3 py-2 font-mono-code text-xs text-red-700">
          {error}
        </p>
      )}
    </div>
  );
}
