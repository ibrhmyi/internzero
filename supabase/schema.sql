-- Jobhunter SaaS multi-tenant schema (Supabase / PostgreSQL)
-- Run this once in Supabase SQL Editor.

create extension if not exists "pgcrypto";

-- 1. User profiles & billing entitlements
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  handle text unique not null,
  full_name text not null default '',
  email text not null default '',
  school text not null default '',
  graduation_year text not null default '2027',
  location text not null default 'San Francisco',
  work_auth text not null default 'F-1 CPT (no sponsorship needed)',
  availability text not null default 'Part-time now · Summer 2027',
  headline text not null default '',
  resume_url text not null default '',
  portfolio_url text not null default '',
  github_url text not null default '',
  linkedin_url text not null default '',
  target_cities text[] not null default array['San Francisco'],
  target_stages text[] not null default array['Seed', 'Series A', 'Series B'],
  target_domains text[] not null default array['AI agents', 'AI infra', 'Fintech', 'Dev tools'],
  daily_goal integer not null default 5,
  campaign_goal integer not null default 100,
  plan text not null default 'free' check (plan in ('free', 'starter', 'pro', 'sprint')),
  stripe_customer_id text,
  stripe_subscription_id text,
  plan_expires_at timestamptz,
  gmail_connected boolean not null default false,
  gmail_refresh_token text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 2. Grounded Proof Bank (hard facts & numbers only; AI may only cite these)
create table if not exists public.proof_items (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  category text not null default 'Project',
  title text not null,
  metric text not null default '',
  description text not null,
  url text not null default '',
  sort_order integer not null default 0,
  created_at timestamptz not null default now()
);

-- 3. Shared Funded-Startup Index (researched ONCE centrally, matched across all users)
create table if not exists public.startups (
  id uuid primary key default gen_random_uuid(),
  slug text unique not null,
  company text not null,
  one_liner text not null,
  website text not null,
  hq text not null,
  stage text not null,
  domains text[] not null default '{}',
  sources text[] not null default '{}',
  contacts jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now()
);

-- 4. Per-user tailored outreach + /u/<handle>/for/<slug> pitch page
create table if not exists public.outreach_items (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  startup_id uuid references public.startups(id) on delete set null,
  slug text not null,
  company text not null,
  one_liner text not null,
  website text not null,
  hq text not null,
  stage text not null,
  fit_note text not null default '',
  sources text[] not null default '{}',
  contacts jsonb not null default '[]'::jsonb,
  status text not null default 'ready' check (status in ('research', 'ready', 'sent', 'replied', 'closed')),
  email_subject text not null,
  email_body text not null,
  linkedin_note text not null,
  followups jsonb not null default '[]'::jsonb,
  page_data jsonb not null default '{}'::jsonb,
  sent_on date,
  followups_sent date[] not null default '{}',
  replied_on date,
  gmail_draft_id text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, slug)
);

-- Indexes
create index if not exists idx_proof_items_user on public.proof_items(user_id, sort_order);
create index if not exists idx_outreach_user_status on public.outreach_items(user_id, status);
create index if not exists idx_outreach_handle_lookup on public.profiles(handle);

-- Row-Level Security
alter table public.profiles enable row level security;
alter table public.proof_items enable row level security;
alter table public.startups enable row level security;
alter table public.outreach_items enable row level security;

create policy "Users view own profile" on public.profiles
  for select using (auth.uid() = id);
create policy "Users update own profile" on public.profiles
  for update using (auth.uid() = id);
create policy "Users insert own profile" on public.profiles
  for insert with check (auth.uid() = id);

create policy "Users manage own proof items" on public.proof_items
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "Authenticated users read shared startups" on public.startups
  for select to authenticated using (true);

create policy "Users manage own outreach" on public.outreach_items
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
