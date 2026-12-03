import Link from 'next/link';
import { WarmdoorLogo } from '@/components/BrandMark';
import { PricingGrid } from '@/components/PricingGrid';
import { getActiveWorkspace } from '@/lib/store';

export const dynamic = 'force-dynamic';

export default async function PricingPage() {
  const ws = await getActiveWorkspace();

  return (
    <div className="min-h-dvh bg-[#fbfaf8] text-[#141413]">
      <header className="border-b border-[#e6e3db] bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-3.5">
          <WarmdoorLogo />
          <div className="flex items-center gap-3">
            <Link href="/onboarding" className="text-xs font-medium text-[#696862] hover:text-[#141413]">
              Proof Bank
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

      <main className="mx-auto max-w-6xl px-5 py-14">
        <div className="max-w-2xl">
          <p className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#f26522]">Pricing</p>
          <h1 className="mt-2 text-4xl font-semibold tracking-[-0.03em]">Pick your pace to 100 founder pitches.</h1>
          <p className="mt-3 text-sm leading-relaxed text-[#52514d]">
            {ws.mode === 'demo'
              ? 'Running in Interactive Demo Mode — clicking any paid plan switches your session immediately so you can test Pro & 90-Day Sprint features right now.'
              : 'Cancel anytime in one click. The 90-Day Sprint is a single one-time payment.'}
          </p>
        </div>

        <div className="mt-8">
          <PricingGrid currentPlan={ws.profile.plan} />
        </div>

        <section className="mt-14 grid gap-6 border-t border-[#e6e3db] pt-10 md:grid-cols-3">
          <div>
            <h2 className="text-sm font-semibold text-[#141413]">Does Warmdoor auto-send spam?</h2>
            <p className="mt-2 text-sm leading-relaxed text-[#52514d]">
              Never. Warmdoor prepares every email, LinkedIn note, and /for brief—and saves Gmail drafts on Pro—so you
              send each note yourself with clean deliverability.
            </p>
          </div>
          <div>
            <h2 className="text-sm font-semibold text-[#141413]">How does F-1 CPT / OPT work?</h2>
            <p className="mt-2 text-sm leading-relaxed text-[#52514d]">
              Add your work authorization once in your Proof Bank. Every email states it in one clear line so early
              founders know there&apos;s zero sponsorship hurdle.
            </p>
          </div>
          <div>
            <h2 className="text-sm font-semibold text-[#141413]">Why a 90-Day Sprint pass?</h2>
            <p className="mt-2 text-sm leading-relaxed text-[#52514d]">
              Most students sign an offer within 4–8 weeks. Pay $99 once for full Pro access (10/day + white-label
              briefs + Gmail drafts) with zero recurring bill.
            </p>
          </div>
        </section>
      </main>
    </div>
  );
}
