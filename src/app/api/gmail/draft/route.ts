import { NextResponse } from 'next/server';
import { z } from 'zod';
import { getActiveWorkspace } from '@/lib/store';
import { createSupabaseAdmin, createSupabaseServer, isSupabaseConfigured } from '@/lib/supabase/server';
import { PLANS } from '@/lib/types';

const DraftSchema = z.object({
  slug: z.string().regex(/^[a-z0-9-]{1,80}$/),
  to: z.string().email(),
  subject: z.string().min(1).max(200),
  body: z.string().min(1).max(6000),
});

function buildRawMime(to: string, subject: string, body: string): string {
  const mime = [
    `To: ${to}`,
    `Subject: ${subject}`,
    'Content-Type: text/plain; charset="UTF-8"',
    'MIME-Version: 1.0',
    '',
    body,
  ].join('\r\n');
  return Buffer.from(mime, 'utf8').toString('base64url');
}

async function resolveGmailAccessToken(userId: string): Promise<string | null> {
  const supabase = await createSupabaseServer();
  const { data: sessionData } = await supabase!.auth.getSession();
  if (sessionData.session?.provider_token) {
    return sessionData.session.provider_token;
  }

  const admin = createSupabaseAdmin();
  const clientId = process.env.GOOGLE_CLIENT_ID;
  const clientSecret = process.env.GOOGLE_CLIENT_SECRET;
  if (!admin || !clientId || !clientSecret) return null;

  const { data: prof } = await admin
    .from('profiles')
    .select('gmail_refresh_token')
    .eq('id', userId)
    .maybeSingle();

  if (!prof?.gmail_refresh_token) return null;

  const res = await fetch('https://oauth2.googleapis.com/token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      client_id: clientId,
      client_secret: clientSecret,
      refresh_token: prof.gmail_refresh_token,
      grant_type: 'refresh_token',
    }),
  });
  if (!res.ok) return null;
  const json = (await res.json()) as { access_token?: string };
  return json.access_token || null;
}

export async function POST(request: Request) {
  try {
    const parsed = DraftSchema.safeParse(await request.json());
    if (!parsed.success) {
      return NextResponse.json({ error: 'Invalid draft payload' }, { status: 400 });
    }
    const { slug, to, subject, body } = parsed.data;
    const ws = await getActiveWorkspace();
    if (!ws.authenticated) {
      return NextResponse.json({ error: 'Please sign in first' }, { status: 401 });
    }

    if (!PLANS[ws.profile.plan].gmailDraftSync) {
      return NextResponse.json(
        {
          upgradeRequired: true,
          error: 'Gmail Draft sync is included on Pro ($79/mo) and the 90-Day Offer Sprint ($99).',
        },
        { status: 402 }
      );
    }

    // Demo Mode: simulate instant Gmail draft creation so the full Pro UX is testable locally/live
    if (!isSupabaseConfigured()) {
      return NextResponse.json({
        demo: true,
        draftId: `demo-draft-${slug}`,
        message: `Demo draft queued for ${to}. Connect Supabase + Google OAuth to save directly to Gmail.`,
      });
    }

    const accessToken = await resolveGmailAccessToken(ws.profile.id);
    if (!accessToken) {
      return NextResponse.json(
        { error: 'Reconnect Google with Gmail draft permission to save drafts directly.' },
        { status: 400 }
      );
    }

    const gmailRes = await fetch('https://gmail.googleapis.com/gmail/v1/users/me/drafts', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${accessToken}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        message: { raw: buildRawMime(to, subject, body) },
      }),
    });

    if (!gmailRes.ok) {
      return NextResponse.json({ error: `Gmail API error (${gmailRes.status})` }, { status: 502 });
    }
    const created = (await gmailRes.json()) as { id: string };

    const supabase = await createSupabaseServer();
    await supabase!
      .from('outreach_items')
      .update({ gmail_draft_id: created.id, updated_at: new Date().toISOString() })
      .eq('user_id', ws.profile.id)
      .eq('slug', slug);

    return NextResponse.json({ draftId: created.id, message: `Saved Gmail draft for ${to}` });
  } catch (err) {
    return NextResponse.json({ error: (err as Error).message || 'Draft sync failed' }, { status: 500 });
  }
}
