import { NextResponse } from 'next/server';
import { z } from 'zod';
import { saveProfileAndProof } from '@/lib/store';

const ProofSchema = z.object({
  id: z.string(),
  category: z.string().min(1).max(40),
  title: z.string().min(1).max(100),
  metric: z.string().max(120).default(''),
  description: z.string().min(1).max(400),
  url: z.string().max(300).optional(),
});

const ProfilePatchSchema = z.object({
  handle: z.string().min(2).max(32).optional(),
  full_name: z.string().min(1).max(100).optional(),
  email: z.string().email().optional(),
  school: z.string().max(140).optional(),
  graduation_year: z.string().max(16).optional(),
  location: z.string().max(80).optional(),
  work_auth: z.string().max(120).optional(),
  availability: z.string().max(120).optional(),
  headline: z.string().max(240).optional(),
  resume_url: z.string().max(300).optional(),
  portfolio_url: z.string().max(300).optional(),
  github_url: z.string().max(300).optional(),
  linkedin_url: z.string().max(300).optional(),
  target_cities: z.array(z.string()).optional(),
  target_stages: z.array(z.string()).optional(),
  target_domains: z.array(z.string()).optional(),
  daily_goal: z.number().int().min(1).max(20).optional(),
  campaign_goal: z.number().int().min(10).max(500).optional(),
  proof_items: z.array(ProofSchema).optional(),
});

export async function PUT(request: Request) {
  try {
    const body = await request.json();
    const parsed = ProfilePatchSchema.safeParse(body);
    if (!parsed.success) {
      return NextResponse.json({ error: parsed.error.issues[0]?.message || 'Invalid profile data' }, { status: 400 });
    }
    const { proof_items, ...rest } = parsed.data;
    const profile = await saveProfileAndProof(rest, proof_items);
    return NextResponse.json({ profile });
  } catch (err) {
    const msg = (err as Error).message || 'Failed to save profile';
    return NextResponse.json({ error: msg }, { status: msg === 'Unauthorized' ? 401 : 500 });
  }
}
