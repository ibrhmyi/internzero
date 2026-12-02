import { NextResponse } from 'next/server';
import { getActiveWorkspace, getAppUrl } from '@/lib/store';
import { getStripe } from '@/lib/stripe';
import { createSupabaseAdmin } from '@/lib/supabase/server';

export async function POST() {
  try {
    const stripe = getStripe();
    const admin = createSupabaseAdmin();
    if (!stripe || !admin) {
      return NextResponse.json({ error: 'Stripe billing portal is available once Stripe + Supabase env vars are configured.' }, { status: 400 });
    }
    const ws = await getActiveWorkspace();
    if (!ws.authenticated) return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });

    const { data: prof } = await admin
      .from('profiles')
      .select('stripe_customer_id')
      .eq('id', ws.profile.id)
      .maybeSingle();

    if (!prof?.stripe_customer_id) {
      return NextResponse.json({ error: 'No Stripe billing customer found yet.' }, { status: 400 });
    }

    const portal = await stripe.billingPortal.sessions.create({
      customer: prof.stripe_customer_id,
      return_url: `${getAppUrl()}/app`,
    });

    return NextResponse.json({ url: portal.url });
  } catch (err) {
    return NextResponse.json({ error: (err as Error).message || 'Portal error' }, { status: 500 });
  }
}
