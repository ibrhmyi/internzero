import { NextResponse } from 'next/server';
import { generateOutreachForStartup } from '@/lib/generator';
import { SHARED_STARTUPS } from '@/lib/seed-startups';
import { getAppUrl } from '@/lib/store';
import { createSupabaseAdmin } from '@/lib/supabase/server';
import { PLANS, type PlanId, type UserProfile } from '@/lib/types';

// Triggered daily by Vercel Cron (vercel.json) to populate fresh founder batches for paid subscribers.
export async function GET(request: Request) {
  const secret = process.env.CRON_SECRET;
  const auth = request.headers.get('authorization');
  if (secret && auth !== `Bearer ${secret}`) {
    return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
  }

  const admin = createSupabaseAdmin();
  if (!admin) {
    return NextResponse.json({ skipped: true, reason: 'Supabase admin not configured' });
  }

  const { data: paidProfiles } = await admin
    .from('profiles')
    .select('*')
    .in('plan', ['starter', 'pro', 'sprint']);

  const appUrl = getAppUrl();
  let generatedTotal = 0;

  for (const prof of paidProfiles || []) {
    if (prof.plan === 'sprint' && prof.plan_expires_at && new Date(prof.plan_expires_at) < new Date()) {
      await admin.from('profiles').update({ plan: 'free' }).eq('id', prof.id);
      continue;
    }

    const [{ data: proofs }, { data: existing }] = await Promise.all([
      admin.from('proof_items').select('*').eq('user_id', prof.id).order('sort_order', { ascending: true }),
      admin.from('outreach_items').select('slug').eq('user_id', prof.id),
    ]);

    const seen = new Set((existing || []).map((r) => r.slug));
    const planLimit = PLANS[(prof.plan as PlanId) || 'starter'].dailyBatchLimit;
    const unseen = SHARED_STARTUPS.filter((s) => !seen.has(s.slug)).slice(0, planLimit);
    if (unseen.length === 0) continue;

    const fullProfile: UserProfile = {
      ...prof,
      proof_items: proofs || [],
    };

    for (const startup of unseen) {
      const gen = await generateOutreachForStartup(fullProfile, startup, appUrl);
      await admin.from('outreach_items').insert({
        user_id: prof.id,
        slug: gen.slug,
        company: gen.company,
        one_liner: gen.one_liner,
        website: gen.website,
        hq: gen.hq,
        stage: gen.stage,
        fit_note: gen.fit_note,
        sources: gen.sources,
        contacts: gen.contacts,
        status: 'ready',
        email_subject: gen.email_subject,
        email_body: gen.email_body,
        linkedin_note: gen.linkedin_note,
        followups: gen.followups,
        page_data: gen.page_data,
      });
      generatedTotal += 1;
    }
  }

  return NextResponse.json({ ok: true, usersProcessed: (paidProfiles || []).length, generatedTotal });
}
