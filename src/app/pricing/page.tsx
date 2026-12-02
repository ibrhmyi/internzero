import Link from 'next/link';
import { PricingGrid } from '@/components/PricingGrid';
import { getActiveWorkspace } from '@/lib/store';

export const dynamic = 'force-dynamic';

export default async function PricingPage() {
  const ws = await getActiveWorkspace();

  return (
    <div className="min-h-dvh bg-[#0a0a09] text-[#f1f0ea]">
      <header className="border-b border-[#262622]">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link href="/" className="font-serif-display text-2xl">jobhunter</Link>
          <div className="flex items-center gap-3">
            <Link href="/onboarding" className="font-mono-code text-xs text-[#9e9d95] hover:text-[#f1f0ea]">
              Proof Bank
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

      <main className="mx-auto max-w-6xl px-6 py-16">
        <div className="max-w-2xl">
          <p className="font-mono-code text-xs uppercase tracking-widest text-[#9e9d95]">Pricing &amp; Plans</p>
          <h1 className="mt-2 font-serif-display text-5xl">Pick your pace to 100 founder pitches.</h1>
          <p className="mt-3 text-base text-[#b8b7af]">
            {ws.mode === 'demo'
              ? 'Running in local Demo Mode — clicking any paid plan instantly switches your local entitlement so you can test Pro & Offer Sprint features right now.'
              : 'Cancel anytime in one click from the billing portal. Offer Sprint is a single one-time payment.'}
          </p>
        </div>

        <div className="mt-10">
          <PricingGrid currentPlan={ws.profile.plan} />
        </div>

        <section className="mt-16 grid gap-6 border-t border-[#262622] pt-12 md:grid-cols-3">
          <div>
            <h2 className="font-mono-code text-xs uppercase tracking-widest text-[#f1f0ea]">Does it auto-send spam?</h2>
            <p className="mt-2 text-sm text-[#b8b7af]">
              Never. Jobhunter prepares every email, LinkedIn note, and /for pitch page—and saves Gmail drafts on Pro—so
              you send each one yourself with 100% deliverability.
            </p>
          </div>
          <div>
            <h2 className="font-mono-code text-xs uppercase tracking-widest text-[#f1f0ea]">What about F-1 CPT / OPT?</h2>
            <p className="mt-2 text-sm text-[#b8b7af]">
              Set your exact work authorization once in your Proof Bank. Every email states it cleanly in one line so
              seed-stage founders know there&apos;s zero sponsorship friction.
            </p>
          </div>
          <div>
            <h2 className="font-mono-code text-xs uppercase tracking-widest text-[#f1f0ea]">Why a 90-day Offer Sprint?</h2>
            <p className="mt-2 text-sm text-[#b8b7af]">
              Most students land their offer within 4–8 weeks. Pay $99 once for full Pro access (10/day + white-label
              pages + Gmail drafts) and never worry about forgetting to cancel.
            </p>
          </div>
        </section>
      </main>
    </div>
  );
}
