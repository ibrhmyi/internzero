import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { getPublicSiteBase } from './base-path';
import { generateOutreachForStartup } from './generator';
import { DEFAULT_DEMO_PROFILE, SHARED_STARTUPS } from './seed-startups';
import { createSupabaseAdmin, createSupabaseServer, isSupabaseConfigured } from './supabase/server';
import {
  computeFollowupDue,
  PLANS,
  type OutreachItem,
  type PlanId,
  type ProofItem,
  type UserProfile,
} from './types';

const DEMO_FILE = path.join(os.tmpdir(), 'warmdoor-demo-v1.json');

interface DemoState {
  profile: UserProfile;
  items: OutreachItem[];
}

export function getAppUrl(): string {
  return getPublicSiteBase();
}

function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}

function hydrateItem(item: OutreachItem): OutreachItem {
  return {
    ...item,
    followups_sent: item.followups_sent || [],
    followup_due: computeFollowupDue(item, todayIso()),
  };
}

async function readDemoState(): Promise<DemoState> {
  if (fs.existsSync(DEMO_FILE)) {
    try {
      const parsed = JSON.parse(fs.readFileSync(DEMO_FILE, 'utf8')) as DemoState;
      if (parsed.profile && Array.isArray(parsed.items)) return parsed;
    } catch {
      // Recreate corrupted file
    }
  }
  const appUrl = getAppUrl();
  const initialStartups = SHARED_STARTUPS.slice(0, 3);
  const items: OutreachItem[] = [];
  for (const s of initialStartups) {
    const gen = await generateOutreachForStartup(DEFAULT_DEMO_PROFILE, s, appUrl);
    items.push({ ...gen, id: `demo-${s.slug}` });
  }
  const state: DemoState = { profile: DEFAULT_DEMO_PROFILE, items };
  fs.writeFileSync(DEMO_FILE, JSON.stringify(state, null, 2));
  return state;
}

function writeDemoState(state: DemoState) {
  fs.writeFileSync(DEMO_FILE, JSON.stringify(state, null, 2));
}

export async function getActiveWorkspace(): Promise<{
  mode: 'demo' | 'live';
  authenticated: boolean;
  profile: UserProfile;
  items: OutreachItem[];
  availableStartupsCount: number;
}> {
  if (!isSupabaseConfigured()) {
    const demo = await readDemoState();
    return {
      mode: 'demo',
      authenticated: true,
      profile: demo.profile,
      items: demo.items.map(hydrateItem),
      availableStartupsCount: SHARED_STARTUPS.length,
    };
  }

  const supabase = await createSupabaseServer();
  const { data: auth } = await supabase!.auth.getUser();
  if (!auth?.user) {
    const demo = await readDemoState();
    return {
      mode: 'live',
      authenticated: false,
      profile: demo.profile,
      items: [],
      availableStartupsCount: SHARED_STARTUPS.length,
    };
  }

  const userId = auth.user.id;
  let { data: prof } = await supabase!.from('profiles').select('*').eq('id', userId).maybeSingle();
  if (!prof) {
    const email = auth.user.email || '';
    const baseHandle = (email.split('@')[0] || 'builder').toLowerCase().replace(/[^a-z0-9]/g, '').slice(0, 20) || 'builder';
    const handle = `${baseHandle}-${userId.slice(0, 4)}`;
    const insert = {
      id: userId,
      handle,
      full_name: auth.user.user_metadata?.full_name || email.split('@')[0] || 'Builder',
      email,
    };
    const { data: created } = await supabase!.from('profiles').insert(insert).select('*').single();
    prof = created;
  }

  const [{ data: proofs }, { data: rows }] = await Promise.all([
    supabase!.from('proof_items').select('*').eq('user_id', userId).order('sort_order', { ascending: true }),
    supabase!.from('outreach_items').select('*').eq('user_id', userId).order('created_at', { ascending: false }),
  ]);

  const profile: UserProfile = {
    id: prof.id,
    handle: prof.handle,
    full_name: prof.full_name || '',
    email: prof.email || '',
    school: prof.school || '',
    graduation_year: prof.graduation_year || '2027',
    location: prof.location || 'San Francisco',
    work_auth: prof.work_auth || '',
    availability: prof.availability || '',
    headline: prof.headline || '',
    resume_url: prof.resume_url || '',
    portfolio_url: prof.portfolio_url || '',
    github_url: prof.github_url || '',
    linkedin_url: prof.linkedin_url || '',
    target_cities: prof.target_cities || ['San Francisco'],
    target_stages: prof.target_stages || ['Seed', 'Series A'],
    target_domains: prof.target_domains || ['AI agents'],
    daily_goal: prof.daily_goal || 5,
    campaign_goal: prof.campaign_goal || 100,
    plan: (prof.plan as PlanId) || 'free',
    gmail_connected: Boolean(prof.gmail_connected),
    proof_items: (proofs || []).map((p) => ({
      id: p.id,
      category: p.category,
      title: p.title,
      metric: p.metric,
      description: p.description,
      url: p.url || '',
    })),
  };

  const items: OutreachItem[] = (rows || []).map((r) =>
    hydrateItem({
      id: r.id,
      slug: r.slug,
      company: r.company,
      one_liner: r.one_liner,
      website: r.website,
      hq: r.hq,
      stage: r.stage,
      fit_note: r.fit_note || '',
      sources: r.sources || [],
      contacts: r.contacts || [],
      status: r.status,
      email_subject: r.email_subject,
      email_body: r.email_body,
      linkedin_note: r.linkedin_note,
      followups: r.followups || [],
      page_data: r.page_data || { why: '', bring: [], first_project_title: '', first_project: [] },
      sent_on: r.sent_on,
      followups_sent: r.followups_sent || [],
      replied_on: r.replied_on,
      gmail_draft_id: r.gmail_draft_id,
    })
  );

  return {
    mode: 'live',
    authenticated: true,
    profile,
    items,
    availableStartupsCount: SHARED_STARTUPS.length,
  };
}

export async function saveProfileAndProof(
  updates: Partial<Omit<UserProfile, 'id' | 'plan' | 'gmail_connected'>>,
  proofItems?: ProofItem[]
): Promise<UserProfile> {
  if (!isSupabaseConfigured()) {
    const demo = await readDemoState();
    demo.profile = {
      ...demo.profile,
      ...updates,
      handle: (updates.handle || demo.profile.handle).toLowerCase().replace(/[^a-z0-9-]/g, '').slice(0, 32) || 'builder',
      proof_items: proofItems ?? demo.profile.proof_items,
    };
    writeDemoState(demo);
    return demo.profile;
  }

  const supabase = await createSupabaseServer();
  const { data: auth } = await supabase!.auth.getUser();
  if (!auth?.user) throw new Error('Unauthorized');
  const userId = auth.user.id;

  const { proof_items: _ignored, ...profileCols } = updates;
  void _ignored;
  if (profileCols.handle) {
    profileCols.handle = profileCols.handle.toLowerCase().replace(/[^a-z0-9-]/g, '').slice(0, 32) || 'builder';
  }
  await supabase!.from('profiles').update({ ...profileCols, updated_at: new Date().toISOString() }).eq('id', userId);

  if (proofItems) {
    await supabase!.from('proof_items').delete().eq('user_id', userId);
    if (proofItems.length > 0) {
      await supabase!.from('proof_items').insert(
        proofItems.map((p, idx) => ({
          user_id: userId,
          category: p.category,
          title: p.title,
          metric: p.metric,
          description: p.description,
          url: p.url || '',
          sort_order: idx,
        }))
      );
    }
  }

  const ws = await getActiveWorkspace();
  return ws.profile;
}

export type OutreachActionKind = 'SEND' | 'FOLLOWUP' | 'REPLIED' | 'CLOSE' | 'UNDO';

export function mutateOutreachStatus(item: OutreachItem, kind: OutreachActionKind): boolean {
  const today = todayIso();
  const due = computeFollowupDue(item, today);
  if (kind === 'SEND' && item.status === 'ready') {
    item.status = 'sent';
    item.sent_on = today;
  } else if (kind === 'FOLLOWUP' && due) {
    item.followups_sent = [...(item.followups_sent || []), today];
  } else if (kind === 'REPLIED' && (item.status === 'sent' || item.status === 'ready')) {
    item.status = 'replied';
    item.replied_on = today;
  } else if (kind === 'CLOSE') {
    item.status = 'closed';
  } else if (kind === 'UNDO' && ['sent', 'replied', 'closed'].includes(item.status)) {
    item.status = 'ready';
    item.sent_on = null;
    item.replied_on = null;
    item.followups_sent = [];
  } else {
    return false;
  }
  return true;
}

export async function applyOutreachAction(slug: string, kind: OutreachActionKind) {
  if (!isSupabaseConfigured()) {
    const demo = await readDemoState();
    const match = demo.items.find((i) => i.slug === slug);
    if (!match) return { applied: false, item: null };
    const applied = mutateOutreachStatus(match, kind);
    if (applied) writeDemoState(demo);
    return { applied, item: hydrateItem(match) };
  }

  const supabase = await createSupabaseServer();
  const { data: auth } = await supabase!.auth.getUser();
  if (!auth?.user) throw new Error('Unauthorized');

  const { data: row } = await supabase!
    .from('outreach_items')
    .select('*')
    .eq('user_id', auth.user.id)
    .eq('slug', slug)
    .maybeSingle();
  if (!row) return { applied: false, item: null };

  const item: OutreachItem = { ...row, followups_sent: row.followups_sent || [] };
  const applied = mutateOutreachStatus(item, kind);
  if (applied) {
    await supabase!
      .from('outreach_items')
      .update({
        status: item.status,
        sent_on: item.sent_on,
        replied_on: item.replied_on,
        followups_sent: item.followups_sent,
        updated_at: new Date().toISOString(),
      })
      .eq('id', row.id);
  }
  return { applied, item: hydrateItem(item) };
}

export async function updateOutreachContent(
  slug: string,
  patch: { email_subject: string; email_body: string; linkedin_note: string }
): Promise<OutreachItem | null> {
  if (!isSupabaseConfigured()) {
    const demo = await readDemoState();
    const match = demo.items.find((i) => i.slug === slug);
    if (!match) return null;
    match.email_subject = patch.email_subject;
    match.email_body = patch.email_body;
    match.linkedin_note = patch.linkedin_note;
    writeDemoState(demo);
    return hydrateItem(match);
  }

  const supabase = await createSupabaseServer();
  const { data: auth } = await supabase!.auth.getUser();
  if (!auth?.user) throw new Error('Unauthorized');

  const { data: row } = await supabase!
    .from('outreach_items')
    .update({
      email_subject: patch.email_subject,
      email_body: patch.email_body,
      linkedin_note: patch.linkedin_note,
      updated_at: new Date().toISOString(),
    })
    .eq('user_id', auth.user.id)
    .eq('slug', slug)
    .select('*')
    .maybeSingle();

  if (!row) return null;
  return hydrateItem({ ...row, followups_sent: row.followups_sent || [] });
}

const MAX_USERS_PER_STARTUP_30D = 3;

export async function generateNextBatch(
  requestedCount?: number,
  options?: { profileOverride?: UserProfile; existingSlugs?: string[] }
) {
  const ws = await getActiveWorkspace();
  if (!ws.authenticated) throw new Error('Unauthorized');

  const effectiveProfile = !isSupabaseConfigured() && options?.profileOverride ? options.profileOverride : ws.profile;
  const plan = PLANS[effectiveProfile.plan];
  const existingSlugs = new Set(
    !isSupabaseConfigured() && options?.existingSlugs ? options.existingSlugs : ws.items.map((i) => i.slug)
  );

  let limit = Math.min(requestedCount || plan.dailyBatchLimit, plan.dailyBatchLimit);
  if (plan.maxTotalPitches !== null) {
    const remaining = Math.max(0, plan.maxTotalPitches - existingSlugs.size);
    if (remaining === 0) {
      return {
        added: [] as OutreachItem[],
        limitReached: true,
        reason: `Free plan includes ${plan.maxTotalPitches} funded startup matches. Upgrade to Starter ($19/mo), Pro ($49/mo), or the 90-Day Sprint ($69) to unlock daily batches.`,
      };
    }
    limit = Math.min(limit, remaining);
  }

  // Per-startup recipient throttle in live multi-tenant mode (prevents tragedy-of-the-commons founder spam)
  const throttledSlugs = new Set<string>();
  if (isSupabaseConfigured()) {
    const admin = createSupabaseAdmin();
    if (admin) {
      const thirtyDaysAgo = new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString();
      const { data: recent } = await admin
        .from('outreach_items')
        .select('slug')
        .gte('created_at', thirtyDaysAgo);
      const counts = new Map<string, number>();
      for (const r of recent || []) {
        counts.set(r.slug, (counts.get(r.slug) || 0) + 1);
      }
      for (const [slug, n] of counts.entries()) {
        if (n >= MAX_USERS_PER_STARTUP_30D) throttledSlugs.add(slug);
      }
    }
  }

  // Score unseen, non-throttled startups against user's target domains
  const domainsLower = effectiveProfile.target_domains.map((d) => d.toLowerCase());
  const candidates = SHARED_STARTUPS.filter((s) => !existingSlugs.has(s.slug) && !throttledSlugs.has(s.slug)).sort(
    (a, b) => {
      const score = (s: typeof a) =>
        s.domains.reduce((acc, d) => acc + (domainsLower.includes(d.toLowerCase()) ? 1 : 0), 0);
      return score(b) - score(a);
    }
  );

  const picked = candidates.slice(0, limit);
  if (picked.length === 0) {
    return { added: [] as OutreachItem[], limitReached: false, reason: 'All currently indexed startups are already in your pipeline.' };
  }

  const appUrl = getAppUrl();
  const created: OutreachItem[] = [];

  for (const startup of picked) {
    const generated = await generateOutreachForStartup(effectiveProfile, startup, appUrl);
    if (!isSupabaseConfigured()) {
      const demo = await readDemoState();
      const item: OutreachItem = { ...generated, id: `demo-${startup.slug}-${Date.now()}` };
      demo.items.unshift(item);
      writeDemoState(demo);
      created.push(hydrateItem(item));
    } else {
      const supabase = await createSupabaseServer();
      const { data: inserted } = await supabase!
        .from('outreach_items')
        .insert({
          user_id: effectiveProfile.id,
          slug: generated.slug,
          company: generated.company,
          one_liner: generated.one_liner,
          website: generated.website,
          hq: generated.hq,
          stage: generated.stage,
          fit_note: generated.fit_note,
          sources: generated.sources,
          contacts: generated.contacts,
          status: generated.status,
          email_subject: generated.email_subject,
          email_body: generated.email_body,
          linkedin_note: generated.linkedin_note,
          followups: generated.followups,
          page_data: generated.page_data,
        })
        .select('*')
        .single();
      if (inserted) {
        created.push(hydrateItem({ ...generated, id: inserted.id }));
      }
    }
  }

  return { added: created, limitReached: false, reason: null };
}

export async function updateUserPlanDemo(plan: PlanId) {
  const demo = await readDemoState();
  demo.profile.plan = plan;
  demo.profile.daily_goal = PLANS[plan].dailyBatchLimit;
  writeDemoState(demo);
  return demo.profile;
}

export async function getPublicPitchPage(handle: string, slug: string): Promise<{
  profile: Pick<UserProfile, 'handle' | 'full_name' | 'email' | 'school' | 'location' | 'work_auth' | 'availability' | 'resume_url' | 'portfolio_url' | 'github_url' | 'linkedin_url' | 'plan'>;
  item: OutreachItem;
} | null> {
  if (!isSupabaseConfigured()) {
    const demo = await readDemoState();
    const item = demo.items.find((i) => i.slug === slug);
    if (!item || demo.profile.handle.toLowerCase() !== handle.toLowerCase()) return null;
    return { profile: demo.profile, item: hydrateItem(item) };
  }

  const admin = createSupabaseAdmin();
  if (!admin) return null;
  const { data: prof } = await admin
    .from('profiles')
    .select('id, handle, full_name, email, school, location, work_auth, availability, resume_url, portfolio_url, github_url, linkedin_url, plan')
    .eq('handle', handle.toLowerCase())
    .maybeSingle();
  if (!prof) return null;

  const { data: row } = await admin
    .from('outreach_items')
    .select('*')
    .eq('user_id', prof.id)
    .eq('slug', slug)
    .maybeSingle();
  if (!row) return null;

  return {
    profile: prof as UserProfile,
    item: hydrateItem({ ...row, followups_sent: row.followups_sent || [] }),
  };
}
