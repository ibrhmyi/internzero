export type PlanId = 'free' | 'starter' | 'pro' | 'sprint';

export type OutreachStatus = 'research' | 'ready' | 'sent' | 'replied' | 'closed';

export type EmailConfidence = 'verified' | 'guess' | 'unknown';

export interface Contact {
  name: string;
  title: string;
  email: string;
  email_confidence: EmailConfidence;
  linkedin: string;
}

export interface ProofItem {
  id: string;
  category: string;
  title: string;
  metric: string;
  description: string;
  url?: string;
}

export interface UserProfile {
  id: string;
  handle: string;
  full_name: string;
  email: string;
  school: string;
  graduation_year: string;
  location: string;
  work_auth: string;
  availability: string;
  headline: string;
  resume_url: string;
  portfolio_url: string;
  github_url: string;
  linkedin_url: string;
  target_cities: string[];
  target_stages: string[];
  target_domains: string[];
  daily_goal: number;
  campaign_goal: number;
  plan: PlanId;
  gmail_connected: boolean;
  proof_items: ProofItem[];
}

export interface StartupRecord {
  slug: string;
  company: string;
  one_liner: string;
  website: string;
  hq: string;
  stage: string;
  domains: string[];
  sources: string[];
  contacts: Contact[];
}

export interface PitchPageData {
  why: string;
  bring: string[];
  first_project_title: string;
  first_project: string[];
}

export interface FollowupDue {
  n: number;
  on: string;
}

export interface OutreachItem {
  id: string;
  slug: string;
  company: string;
  one_liner: string;
  website: string;
  hq: string;
  stage: string;
  fit_note: string;
  sources: string[];
  contacts: Contact[];
  status: OutreachStatus;
  email_subject: string;
  email_body: string;
  linkedin_note: string;
  followups: string[];
  page_data: PitchPageData;
  sent_on?: string | null;
  followups_sent: string[];
  replied_on?: string | null;
  gmail_draft_id?: string | null;
  followup_due?: FollowupDue | null;
}

export interface PlanSpec {
  id: PlanId;
  name: string;
  priceLabel: string;
  cadence: string;
  badge?: string;
  description: string;
  maxTotalPitches: number | null;
  dailyBatchLimit: number;
  gmailDraftSync: boolean;
  whiteLabelPages: boolean;
  features: string[];
}

export const PLANS: Record<PlanId, PlanSpec> = {
  free: {
    id: 'free',
    name: 'Free Trial',
    priceLabel: '$0',
    cadence: 'forever',
    description: 'Test the exact founder-direct workflow on 3 funded startups.',
    maxTotalPitches: 3,
    dailyBatchLimit: 3,
    gmailDraftSync: false,
    whiteLabelPages: false,
    features: [
      '3 funded startup matches + /for pitch pages',
      'Verified Proof Bank builder',
      '1-minute Focus Queue & copy shortcuts',
      '"Built with Jobhunter" page badge',
    ],
  },
  starter: {
    id: 'starter',
    name: 'Starter',
    priceLabel: '$39',
    cadence: '/month',
    description: 'Consistent daily founder outreach until you sign.',
    maxTotalPitches: null,
    dailyBatchLimit: 5,
    gmailDraftSync: false,
    whiteLabelPages: false,
    features: [
      '5 new funded startups every day (150/mo)',
      'Custom hosted /for/<company> pitch pages',
      'Automated Day 4 & Day 10 follow-up queue',
      'Zero-hallucination Proof Bank guardrails',
    ],
  },
  pro: {
    id: 'pro',
    name: 'Pro',
    priceLabel: '$79',
    cadence: '/month',
    badge: 'Most Popular',
    description: 'Full 10/day speedrun with Gmail Draft sync & clean pages.',
    maxTotalPitches: null,
    dailyBatchLimit: 10,
    gmailDraftSync: true,
    whiteLabelPages: true,
    features: [
      '10 new funded startups every day (300/mo)',
      'Auto-sync drafts straight into Gmail Drafts',
      'White-label /for pages (no Jobhunter badge)',
      'Priority founder email verification + CSV export',
    ],
  },
  sprint: {
    id: 'sprint',
    name: 'Offer Sprint',
    priceLabel: '$99',
    cadence: 'one-time · 90 days',
    badge: 'Best Value',
    description: 'All Pro features for a full internship recruiting season.',
    maxTotalPitches: null,
    dailyBatchLimit: 10,
    gmailDraftSync: true,
    whiteLabelPages: true,
    features: [
      '90 days of full Pro access — no recurring bill',
      'Up to 10 startups/day + Gmail Draft sync',
      'White-label hosted /for/<company> pages',
      'Built for Summer & Fall recruiting sprints',
    ],
  },
};

export const FOLLOWUP_DAYS = [4, 10] as const;

export function computeFollowupDue(item: Pick<OutreachItem, 'status' | 'sent_on' | 'followups_sent'>, todayIso: string): FollowupDue | null {
  if (item.status !== 'sent' || !item.sent_on) return null;
  const n = (item.followups_sent || []).length;
  if (n >= FOLLOWUP_DAYS.length) return null;
  const d = new Date(`${item.sent_on}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + FOLLOWUP_DAYS[n]);
  const dueIso = d.toISOString().slice(0, 10);
  return dueIso <= todayIso ? { n, on: dueIso } : null;
}
