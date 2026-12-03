# Warmdoor

Turn cold startup job outreach into warm founder intros.

**Live demo:** https://iyildiz.me/warmdoor

## Core workflow
- **Instant PDF Resume Onboarding (`/`)**: Drop a PDF resume or paste 3 bullets to extract a verified Proof Bank and generate 3 tailored founder pitches + `/for/<company>` briefs in ~10 seconds.
- **60-Second Focus Queue (`/app`)**: Inline-editable Subject, Email, and LinkedIn note, founder switcher, live `/for` brief preview modal, 1-click Copy / Gmail Draft / `mailto:`, Day 4 & Day 10 follow-up queue, and keyboard shortcuts (`J`/`K`/`C`/`L`/`S`).
- **4-Angle Non-Templated Pitch Engine (`src/lib/generator.ts`)**: Rotates distinct founder outreach angles locked strictly to the user's Proof Bank (zero hallucinated metrics).
- **Shared Funded-Startup Index + Per-Startup Spam Caps (`src/lib/store.ts`)**: Research startups once centrally, cap matches per startup so founders never get spammed.
- **Student-Friendly Pricing (`/pricing`)**: Free ($0, 3 startups) · Starter ($19/mo, 5/day) · Pro ($49/mo, 10/day + Gmail Draft sync + white-label briefs) · **90-Day Sprint ($69 one-time)**.

## 5-minute production setup (Supabase + Stripe + Gemini)
1. **Supabase**: Run `supabase/schema.sql`, enable Google OAuth with callback `https://<your-domain>/warmdoor/api/auth/callback` (or `/api/auth/callback` on a standalone domain).
2. **Stripe**: Create 3 prices (`$19/mo`, `$49/mo`, `$69 one-time`) and point webhook to `/warmdoor/api/stripe/webhook`.
3. **Vercel**: Add keys from `.env.example` and deploy with `CI=1 vercel --prod --yes`.
