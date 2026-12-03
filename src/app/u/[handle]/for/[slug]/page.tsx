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
    <div className="min-h-dvh bg-[#fbfaf8] text-[#141413]">
      <main className="mx-auto max-w-[720px] px-5 py-12 sm:py-16">
        <div className="rounded-2xl border border-[#e6e3db] bg-white p-6 shadow-2xs sm:p-10">
          <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[#efede7] pb-5">
            {profile.portfolio_url ? (
              <a
                href={profile.portfolio_url}
                target="_blank"
                rel="noreferrer"
                className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#52514d] hover:text-[#141413]"
              >
                {profile.full_name}
              </a>
            ) : (
              <span className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#52514d]">
                {profile.full_name}
              </span>
            )}
            <span className="rounded-full border border-[#fed7aa] bg-[#fff7ed] px-3 py-1 font-mono-code text-[11px] font-medium text-[#c2410c]">
              Brief for {item.company}
            </span>
          </header>

          <section className="mt-8">
            <h1 className="text-3xl font-semibold leading-[1.08] tracking-[-0.035em] text-[#141413] sm:text-5xl">
              Hi {founderFirst} — I want to build at {item.company} this summer.
            </h1>
            <p className="mt-4 max-w-[60ch] text-base leading-relaxed text-[#52514d]">{item.one_liner}</p>
          </section>

          <dl className="mt-7 grid grid-cols-2 gap-2.5 sm:grid-cols-4" aria-label="Quick logistics">
            <div className="rounded-lg border border-[#efede7] bg-[#fbfaf8] p-3">
              <dt className="font-mono-code text-[10px] uppercase tracking-wider text-[#696862]">Location</dt>
              <dd className="mt-1 font-mono-code text-xs font-medium text-[#141413]">{profile.location}</dd>
            </div>
            <div className="rounded-lg border border-[#efede7] bg-[#fbfaf8] p-3">
              <dt className="font-mono-code text-[10px] uppercase tracking-wider text-[#696862]">Availability</dt>
              <dd className="mt-1 font-mono-code text-xs font-medium text-[#141413]">{profile.availability}</dd>
            </div>
            <div className="rounded-lg border border-[#efede7] bg-[#fbfaf8] p-3">
              <dt className="font-mono-code text-[10px] uppercase tracking-wider text-[#696862]">Work auth</dt>
              <dd className="mt-1 font-mono-code text-xs font-medium text-[#141413]">{profile.work_auth}</dd>
            </div>
            <div className="rounded-lg border border-[#efede7] bg-[#fbfaf8] p-3">
              <dt className="font-mono-code text-[10px] uppercase tracking-wider text-[#696862]">Education</dt>
              <dd className="mt-1 font-mono-code text-xs font-medium text-[#141413]">{profile.school || 'CS Student'}</dd>
            </div>
          </dl>

          <section className="mt-10">
            <h2 className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#f26522]">
              01 · Why {item.company}
            </h2>
            <p className="mt-2.5 text-[15px] leading-relaxed text-[#262624]">{item.page_data.why}</p>
          </section>

          <section className="mt-9">
            <h2 className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#f26522]">
              02 · Verified proof
            </h2>
            <ul className="mt-3 space-y-2" role="list">
              {(item.page_data.bring || []).map((bullet, idx) => (
                <li
                  key={idx}
                  className="relative rounded-lg border border-[#efede7] bg-[#fbfaf8] py-3 pl-8 pr-4 text-sm leading-relaxed text-[#262624]"
                >
                  <span className="absolute left-3 top-3 font-mono-code text-[#f26522]" aria-hidden="true">→</span>
                  {bullet}
                </li>
              ))}
            </ul>
          </section>

          <section className="mt-9 rounded-xl border border-[#fed7aa] bg-[#fffaf6] p-5 sm:p-6">
            <h2 className="font-mono-code text-xs font-medium uppercase tracking-wider text-[#c2410c]">
              03 · First 2-week project idea: {item.page_data.first_project_title}
            </h2>
            <div className="mt-2.5 space-y-2.5 text-sm leading-relaxed text-[#262624]">
              {(item.page_data.first_project || []).map((para, idx) => (
                <p key={idx}>{para}</p>
              ))}
            </div>
          </section>

          <section className="mt-9 border-t border-[#efede7] pt-7">
            <h2 className="text-xl font-semibold tracking-tight text-[#141413]">5 minutes this week or next?</h2>
            <p className="mt-1.5 text-sm text-[#52514d]">
              Happy to jump on a quick 5-minute call or stop by your {item.hq} office.
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-2.5">
              <a
                href={mailto}
                className="inline-flex min-h-10 items-center rounded-lg bg-[#f26522] px-4 py-2 text-xs font-medium text-white hover:bg-[#d95314]"
              >
                Email {senderFirst} ↗
              </a>
              {profile.resume_url && (
                <a
                  href={profile.resume_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex min-h-10 items-center rounded-lg border border-[#cfcbc0] bg-white px-3.5 py-2 text-xs font-medium text-[#141413] hover:border-[#141413]"
                >
                  Resume
                </a>
              )}
              {profile.portfolio_url && (
                <a
                  href={profile.portfolio_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex min-h-10 items-center rounded-lg border border-[#cfcbc0] bg-white px-3.5 py-2 text-xs font-medium text-[#141413] hover:border-[#141413]"
                >
                  Portfolio
                </a>
              )}
              {profile.linkedin_url && (
                <a
                  href={profile.linkedin_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex min-h-10 items-center rounded-lg border border-[#cfcbc0] bg-white px-3.5 py-2 text-xs font-medium text-[#141413] hover:border-[#141413]"
                >
                  LinkedIn
                </a>
              )}
              {profile.github_url && (
                <a
                  href={profile.github_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex min-h-10 items-center rounded-lg border border-[#cfcbc0] bg-white px-3.5 py-2 text-xs font-medium text-[#141413] hover:border-[#141413]"
                >
                  GitHub
                </a>
              )}
            </div>
          </section>
        </div>

        {/* Viral acquisition badge on Free & Starter */}
        {showViralBadge && (
          <footer className="mt-6 text-center">
            <Link
              href="/"
              className="inline-flex items-center gap-2 rounded-full border border-[#e6e3db] bg-white px-3.5 py-1.5 font-mono-code text-[11px] text-[#696862] transition hover:border-[#f26522] hover:text-[#141413]"
            >
              <span className="inline-flex h-4 w-4 items-center justify-center rounded-[3px] bg-[#f26522] text-[9px] font-semibold text-white">
                W
              </span>
              <span>Made with <strong className="text-[#141413]">Warmdoor</strong> · create your own founder briefs →</span>
            </Link>
          </footer>
        )}
      </main>
    </div>
  );
}
