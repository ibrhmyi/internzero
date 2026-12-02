'use client';

import { useState } from 'react';
import Link from 'next/link';
import { createSupabaseBrowser } from '@/lib/supabase/client';

export function SignInGate() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function signInWithGoogle() {
    const supabase = createSupabaseBrowser();
    if (!supabase) {
      setError('Supabase is not configured.');
      return;
    }
    setLoading(true);
    setError(null);
    const { error: authErr } = await supabase.auth.signInWithOAuth({
      provider: 'google',
      options: {
        redirectTo: `${window.location.origin}/api/auth/callback?next=/app`,
        scopes: 'https://www.googleapis.com/auth/gmail.compose',
        queryParams: { access_type: 'offline', prompt: 'consent' },
      },
    });
    if (authErr) {
      setError(authErr.message);
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-dvh items-center justify-center bg-[#0a0a09] px-6 text-[#f1f0ea]">
      <div className="w-full max-w-md rounded-2xl border border-[#262622] bg-[#121210] p-8 text-center">
        <Link href="/" className="font-serif-display text-3xl">jobhunter</Link>
        <h1 className="mt-4 font-serif-display text-4xl">Sign in to your outreach queue</h1>
        <p className="mt-3 text-sm text-[#9e9d95]">
          Start free with 3 freshly funded startups, your verified Proof Bank, and hosted /for pitch pages.
        </p>
        {error && (
          <p role="alert" className="mt-4 rounded-lg border border-[#ff917a]/40 bg-[#ff917a]/10 p-3 font-mono-code text-xs text-[#ff917a]">
            {error}
          </p>
        )}
        <button
          type="button"
          disabled={loading}
          onClick={signInWithGoogle}
          className="mt-6 inline-flex min-h-11 w-full items-center justify-center rounded-xl bg-[#f1f0ea] px-4 py-2.5 font-mono-code text-xs font-medium text-[#0a0a09] hover:bg-white disabled:opacity-60"
        >
          {loading ? 'Redirecting to Google…' : 'Continue with Google →'}
        </button>
      </div>
    </div>
  );
}
