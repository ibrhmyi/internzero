import { NextResponse } from 'next/server';
import { getPublicSiteBase } from '@/lib/base-path';
import { createSupabaseAdmin, createSupabaseServer, isSupabaseConfigured } from '@/lib/supabase/server';

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const code = searchParams.get('code');
  const next = searchParams.get('next') || '/app';

  if (code && isSupabaseConfigured()) {
    const supabase = await createSupabaseServer();
    if (supabase) {
      const { data } = await supabase.auth.exchangeCodeForSession(code);
      const session = data?.session;
      const user = data?.user;
      if (user && session?.provider_refresh_token) {
        const admin = createSupabaseAdmin();
        if (admin) {
          await admin
            .from('profiles')
            .update({
              gmail_connected: true,
              gmail_refresh_token: session.provider_refresh_token,
              updated_at: new Date().toISOString(),
            })
            .eq('id', user.id);
        }
      }
    }
  }

  const base = getPublicSiteBase();
  const safeNext = next.startsWith('/') && !next.startsWith('//') ? next : '/app';
  return NextResponse.redirect(`${base}${safeNext}`);
}
