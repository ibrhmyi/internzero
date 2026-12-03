import Link from 'next/link';
import { ArrowRight, ArrowUpRight, Check, Mail, ShieldCheck, Zap } from 'lucide-react';
import { WarmdoorLogo } from '@/components/BrandMark';
import { PricingGrid } from '@/components/PricingGrid';

export default function LandingPage() {
  return (
    <div className="min-h-dvh bg-[#fbfaf8] text-[#141413]">
      {/* Header */}
      <header className="sticky top-0 z-30 border-b border-[#e6e3db] bg-[#fbfaf8]/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-3.5">
          <WarmdoorLogo showTag />
          <nav className="hidden items-center gap-6 text-[13px] font-medium text-[#696862] md:flex" aria-label="Primary">
            <a href="#workflow" className="hover:text-[#141413]">How it works</a>
            <a href="#example" className="hover:text-[#141413]">Live example</a>
            <a href="#pricing" className="hover:text-[#141413]">Pricing</a>
          </nav>
          <div className="flex items-center gap-2.5">
            <Link
              href="/onboarding"
              className="hidden rounded-lg border border-[#e6e3db] bg-white px-3 py-1.5 text-xs font-medium text-[#3d3c39] hover:border-[#cfcbc0] hover:text-[#141413] sm:inline-flex"
            >
              Proof Bank
            </Link>
            <Link
              href="/app"
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#141413] px-3.5 py-1.5 text-xs font-medium text-white hover:bg-[#2b2a28]"
            >
              Open app <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Hero */}
        <section className="mx-auto max-w-6xl px-5 pb-16 pt-16 md:pt-24">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-[#e6e3db] bg-white px-3 py-1 font-mono-code text-[11px] text-[#52514d] shadow-2xs">
              <span className="h-2 w-2 rounded-full bg-[#f26522]" aria-hidden="true" />
              Founder-direct outreach for CS students &amp; SWE job-seekers
            </div>

            <h1 className="mt-6 text-4xl font-semibold leading-[1.06] tracking-[-0.04em] text-[#141413] sm:text-6xl">
              Skip the 800-applicant portal. Walk through the warm door.
            </h1>

            <p className="mt-5 max-w-2xl text-base leading-relaxed text-[#52514d] sm:text-lg">
              Every morning, Warmdoor matches you with newly funded Seed–Series B startups, finds the founders&apos;
              emails, drafts a strictly factual 110-word note, and hosts a custom{' '}
              <code className="rounded bg-[#f4f2ec] px-1.5 py-0.5 font-mono-code text-[13px] text-[#141413]">
                /for/&lt;company&gt;
              </code>{' '}
              memo with a first-project proposal. You send 10 pitches in 60 seconds.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link
                href="/app"
                className="inline-flex min-h-11 items-center gap-2 rounded-lg bg-[#f26522] px-5 py-2.5 text-sm font-medium text-white shadow-xs transition hover:bg-[#d95314]"
              >
                Try interactive queue (3 free startups) <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                href="/u/ibrahim/for/vuon"
                className="inline-flex min-h-11 items-center gap-1.5 rounded-lg border border-[#cfcbc0] bg-white px-4 py-2.5 text-sm font-medium text-[#141413] hover:border-[#141413]"
              >
                See a live /for brief <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </div>

            <div className="mt-6 flex flex-wrap gap-x-6 gap-y-2 font-mono-code text-xs text-[#696862]">
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="h-3.5 w-3.5 text-[#15803d]" /> Zero hallucinated metrics
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Mail className="h-3.5 w-3.5 text-[#1d4ed8]" /> Saves Gmail drafts (never auto-sends spam)
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Zap className="h-3.5 w-3.5 text-[#f26522]" /> Built-in F-1 CPT / OPT logistics
              </span>
            </div>
          </div>

          {/* Metrics Bar */}
          <div className="mt-14 grid grid-cols-2 gap-3 rounded-xl border border-[#e6e3db] bg-white p-4 sm:grid-cols-4">
            {[
              { k: '110 words', v: 'Tight founder emails — zero AI fluff' },
              { k: '60 sec / day', v: 'Copy, mail, or 1-click Gmail Draft' },
              { k: 'Day 4 & 10', v: 'Automatic follow-up queue built in' },
              { k: '100% factual', v: 'AI locked strictly to your Proof Bank' },
            ].map((m) => (
              <div key={m.k} className="rounded-lg bg-[#fbfaf8] p-3">
                <div className="font-mono-code text-sm font-semibold text-[#141413]">{m.k}</div>
                <div className="mt-0.5 text-xs text-[#696862]">{m.v}</div>
              </div>
            ))}
          </div>

          {/* Live Artifact Split */}
          <div id="example" className="mt-10 grid gap-5 lg:grid-cols-12">
            {/* Email Card */}
            <div className="rounded-xl border border-[#e6e3db] bg-white p-6 shadow-2xs lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#efede7] pb-4">
                <div>
                  <span className="font-mono-code text-[11px] font-medium uppercase tracking-wider text-[#f26522]">
                    01 · What hits the founder&apos;s inbox
                  </span>
                  <h2 className="mt-0.5 text-xl font-semibold tracking-tight text-[#141413]">
                    Vuon <span className="font-normal text-[#696862]">· Seed $10M (Nat Friedman &amp; Daniel Gross)</span>
                  </h2>
                </div>
                <span className="rounded-full border border-[#bbf7d0] bg-[#ecfdf5] px-2.5 py-0.5 font-mono-code text-[11px] font-medium text-[#15803d]">
                  ● ready
                </span>
              </div>

              <div className="mt-4 rounded-lg border border-[#e6e3db] bg-[#fbfaf8] p-4 text-[13.5px] leading-relaxed text-[#262624]">
                <div className="mb-3 flex flex-wrap gap-x-4 gap-y-1 border-b border-[#e6e3db] pb-2.5 font-mono-code text-[11px] text-[#696862]">
                  <span>To: <strong className="text-[#141413]">will@vuon.ai</strong></span>
                  <span>Subject: <strong className="text-[#141413]">5 minutes? SF intern for Vuon</strong></span>
                </div>
                <p>Hi Will,</p>
                <p className="mt-2.5">
                  I want to build at Vuon this summer. Intercepting AI agent data queries against real metric definitions
                  before they return wrong numbers is the exact missing piece, and congrats on the seed round.
                </p>
                <p className="mt-2.5">
                  What I bring: I built coworker, a Claude plugin cutting orchestrator tokens by 90%, and co-founded a
                  B2B SaaS to $6K MRR. I study CS and economics at Minerva.
                </p>
                <p className="mt-2.5 font-mono-code text-xs text-[#f26522]">
                  I made a one-pager for you: iyildiz.me/warmdoor/u/ibrahim/for/vuon
                </p>
                <p className="mt-2.5">
                  Do you have 5 minutes this week or next? I&apos;m in SF and on CPT for summer, so no sponsorship needed.
                </p>
              </div>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                <span className="font-mono-code text-xs text-[#696862]">108 words · 2 follow-ups queued automatically</span>
                <Link
                  href="/app"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[#141413] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#2b2a28]"
                >
                  Try this in the queue <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>

            {/* Hosted /for Memo Preview */}
            <div className="flex flex-col justify-between rounded-xl border border-[#e6e3db] bg-white p-6 shadow-2xs lg:col-span-5">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono-code text-[11px] font-medium uppercase tracking-wider text-[#696862]">
                    02 · Hosted founder brief
                  </span>
                  <span className="rounded bg-[#fff7ed] px-2 py-0.5 font-mono-code text-[11px] font-medium text-[#c2410c]">
                    /u/ibrahim/for/vuon
                  </span>
                </div>

                <h3 className="mt-4 text-2xl font-semibold leading-tight tracking-[-0.03em] text-[#141413]">
                  Hi Will — I want to build at Vuon this summer.
                </h3>

                <div className="mt-4 grid grid-cols-2 gap-2 font-mono-code text-[11px]">
                  <div className="rounded-lg border border-[#efede7] bg-[#fbfaf8] p-2.5">
                    <span className="block text-[#696862]">Availability</span>
                    <span className="font-medium text-[#141413]">Part-time + Summer &apos;27</span>
                  </div>
                  <div className="rounded-lg border border-[#efede7] bg-[#fbfaf8] p-2.5">
                    <span className="block text-[#696862]">Work auth</span>
                    <span className="font-medium text-[#141413]">F-1 CPT ($0 sponsor)</span>
                  </div>
                </div>

                <div className="mt-4 rounded-lg border border-[#fed7aa] bg-[#fffaf6] p-4">
                  <p className="font-mono-code text-[10px] font-medium uppercase tracking-wider text-[#c2410c]">
                    First 2-week project idea
                  </p>
                  <p className="mt-1 text-sm font-semibold text-[#141413]">Adversarial SQL-agent failure suite</p>
                  <p className="mt-1 text-xs leading-relaxed text-[#52514d]">
                    50 metric-drift edge cases (fan-out joins, refunds, timezone cutoffs) benchmarking raw LLM SQL
                    against Vuon-guarded execution.
                  </p>
                </div>
              </div>

              <Link
                href="/u/ibrahim/for/vuon"
                className="mt-5 inline-flex items-center justify-between rounded-lg border border-[#cfcbc0] px-4 py-2 text-xs font-medium text-[#141413] hover:border-[#141413]"
              >
                <span>Open live hosted brief</span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        </section>

        {/* Cold Portal vs Warmdoor */}
        <section id="workflow" className="border-y border-[#e6e3db] bg-white py-20">
          <div className="mx-auto max-w-6xl px-5">
            <div className="max-w-2xl">
              <p className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#f26522]">Why it works</p>
              <h2 className="mt-2 text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                Founders ignore resumes. They reply to builders who did their homework.
              </h2>
            </div>

            <div className="mt-10 grid gap-5 md:grid-cols-3">
              {[
                {
                  step: 'Step 1',
                  title: 'Build your verified Proof Bank',
                  desc: 'Paste your resume or GitHub highlights once. Warmdoor extracts hard numbers and strictly blocks the AI from inventing any metric, title, or claim.',
                },
                {
                  step: 'Step 2',
                  title: 'Daily Seed–Series B startup batches',
                  desc: 'We track freshly funded startups (YC, TechCrunch, top VCs) centrally, pick the ones where your proof fits best, and generate a custom /for brief for each.',
                },
                {
                  step: 'Step 3',
                  title: 'Send in 60 seconds, follow up on Day 4 & 10',
                  desc: 'Use the keyboard-driven Focus Queue or 1-click Gmail Draft sync. You always hit Send yourself—high reply rates, zero spam-folder risk.',
                },
              ].map((item) => (
                <div key={item.step} className="rounded-xl border border-[#e6e3db] bg-[#fbfaf8] p-6">
                  <span className="font-mono-code text-xs font-medium text-[#f26522]">{item.step}</span>
                  <h3 className="mt-2.5 text-lg font-semibold tracking-tight text-[#141413]">{item.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[#52514d]">{item.desc}</p>
                </div>
              ))}
            </div>

            {/* Comparison strip */}
            <div className="mt-8 grid gap-4 md:grid-cols-2">
              <div className="rounded-xl border border-[#e6e3db] bg-[#fbfaf8] p-5">
                <p className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#696862]">
                  Typical job-board grind
                </p>
                <ul className="mt-3 space-y-2 text-sm text-[#696862]" role="list">
                  <li>× Competing with 800+ applicants on LinkedIn Easy Apply</li>
                  <li>× Generic AI cover letters recruiters spot in 2 seconds</li>
                  <li>× Spreadsheet chaos and forgotten follow-ups</li>
                </ul>
              </div>
              <div className="rounded-xl border border-[#141413] bg-white p-5">
                <p className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#f26522]">
                  Warmdoor workflow
                </p>
                <ul className="mt-3 space-y-2 text-sm text-[#141413]" role="list">
                  <li className="flex items-start gap-2">
                    <Check className="mt-0.5 h-4 w-4 shrink-0 text-[#15803d]" /> Direct to Seed–Series B CEOs &amp; CTOs who just raised
                  </li>
                  <li className="flex items-start gap-2">
                    <Check className="mt-0.5 h-4 w-4 shrink-0 text-[#15803d]" /> Dedicated /for/&lt;company&gt; brief with a concrete first-project idea
                  </li>
                  <li className="flex items-start gap-2">
                    <Check className="mt-0.5 h-4 w-4 shrink-0 text-[#15803d]" /> 1-minute daily queue + Day 4 &amp; Day 10 follow-up reminders
                  </li>
                </ul>
              </div>
            </div>
          </div>
        </section>

        {/* Pricing */}
        <section id="pricing" className="mx-auto max-w-6xl px-5 py-20">
          <div className="max-w-2xl">
            <p className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#f26522]">Pricing</p>
            <h2 className="mt-2 text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
              One internship pays for this 100× over.
            </h2>
            <p className="mt-2.5 text-sm leading-relaxed text-[#52514d]">
              Start free with 3 real startups. Upgrade monthly—or pay $99 once for the 90-Day Sprint with full Pro
              access and no recurring charge.
            </p>
          </div>
          <div className="mt-8">
            <PricingGrid />
          </div>
          <div className="mt-6 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#e6e3db] bg-white px-5 py-4">
            <div>
              <p className="text-sm font-semibold text-[#141413]">University CS club, bootcamp, or career cohort?</p>
              <p className="text-xs text-[#696862]">
                Cohort licenses start at $299/mo for 25 seats with shared startup feeds and student tracking.
              </p>
            </div>
            <a
              href="mailto:ibrahim.yildiz@uni.minerva.edu?subject=Warmdoor%20Cohort%20Pricing"
              className="rounded-lg border border-[#cfcbc0] px-3.5 py-2 text-xs font-medium text-[#141413] hover:border-[#141413]"
            >
              Contact for cohorts ↗
            </a>
          </div>
        </section>
      </main>

      <footer className="border-t border-[#e6e3db] bg-white py-8">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 text-xs text-[#696862]">
          <WarmdoorLogo />
          <div className="flex items-center gap-6 font-mono-code">
            <Link href="/app" className="hover:text-[#141413]">Queue</Link>
            <Link href="/onboarding" className="hover:text-[#141413]">Proof Bank</Link>
            <Link href="/pricing" className="hover:text-[#141413]">Pricing</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
