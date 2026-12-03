import Link from 'next/link';
import { WarmdoorLogo } from '@/components/BrandMark';
import { OnboardingForm } from '@/components/OnboardingForm';
import { getActiveWorkspace } from '@/lib/store';

export const dynamic = 'force-dynamic';

export default async function OnboardingPage() {
  const ws = await getActiveWorkspace();

  return (
    <div className="min-h-dvh bg-[#fbfaf8] text-[#141413]">
      <header className="border-b border-[#e6e3db] bg-white">
        <div className="mx-auto flex max-w-4xl items-center justify-between px-5 py-3.5">
          <WarmdoorLogo />
          <div className="flex items-center gap-3">
            <Link href="/pricing" className="text-xs font-medium text-[#696862] hover:text-[#141413]">
              Pricing
            </Link>
            <Link
              href="/app"
              className="rounded-lg bg-[#141413] px-3.5 py-1.5 text-xs font-medium text-white hover:bg-[#2b2a28]"
            >
              Back to Queue
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-5 py-12">
        <p className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#f26522]">Profile &amp; Proof Bank</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
          Every pitch stays 100% grounded in your real work.
        </h1>
        <p className="mt-2.5 max-w-2xl text-sm leading-relaxed text-[#52514d]">
          Set your logistics and quantified proof once. Warmdoor matches the top 1–2 proof points to each startup and
          hosts your custom <code className="rounded bg-[#f4f2ec] px-1.5 py-0.5 font-mono-code text-xs text-[#141413]">/u/{ws.profile.handle}/for/&lt;company&gt;</code> briefs.
        </p>

        <div className="mt-8">
          <OnboardingForm initialProfile={ws.profile} />
        </div>
      </main>
    </div>
  );
}
