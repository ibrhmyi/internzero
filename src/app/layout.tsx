import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Jobhunter — Founder-direct outreach for CS & SWE interns',
  description:
    'Skip the 800-applicant job portal. Every day, get freshly funded startups, verified founder contacts, grounded 110-word emails, and bespoke /for pitch pages.',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-dvh bg-[#0a0a09] text-[#f1f0ea] selection:bg-[#f1f0ea] selection:text-[#0a0a09]">
        {children}
      </body>
    </html>
  );
}
