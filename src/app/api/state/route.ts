import { NextResponse } from 'next/server';
import { getActiveWorkspace } from '@/lib/store';
import { isStripeConfigured } from '@/lib/stripe';
import { PLANS } from '@/lib/types';

export async function GET() {
  try {
    const ws = await getActiveWorkspace();
    return NextResponse.json({
      ...ws,
      stripeConfigured: isStripeConfigured(),
      planSpec: PLANS[ws.profile.plan],
      today: new Date().toISOString().slice(0, 10),
    });
  } catch (err) {
    return NextResponse.json({ error: (err as Error).message || 'Failed to load state' }, { status: 500 });
  }
}
