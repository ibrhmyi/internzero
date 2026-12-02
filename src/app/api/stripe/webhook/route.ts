import { NextResponse } from 'next/server';
import type Stripe from 'stripe';
import { getStripe, planFromPriceId } from '@/lib/stripe';
import { createSupabaseAdmin } from '@/lib/supabase/server';
import { PLANS, type PlanId } from '@/lib/types';

export async function POST(request: Request) {
  const stripe = getStripe();
  const webhookSecret = process.env.STRIPE_WEBHOOK_SECRET;
  const admin = createSupabaseAdmin();

  if (!stripe || !webhookSecret || !admin) {
    return NextResponse.json({ error: 'Stripe webhook not configured' }, { status: 500 });
  }

  const sig = request.headers.get('stripe-signature');
  if (!sig) return NextResponse.json({ error: 'Missing signature' }, { status: 400 });

  const rawBody = await request.text();
  let event: Stripe.Event;
  try {
    event = stripe.webhooks.constructEvent(rawBody, sig, webhookSecret);
  } catch (err) {
    return NextResponse.json({ error: `Invalid signature: ${(err as Error).message}` }, { status: 400 });
  }

  if (event.type === 'checkout.session.completed') {
    const session = event.data.object as Stripe.Checkout.Session;
    const userId = session.metadata?.user_id;
    const plan = (session.metadata?.plan as PlanId) || 'starter';
    if (userId) {
      const expiresAt =
        plan === 'sprint' ? new Date(Date.now() + 90 * 24 * 60 * 60 * 1000).toISOString() : null;
      await admin
        .from('profiles')
        .update({
          plan,
          daily_goal: PLANS[plan]?.dailyBatchLimit || 5,
          stripe_customer_id: typeof session.customer === 'string' ? session.customer : null,
          stripe_subscription_id: typeof session.subscription === 'string' ? session.subscription : null,
          plan_expires_at: expiresAt,
          updated_at: new Date().toISOString(),
        })
        .eq('id', userId);
    }
  } else if (event.type === 'customer.subscription.updated' || event.type === 'customer.subscription.deleted') {
    const sub = event.data.object as Stripe.Subscription;
    const customerId = typeof sub.customer === 'string' ? sub.customer : null;
    if (customerId) {
      const active = sub.status === 'active' || sub.status === 'trialing';
      const priceId = sub.items.data[0]?.price?.id;
      const nextPlan: PlanId = active ? planFromPriceId(priceId) : 'free';
      await admin
        .from('profiles')
        .update({
          plan: nextPlan,
          daily_goal: PLANS[nextPlan].dailyBatchLimit,
          updated_at: new Date().toISOString(),
        })
        .eq('stripe_customer_id', customerId);
    }
  }

  return NextResponse.json({ received: true });
}
