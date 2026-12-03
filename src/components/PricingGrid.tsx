'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Check } from 'lucide-react';
import { withBase } from '@/lib/base-path';
import { patchLocalDemoPlan } from '@/lib/demo-client';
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
      const res = await fetch(withBase('/api/stripe/checkout'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || 'Could not start checkout');
        return;
      }
      if (data.demoUpgraded) {
        patchLocalDemoPlan(plan);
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
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 font-mono-code text-xs text-red-700">
          {error}
        </div>
      )}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {ORDER.map((id) => {
          const plan = PLANS[id];
          const isCurrent = currentPlan === id;
          const isFeatured = id === 'pro';
          const isSprint = id === 'sprint';
          return (
            <div
              key={id}
              className={`flex flex-col justify-between rounded-xl border p-5 transition ${
                isFeatured
                  ? 'border-[#141413] bg-white shadow-sm'
                  : isSprint
                    ? 'border-[#f26522]/50 bg-[#fffaf6]'
                    : 'border-[#e6e3db] bg-white'
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-semibold text-[#141413]">{plan.name}</h3>
                  {plan.badge && (
                    <span
                      className={`rounded-full px-2 py-0.5 font-mono-code text-[10px] font-medium ${
                        isSprint
                          ? 'bg-[#f26522] text-white'
                          : 'bg-[#141413] text-white'
                      }`}
                    >
                      {plan.badge}
                    </span>
                  )}
                </div>

                <div className="mt-4 flex items-baseline gap-1">
                  <span className="text-4xl font-semibold tracking-[-0.04em] text-[#141413]">{plan.priceLabel}</span>
                  <span className="font-mono-code text-xs text-[#696862]">{plan.cadence}</span>
                </div>
                <p className="mt-2.5 text-[13px] leading-relaxed text-[#52514d]">{plan.description}</p>

                <ul className="mt-5 space-y-2 border-t border-[#efede7] pt-4 text-[13px] text-[#3d3c39]" role="list">
                  {plan.features.map((feat) => (
                    <li key={feat} className="flex items-start gap-2">
                      <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#f26522]" aria-hidden="true" />
                      <span>{feat}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <button
                type="button"
                disabled={loading !== null || isCurrent}
                onClick={() => handleSelect(id)}
                className={`mt-6 inline-flex min-h-10 w-full items-center justify-center rounded-lg px-4 py-2 text-xs font-medium transition ${
                  isCurrent
                    ? 'cursor-default border border-[#e6e3db] bg-[#f4f2ec] text-[#696862]'
                    : isSprint
                      ? 'bg-[#f26522] text-white hover:bg-[#d95314]'
                      : isFeatured
                        ? 'bg-[#141413] text-white hover:bg-[#2b2a28]'
                        : 'border border-[#cfcbc0] bg-white text-[#141413] hover:border-[#141413]'
                }`}
              >
                {isCurrent
                  ? 'Current plan'
                  : loading === id
                    ? 'Redirecting…'
                    : id === 'free'
                      ? 'Start free (3 startups)'
                      : id === 'sprint'
                        ? 'Buy 90-Day Sprint ($69)'
                        : `Start ${plan.name}`}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
