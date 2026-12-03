import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Warmdoor — Turn cold startup outreach into warm founder intros',
  description:
    'Skip the 800-applicant job portal. Every day, get freshly funded startups, verified founder emails, strictly factual 110-word pitches, and bespoke /for briefs.',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-dvh bg-[#fbfaf8] text-[#141413] selection:bg-[#f26522]/20 selection:text-[#141413]">
        {children}
      </body>
    </html>
  );
}
