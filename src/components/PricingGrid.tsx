'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Check, Sparkles } from 'lucide-react';
import { PLANS, type PlanId } from '@/lib/types';

const ORDER: PlanId[] = ['free', 'starter', 'pro', 'sprint'];

export function PricingGrid({ currentPlan }: { currentPlan?: PlanId }) {
  const router = useRouter();
  const [loading, setLoading] = useState<PlanId | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleSelect(plan: PlanId) {
    if (plan === 'free') {
      router.push('/app');
      return;
    }
    setLoading(plan);
    setError(null);
    try {
      const res = await fetch('/api/stripe/checkout', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || 'Could not start checkout');
        return;
      }
      if (data.url) {
        window.location.href = data.url;
      }
    } catch {
      setError('Network error starting checkout.');
    } finally {
      setLoading(null);
    }
  }

  return (
    <div className="space-y-4">
      {error && (
        <div role="alert" className="rounded-lg border border-[#ff917a]/40 bg-[#ff917a]/10 px-4 py-3 font-mono-code text-xs text-[#ff917a]">
          {error}
        </div>
      )}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {ORDER.map((id) => {
          const plan = PLANS[id];
          const isCurrent = currentPlan === id;
          const highlight = id === 'pro' || id === 'sprint';
          return (
            <div
              key={id}
              className={`flex flex-col justify-between rounded-2xl border p-6 transition ${
                id === 'pro'
                  ? 'border-[#f1f0ea]/60 bg-[#171714]'
                  : id === 'sprint'
                    ? 'border-[#7ee28c]/45 bg-[#131713]'
                    : 'border-[#262622] bg-[#121210]'
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-mono-code text-xs uppercase tracking-widest text-[#9e9d95]">{plan.name}</h3>
                  {plan.badge && (
                    <span
                      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-mono-code text-[11px] ${
                        id === 'sprint'
                          ? 'border border-[#7ee28c]/40 bg-[#7ee28c]/10 text-[#7ee28c]'
                          : 'bg-[#f1f0ea] text-[#0a0a09]'
                      }`}
                    >
                      <Sparkles className="h-3 w-3" aria-hidden="true" />
                      {plan.badge}
                    </span>
                  )}
                </div>

                <div className="mt-4 flex items-baseline gap-1.5">
                  <span className="font-serif-display text-5xl tracking-tight text-[#f1f0ea]">{plan.priceLabel}</span>
                  <span className="font-mono-code text-xs text-[#9e9d95]">{plan.cadence}</span>
                </div>
                <p className="mt-3 text-sm leading-relaxed text-[#c9c8c0]">{plan.description}</p>

                <ul className="mt-6 space-y-2.5 text-sm text-[#d5d4cd]" role="list">
                  {plan.features.map((feat) => (
                    <li key={feat} className="flex items-start gap-2.5">
                      <Check className="mt-0.5 h-4 w-4 shrink-0 text-[#7ee28c]" aria-hidden="true" />
                      <span>{feat}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <button
                type="button"
                disabled={loading !== null || isCurrent}
                onClick={() => handleSelect(id)}
                className={`mt-8 inline-flex min-h-11 w-full items-center justify-center rounded-xl px-4 py-2.5 font-mono-code text-xs font-medium transition ${
                  isCurrent
                    ? 'cursor-default border border-[#3a3a34] bg-[#1c1c19] text-[#9e9d95]'
                    : highlight
                      ? 'bg-[#f1f0ea] text-[#0a0a09] hover:bg-white'
                      : 'border border-[#3a3a34] bg-[#191916] text-[#f1f0ea] hover:border-[#9e9d95]'
                }`}
              >
                {isCurrent
                  ? 'Current plan'
                  : loading === id
                    ? 'Redirecting…'
                    : id === 'free'
                      ? 'Start free (3 startups) →'
                      : id === 'sprint'
                        ? 'Get 90-day Sprint ($99) →'
                        : `Start ${plan.name} →`}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
