# Jobhunter SaaS

Multi-tenant founder-direct outreach SaaS for CS students & SWE job-seekers.

## What's included in the MVP
- **Landing page (`/`)** + **Pricing (`/pricing`)**: Free Trial (3 startups), Starter ($39/mo, 5/day), Pro ($79/mo, 10/day + Gmail Draft sync + white-label `/for` pages), and **90-Day Offer Sprint ($99 one-time)** designed to capture LTV upfront before users get hired.
- **Verified Proof Bank (`/onboarding`)**: Paste resume bullets → Gemini extracts quantified proof items (with strict zero-hallucination guardrails) + editable profile, CPT/OPT logistics, and public handle.
- **1-Minute Focus Queue & Pipeline Dashboard (`/app`)**: Queue view + Pipeline view, founder switcher, Email/LinkedIn/Follow-up tabs, 1-click copy, `mailto:`, live `/for` page preview `<dialog>`, `Mark sent & next →`, keyboard shortcuts (`J`/`K`/`C`/`L`/`S`), and on-demand batch generation.
- **Dynamic Hosted Pitch Pages (`/u/[handle]/for/[slug]`)**: Bespoke editorial pitch page per user × startup, with a built-in viral *"Built with Jobhunter"* footer loop on Free/Starter (automatically removed on Pro & Offer Sprint).
- **Shared Funded-Startup Index (`src/lib/seed-startups.ts` + `supabase/schema.sql`)**: Research startups once centrally, match & personalize per user for ~90%+ gross margins.
- **Stripe Billing + Vercel Cron (`/api/stripe/*`, `/api/cron/daily-batch`)**: Ready for production subscriptions, 90-day Sprint checkout, billing portal, and daily automated batches.

## Instant local run (Demo Mode — zero keys required)
```bash
pnpm install
pnpm dev
```
Open `http://localhost:3000`. Without Supabase/Stripe keys set, the app runs in **Local Demo Mode** (persisted in `/tmp/jobhunter-saas-demo-v1.json`) so you can test onboarding, generating batches, `/u/ibrahim/for/vuon`, and upgrading plans right away.

## 5-minute production launch (Vercel + Supabase + Stripe)
1. **Supabase**: Create a project, run `supabase/schema.sql` in the SQL Editor, enable Google OAuth under Authentication → Providers, and add `https://<your-domain>/api/auth/callback` to Redirect URLs.
2. **Stripe**: Create 3 prices (`Starter $39/mo`, `Pro $79/mo`, `Offer Sprint $99 one-time`), point a webhook to `https://<your-domain>/api/stripe/webhook` for `checkout.session.completed`, `customer.subscription.updated`, and `customer.subscription.deleted`.
3. **Gemini API**: Grab a key from Google AI Studio (`GEMINI_API_KEY`).
4. **Deploy to Vercel**: Copy `.env.example` values into Vercel Project Environment Variables and deploy. `vercel.json` runs `/api/cron/daily-batch` every day automatically.
