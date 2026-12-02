import Link from 'next/link';
import { ArrowRight, CheckCircle2, Mail, ShieldCheck, Sparkles, Zap } from 'lucide-react';
import { PricingGrid } from '@/components/PricingGrid';

export default function LandingPage() {
  return (
    <div className="min-h-dvh bg-[#0a0a09] text-[#f1f0ea]">
      <header className="sticky top-0 z-30 border-b border-[#262622] bg-[#0a0a09]/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link href="/" className="flex items-baseline gap-2.5">
            <span className="font-serif-display text-2xl tracking-tight">jobhunter</span>
            <span className="rounded-full border border-[#262622] bg-[#121210] px-2 py-0.5 font-mono-code text-[10px] uppercase tracking-wider text-[#9e9d95]">
              for CS & SWE
            </span>
          </Link>
          <nav className="hidden items-center gap-7 font-mono-code text-xs text-[#9e9d95] md:flex" aria-label="Primary">
            <a href="#how" className="hover:text-[#f1f0ea]">How it works</a>
            <a href="#preview" className="hover:text-[#f1f0ea]">Live pitch page</a>
            <a href="#pricing" className="hover:text-[#f1f0ea]">Pricing</a>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              href="/onboarding"
              className="hidden rounded-lg border border-[#262622] px-3.5 py-2 font-mono-code text-xs text-[#d5d4cd] hover:border-[#3a3a34] hover:text-[#f1f0ea] sm:inline-flex"
            >
              Proof Bank
            </Link>
            <Link
              href="/app"
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#f1f0ea] px-4 py-2 font-mono-code text-xs font-medium text-[#0a0a09] hover:bg-white"
            >
              Open Queue <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Hero */}
        <section className="mx-auto max-w-6xl px-6 pb-20 pt-20 md:pt-28">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-[#262622] bg-[#121210] px-3 py-1 font-mono-code text-[11px] text-[#d5d4cd]">
              <span className="h-1.5 w-1.5 rounded-full bg-[#7ee28c]" aria-hidden="true" />
              Built for Seed–Series C startup internships & new-grad offers
            </div>
            <h1 className="mt-7 font-serif-display text-5xl leading-[1.03] tracking-tight text-[#f1f0ea] sm:text-7xl">
              Stop applying into portals. Pitch 100 founders directly.
            </h1>
            <p className="mt-6 max-w-2xl text-lg leading-relaxed text-[#b8b7af]">
              Every day, Jobhunter finds freshly funded startups matching your stack, verifies founder contacts, writes a
              strictly factual 110-word email, and publishes a bespoke <code className="font-mono-code text-[#f1f0ea]">/for/&lt;company&gt;</code> pitch
              page with a concrete first-project idea. You send in 60 seconds.
            </p>
            <div className="mt-9 flex flex-wrap items-center gap-3.5">
              <Link
                href="/app"
                className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-[#f1f0ea] px-6 py-3 font-mono-code text-xs font-medium text-[#0a0a09] hover:bg-white"
              >
                Try interactive demo (3 free startups) <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                href="/u/ibrahim/for/vuon"
                className="inline-flex min-h-12 items-center gap-2 rounded-xl border border-[#3a3a34] bg-[#121210] px-5 py-3 font-mono-code text-xs text-[#f1f0ea] hover:border-[#9e9d95]"
              >
                Inspect a live /for pitch page ↗
              </Link>
            </div>
            <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 font-mono-code text-xs text-[#9e9d95]">
              <span className="inline-flex items-center gap-1.5"><ShieldCheck className="h-3.5 w-3.5 text-[#7ee28c]" /> Zero hallucinated metrics</span>
              <span className="inline-flex items-center gap-1.5"><Mail className="h-3.5 w-3.5 text-[#7db8ff]" /> Human-in-the-loop (no spam bans)</span>
              <span className="inline-flex items-center gap-1.5"><Zap className="h-3.5 w-3.5 text-[#f7c96e]" /> CPT / OPT friendly templates</span>
            </div>
          </div>

          {/* Product Preview Split */}
          <div id="preview" className="mt-16 grid gap-5 lg:grid-cols-12">
            <div className="rounded-2xl border border-[#262622] bg-[#121210] p-6 lg:col-span-7">
              <div className="flex items-center justify-between border-b border-[#262622] pb-4">
                <div>
                  <p className="font-mono-code text-[11px] uppercase tracking-widest text-[#9e9d95]">Daily 1-minute queue</p>
                  <h2 className="mt-1 font-serif-display text-3xl">Vuon</h2>
                </div>
                <span className="rounded-full border border-[#7ee28c]/50 px-3 py-1 font-mono-code text-[11px] text-[#7ee28c]">
                  ● ready
                </span>
              </div>
              <p className="mt-4 text-sm text-[#c9c8c0]">
                Verification and guardrail layer checking enterprise AI agent queries against official metric definitions.
                Seed · $10M co-led by Nat Friedman &amp; Daniel Gross.
              </p>
              <div className="mt-5 rounded-xl border border-[#262622] bg-[#0a0a09] p-4 text-sm leading-relaxed text-[#e6e5de]">
                <p className="mb-2 border-b border-[#262622] pb-2 font-mono-code text-xs text-[#9e9d95]">
                  Subject: <span className="text-[#f1f0ea]">5 minutes? SF intern for Vuon</span>
                </p>
                <p>
                  Hi Will — I want to build at Vuon this summer. Intercepting AI agent queries against real metric
                  definitions before they return wrong numbers is the exact missing piece. I built a Claude plugin that
                  cut orchestrator tokens 90% and co-founded a B2B SaaS to $6K MRR...
                </p>
                <p className="mt-2 font-mono-code text-xs text-[#7db8ff]">
                  I made a one-pager for you: jobhunter.app/u/ibrahim/for/vuon
                </p>
              </div>
              <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
                <span className="font-mono-code text-xs text-[#9e9d95]">112 words · Day 4 &amp; 10 follow-ups queued</span>
                <Link
                  href="/app"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[#f1f0ea] px-4 py-2 font-mono-code text-xs font-medium text-[#0a0a09]"
                >
                  Open in live queue →
                </Link>
              </div>
            </div>

            <div className="flex flex-col justify-between rounded-2xl border border-[#262622] bg-[#161614] p-6 lg:col-span-5">
              <div>
                <div className="flex items-center justify-between">
                  <span className="font-mono-code text-[11px] uppercase tracking-widest text-[#9e9d95]">
                    Auto-hosted pitch page
                  </span>
                  <span className="rounded-full border border-[#3a3a34] px-2.5 py-0.5 font-mono-code text-[10px] text-[#f7c96e]">
                    /u/ibrahim/for/vuon
                  </span>
                </div>
                <h3 className="mt-5 font-serif-display text-3xl leading-tight">
                  Hi Will. I want to build at Vuon this summer.
                </h3>
                <div className="mt-4 grid grid-cols-2 gap-2 font-mono-code text-[11px]">
                  <div className="rounded-lg border border-[#262622] bg-[#0a0a09] p-2.5">
                    <span className="block text-[#9e9d95]">Availability</span>
                    Part-time + Summer &apos;27
                  </div>
                  <div className="rounded-lg border border-[#262622] bg-[#0a0a09] p-2.5">
                    <span className="block text-[#9e9d95]">Work auth</span>
                    F-1 CPT · $0 sponsor
                  </div>
                </div>
                <div className="mt-4 rounded-xl border border-[#3a3a34] bg-[#0a0a09] p-4">
                  <p className="font-mono-code text-[10px] uppercase tracking-widest text-[#9e9d95]">
                    03 · First 2-week project idea
                  </p>
                  <p className="mt-1.5 text-sm font-medium text-[#f1f0ea]">Adversarial SQL-agent failure suite</p>
                  <p className="mt-1 text-xs leading-relaxed text-[#b8b7af]">
                    50 subtle metric-drift edge cases comparing raw LLM SQL generation against Vuon-guarded execution.
                  </p>
                </div>
              </div>
              <Link
                href="/u/ibrahim/for/vuon"
                className="mt-5 inline-flex items-center justify-between rounded-xl border border-[#3a3a34] px-4 py-2.5 font-mono-code text-xs text-[#f1f0ea] hover:border-[#9e9d95]"
              >
                <span>View full hosted page</span>
                <span>↗</span>
              </Link>
            </div>
          </div>
        </section>

        {/* How it works */}
        <section id="how" className="border-y border-[#262622] bg-[#10100f] py-20">
          <div className="mx-auto max-w-6xl px-6">
            <p className="font-mono-code text-xs uppercase tracking-widest text-[#9e9d95]">The unfair advantage</p>
            <h2 className="mt-2 font-serif-display text-4xl sm:text-5xl">
              One minute a day. 100 founders who actually reply.
            </h2>
            <div className="mt-12 grid gap-6 md:grid-cols-3">
              {[
                {
                  num: '01',
                  title: 'Lock in your verified Proof Bank',
                  body: 'Paste your resume or GitHub highlights once. Jobhunter extracts quantified proof points—and strictly forbids the AI from inventing a single metric or claim.',
                },
                {
                  num: '02',
                  title: 'Fresh funded startups every day',
                  body: 'Our shared index tracks newly funded Seed–Series C startups (YC, TechCrunch, tier-1 VCs) and matches each founder to your strongest 1–2 proof points + a concrete first-project idea.',
                },
                {
                  num: '03',
                  title: 'Send in 60 seconds, track follow-ups',
                  body: 'Open your Focus Queue (or Gmail Drafts on Pro). Copy, click Mail, hit Mark Sent → Next. Day 4 and Day 10 follow-ups pop up automatically until you book the call.',
                },
              ].map((step) => (
                <div key={step.num} className="rounded-2xl border border-[#262622] bg-[#141412] p-6">
                  <span className="font-mono-code text-xs text-[#7ee28c]">{step.num}</span>
                  <h3 className="mt-3 font-serif-display text-2xl text-[#f1f0ea]">{step.title}</h3>
                  <p className="mt-3 text-sm leading-relaxed text-[#b8b7af]">{step.body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Pricing */}
        <section id="pricing" className="mx-auto max-w-6xl px-6 py-24">
          <div className="max-w-2xl">
            <p className="font-mono-code text-xs uppercase tracking-widest text-[#9e9d95]">Simple pricing</p>
            <h2 className="mt-2 font-serif-display text-4xl sm:text-5xl">
              One internship pays for this 100× over.
            </h2>
            <p className="mt-3 text-base text-[#b8b7af]">
              Start free with 3 real founder pitches. Upgrade monthly—or grab the one-time 90-day Offer Sprint for an
              entire recruiting season.
            </p>
          </div>
          <div className="mt-10">
            <PricingGrid />
          </div>
          <div className="mt-8 flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#262622] bg-[#121210] px-6 py-5">
            <div className="flex items-start gap-3">
              <Sparkles className="mt-0.5 h-5 w-5 text-[#f7c96e]" aria-hidden="true" />
              <div>
                <p className="font-medium text-[#f1f0ea]">Running a CS club, bootcamp, or university career cohort?</p>
                <p className="text-sm text-[#9e9d95]">
                  Cohort plans start at $299/mo for 25 seats with shared startup feeds and advisor analytics.
                </p>
              </div>
            </div>
            <a
              href="mailto:founders@jobhunter.app?subject=Campus%20Cohort%20Seats"
              className="rounded-lg border border-[#3a3a34] px-4 py-2 font-mono-code text-xs text-[#f1f0ea] hover:border-[#9e9d95]"
            >
              Request cohort pricing ↗
            </a>
          </div>
        </section>
      </main>

      <footer className="border-t border-[#262622] py-10">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 font-mono-code text-xs text-[#9e9d95]">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-[#7ee28c]" aria-hidden="true" />
            <span>jobhunter · built for builders who ship</span>
          </div>
          <div className="flex items-center gap-6">
            <Link href="/app" className="hover:text-[#f1f0ea]">Dashboard</Link>
            <Link href="/onboarding" className="hover:text-[#f1f0ea]">Proof Bank</Link>
            <Link href="/pricing" className="hover:text-[#f1f0ea]">Pricing</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
