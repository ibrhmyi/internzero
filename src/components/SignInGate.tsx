'use client';

import { useState } from 'react';
import { WarmdoorLogo } from '@/components/BrandMark';
import { withBase } from '@/lib/base-path';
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
        redirectTo: `${window.location.origin}${withBase('/api/auth/callback?next=/app')}`,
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
    <div className="flex min-h-dvh items-center justify-center bg-[#fbfaf8] px-5 text-[#141413]">
      <div className="w-full max-w-md rounded-xl border border-[#e6e3db] bg-white p-8 text-center shadow-sm">
        <div className="flex justify-center">
          <WarmdoorLogo />
        </div>
        <h1 className="mt-5 text-2xl font-semibold tracking-[-0.03em]">Sign in to your outreach queue</h1>
        <p className="mt-2 text-sm text-[#52514d]">
          Start free with 3 freshly funded startups, your verified Proof Bank, and hosted /for founder briefs.
        </p>
        {error && (
          <p role="alert" className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 font-mono-code text-xs text-red-700">
            {error}
          </p>
        )}
        <button
          type="button"
          disabled={loading}
          onClick={signInWithGoogle}
          className="mt-6 inline-flex min-h-11 w-full items-center justify-center rounded-lg bg-[#f26522] px-4 py-2.5 text-sm font-medium text-white hover:bg-[#d95314] disabled:opacity-60"
        >
          {loading ? 'Redirecting to Google…' : 'Continue with Google →'}
        </button>
      </div>
    </div>
  );
}
