import Link from 'next/link';
import { notFound } from 'next/navigation';
import { getPublicPitchPage } from '@/lib/store';
import { PLANS } from '@/lib/types';

export const dynamic = 'force-dynamic';

export default async function PublicPitchPage({
  params,
}: {
  params: Promise<{ handle: string; slug: string }>;
}) {
  const { handle, slug } = await params;
  const data = await getPublicPitchPage(handle, slug);
  if (!data) notFound();

  const { profile, item } = data;
  const founderFirst = (item.contacts[0]?.name || 'there').split(/\s+/)[0];
  const senderFirst = (profile.full_name || 'me').split(/\s+/)[0];
  const mailto = `mailto:${encodeURIComponent(profile.email)}?subject=${encodeURIComponent(`Re: ${item.email_subject}`)}`;
  const showViralBadge = !PLANS[profile.plan].whiteLabelPages;

  return (
    <div className="min-h-dvh bg-[#0a0a09] text-[#f1f0ea]">
      <main className="mx-auto max-w-[740px] px-6 py-12 sm:py-20">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[#262622] pb-6">
          {profile.portfolio_url ? (
            <a
              href={profile.portfolio_url}
              target="_blank"
              rel="noreferrer"
              className="font-mono-code text-xs uppercase tracking-[0.14em] text-[#9e9d95] hover:text-[#f1f0ea]"
            >
              {profile.full_name}
            </a>
          ) : (
            <span className="font-mono-code text-xs uppercase tracking-[0.14em] text-[#9e9d95]">
              {profile.full_name}
            </span>
          )}
          <span className="rounded-full border border-[#3a3a34] bg-[#141412] px-3 py-1 font-mono-code text-[11px] uppercase tracking-[0.1em] text-[#f7c96e]">
            Prepared for {item.company}
          </span>
        </header>

        <section className="mt-10">
          <h1 className="font-serif-display text-4xl leading-[1.04] tracking-tight text-[#f1f0ea] sm:text-6xl">
            Hi {founderFirst}. I want to build at {item.company} this summer.
          </h1>
          <p className="mt-5 max-w-[60ch] text-base leading-relaxed text-[#9e9d95]">{item.one_liner}</p>
        </section>

        <dl className="mt-10 grid grid-cols-2 gap-3 sm:grid-cols-4" aria-label="Quick logistics">
          <div className="rounded-xl border border-[#262622] bg-[#121210] p-3.5">
            <dt className="font-mono-code text-[10px] uppercase tracking-widest text-[#9e9d95]">Location</dt>
            <dd className="mt-1 font-mono-code text-xs text-[#f1f0ea]">{profile.location}</dd>
          </div>
          <div className="rounded-xl border border-[#262622] bg-[#121210] p-3.5">
            <dt className="font-mono-code text-[10px] uppercase tracking-widest text-[#9e9d95]">Availability</dt>
            <dd className="mt-1 font-mono-code text-xs text-[#f1f0ea]">{profile.availability}</dd>
          </div>
          <div className="rounded-xl border border-[#262622] bg-[#121210] p-3.5">
            <dt className="font-mono-code text-[10px] uppercase tracking-widest text-[#9e9d95]">Work auth</dt>
            <dd className="mt-1 font-mono-code text-xs text-[#f1f0ea]">{profile.work_auth}</dd>
          </div>
          <div className="rounded-xl border border-[#262622] bg-[#121210] p-3.5">
            <dt className="font-mono-code text-[10px] uppercase tracking-widest text-[#9e9d95]">Education</dt>
            <dd className="mt-1 font-mono-code text-xs text-[#f1f0ea]">{profile.school || 'CS Student'}</dd>
          </div>
        </dl>

        <section className="mt-12">
          <h2 className="flex items-center gap-2.5 font-mono-code text-xs uppercase tracking-[0.12em] text-[#9e9d95]">
            <span className="text-[#6c6b64]" aria-hidden="true">01</span> Why {item.company}
          </h2>
          <p className="mt-3.5 text-[15px] leading-relaxed text-[#d5d4cd]">{item.page_data.why}</p>
        </section>

        <section className="mt-12">
          <h2 className="flex items-center gap-2.5 font-mono-code text-xs uppercase tracking-[0.12em] text-[#9e9d95]">
            <span className="text-[#6c6b64]" aria-hidden="true">02</span> What I&apos;d bring
          </h2>
          <ul className="mt-3.5 space-y-2.5" role="list">
            {(item.page_data.bring || []).map((bullet, idx) => (
              <li
                key={idx}
                className="relative rounded-xl border border-[#262622] bg-[#121210] py-3.5 pl-9 pr-4 text-sm leading-relaxed text-[#d5d4cd]"
              >
                <span className="absolute left-3.5 top-3.5 font-mono-code text-[#6c6b64]" aria-hidden="true">→</span>
                {bullet}
              </li>
            ))}
          </ul>
        </section>

        <section className="mt-12 rounded-2xl border border-[#3a3a34] bg-[#161614] p-6 sm:p-7">
          <h2 className="flex items-center gap-2.5 font-mono-code text-xs uppercase tracking-[0.12em] text-[#f1f0ea]">
            <span className="text-[#7ee28c]" aria-hidden="true">03</span> First idea: {item.page_data.first_project_title}
          </h2>
          <div className="mt-3.5 space-y-3 text-sm leading-relaxed text-[#d5d4cd]">
            {(item.page_data.first_project || []).map((para, idx) => (
              <p key={idx}>{para}</p>
            ))}
          </div>
        </section>

        <section className="mt-12 rounded-2xl border border-[#262622] bg-[#121210] p-6 sm:p-7">
          <h2 className="font-serif-display text-3xl text-[#f1f0ea]">5 minutes this week or next?</h2>
          <p className="mt-2 text-sm leading-relaxed text-[#b8b7af]">
            Happy to jump on a quick 5-minute call or stop by your {item.hq} office.
          </p>
          <div className="mt-5 flex flex-wrap items-center gap-2.5">
            <a
              href={mailto}
              className="inline-flex min-h-10 items-center rounded-lg bg-[#f1f0ea] px-4 py-2 font-mono-code text-xs font-medium text-[#0a0a09] hover:bg-white"
            >
              Email {senderFirst} ↗
            </a>
            {profile.resume_url && (
              <a
                href={profile.resume_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex min-h-10 items-center rounded-lg border border-[#3a3a34] px-3.5 py-2 font-mono-code text-xs text-[#f1f0ea] hover:border-[#9e9d95]"
              >
                Resume
              </a>
            )}
            {profile.portfolio_url && (
              <a
                href={profile.portfolio_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex min-h-10 items-center rounded-lg border border-[#3a3a34] px-3.5 py-2 font-mono-code text-xs text-[#f1f0ea] hover:border-[#9e9d95]"
              >
                Portfolio
              </a>
            )}
            {profile.linkedin_url && (
              <a
                href={profile.linkedin_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex min-h-10 items-center rounded-lg border border-[#3a3a34] px-3.5 py-2 font-mono-code text-xs text-[#f1f0ea] hover:border-[#9e9d95]"
              >
                LinkedIn
              </a>
            )}
            {profile.github_url && (
              <a
                href={profile.github_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex min-h-10 items-center rounded-lg border border-[#3a3a34] px-3.5 py-2 font-mono-code text-xs text-[#f1f0ea] hover:border-[#9e9d95]"
              >
                GitHub
              </a>
            )}
          </div>
        </section>

        {/* Built-in viral distribution loop on Free & Starter plans */}
        {showViralBadge && (
          <footer className="mt-14 border-t border-[#262622] pt-6 text-center">
            <Link
              href="/"
              className="inline-flex items-center gap-2 rounded-full border border-[#262622] bg-[#121210] px-4 py-1.5 font-mono-code text-[11px] text-[#9e9d95] transition hover:border-[#3a3a34] hover:text-[#f1f0ea]"
            >
              <span>Built with</span>
              <span className="text-[#f1f0ea]">jobhunter</span>
              <span>· create your own founder pitch pages →</span>
            </Link>
          </footer>
        )}
      </main>
    </div>
  );
}
