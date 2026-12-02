import { NextResponse } from 'next/server';
import { z } from 'zod';
import { getActiveWorkspace, getAppUrl, updateUserPlanDemo } from '@/lib/store';
import { getPriceIdForPlan, getStripe } from '@/lib/stripe';
import { isSupabaseConfigured } from '@/lib/supabase/server';

const Schema = z.object({
  plan: z.enum(['starter', 'pro', 'sprint']),
});

export async function POST(request: Request) {
  try {
    const parsed = Schema.safeParse(await request.json());
    if (!parsed.success) {
      return NextResponse.json({ error: 'Invalid plan' }, { status: 400 });
    }
    const { plan } = parsed.data;
    const ws = await getActiveWorkspace();
    if (!ws.authenticated) {
      return NextResponse.json({ error: 'Please sign in first' }, { status: 401 });
    }

    const stripe = getStripe();
    const priceId = getPriceIdForPlan(plan);

    // Demo Mode / Unconfigured Stripe: switch plan instantaneously so you can test Pro & Sprint flows locally
    if (!stripe || !priceId || !isSupabaseConfigured()) {
      const profile = await updateUserPlanDemo(plan);
      return NextResponse.json({
        demoUpgraded: true,
        profile,
        url: `${getAppUrl()}/app?upgraded=${plan}`,
      });
    }

    const appUrl = getAppUrl();
    const session = await stripe.checkout.sessions.create({
      mode: plan === 'sprint' ? 'payment' : 'subscription',
      customer_email: ws.profile.email || undefined,
      line_items: [{ price: priceId, quantity: 1 }],
      metadata: {
        user_id: ws.profile.id,
        plan,
      },
      success_url: `${appUrl}/app?upgraded=${plan}`,
      cancel_url: `${appUrl}/pricing?canceled=1`,
      allow_promotion_codes: true,
    });

    return NextResponse.json({ url: session.url });
  } catch (err) {
    return NextResponse.json({ error: (err as Error).message || 'Checkout error' }, { status: 500 });
  }
}
