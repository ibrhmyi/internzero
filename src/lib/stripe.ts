import Stripe from 'stripe';
import type { PlanId } from './types';

export function isStripeConfigured() {
  return Boolean(process.env.STRIPE_SECRET_KEY);
}

export function getStripe() {
  if (!process.env.STRIPE_SECRET_KEY) return null;
  return new Stripe(process.env.STRIPE_SECRET_KEY, {
    apiVersion: '2025-04-30.basil' as Stripe.LatestApiVersion,
  });
}

export function getPriceIdForPlan(plan: Exclude<PlanId, 'free'>): string | null {
  if (plan === 'starter') return process.env.STRIPE_PRICE_STARTER_MONTHLY || null;
  if (plan === 'pro') return process.env.STRIPE_PRICE_PRO_MONTHLY || null;
  if (plan === 'sprint') return process.env.STRIPE_PRICE_SPRINT_90D || null;
  return null;
}

export function planFromPriceId(priceId: string | null | undefined): PlanId {
  if (!priceId) return 'free';
  if (priceId === process.env.STRIPE_PRICE_PRO_MONTHLY) return 'pro';
  if (priceId === process.env.STRIPE_PRICE_STARTER_MONTHLY) return 'starter';
  if (priceId === process.env.STRIPE_PRICE_SPRINT_90D) return 'sprint';
  return 'starter';
}
