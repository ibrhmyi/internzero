import Link from 'next/link';
import { OnboardingForm } from '@/components/OnboardingForm';
import { getActiveWorkspace } from '@/lib/store';

export const dynamic = 'force-dynamic';

export default async function OnboardingPage() {
  const ws = await getActiveWorkspace();

  return (
    <div className="min-h-dvh bg-[#0a0a09] text-[#f1f0ea]">
      <header className="border-b border-[#262622]">
        <div className="mx-auto flex max-w-4xl items-center justify-between px-6 py-4">
          <Link href="/" className="font-serif-display text-2xl">jobhunter</Link>
          <div className="flex items-center gap-3">
            <Link href="/pricing" className="font-mono-code text-xs text-[#9e9d95] hover:text-[#f1f0ea]">
              Pricing
            </Link>
            <Link
              href="/app"
              className="rounded-lg bg-[#f1f0ea] px-4 py-2 font-mono-code text-xs font-medium text-[#0a0a09] hover:bg-white"
            >
              Back to Queue
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-6 py-12">
        <p className="font-mono-code text-xs uppercase tracking-widest text-[#9e9d95]">Profile &amp; Proof Bank</p>
        <h1 className="mt-2 font-serif-display text-4xl sm:text-5xl">
          Every email stays 100% grounded in your real work.
        </h1>
        <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[#b8b7af]">
          Define your logistics and verified proof items once. Jobhunter matches the strongest 1–2 proof points to each
          startup and publishes your personalized <code className="font-mono-code text-[#f1f0ea]">/u/{ws.profile.handle}/for/&lt;company&gt;</code> pages.
        </p>

        <div className="mt-8">
          <OnboardingForm initialProfile={ws.profile} />
        </div>
      </main>
    </div>
  );
}
