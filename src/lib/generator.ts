import { GoogleGenAI } from '@google/genai';
import type { OutreachItem, ProofItem, StartupRecord, UserProfile } from './types';

function firstName(fullName: string): string {
  return (fullName || 'there').trim().split(/\s+/)[0];
}

function getGenAI() {
  const key = process.env.GEMINI_API_KEY;
  if (!key) return null;
  return new GoogleGenAI({ apiKey: key });
}

function stableHash(input: string): number {
  let h = 2166136261;
  for (let i = 0; i < input.length; i++) {
    h ^= input.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return Math.abs(h);
}

export interface ExtractedResumeResult {
  profilePatch: Partial<Pick<UserProfile, 'full_name' | 'handle' | 'email' | 'school' | 'github_url' | 'linkedin_url' | 'portfolio_url'>>;
  proofItems: ProofItem[];
}

export async function extractResumeProfile(rawText: string): Promise<ExtractedResumeResult> {
  const clean = rawText.replace(/\r/g, '').trim();
  const emailMatch = clean.match(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/i);
  const githubMatch = clean.match(/https?:\/\/(?:www\.)?github\.com\/[A-Za-z0-9_-]+/i);
  const linkedinMatch = clean.match(/https?:\/\/(?:www\.)?linkedin\.com\/in\/[A-Za-z0-9_-]+/i);
  const lines = clean
    .split(/\n+/)
    .map((l) => l.trim())
    .filter(Boolean);

  // Best-effort name from first short non-URL, non-email line
  const probableName = lines.find(
    (l) => l.length >= 4 && l.length <= 42 && !l.includes('@') && !l.includes('http') && /^[A-Za-z .'-]+$/.test(l)
  );
  const schoolLine = lines.find((l) => /(university|institute|college|stanford|berkeley|mit|waterloo|cmu|minerva)/i.test(l));

  const patch: ExtractedResumeResult['profilePatch'] = {};
  if (probableName) {
    patch.full_name = probableName;
    patch.handle = probableName.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 24) || 'builder';
  }
  if (emailMatch) patch.email = emailMatch[0];
  if (githubMatch) patch.github_url = githubMatch[0];
  if (linkedinMatch) patch.linkedin_url = linkedinMatch[0];
  if (schoolLine) patch.school = schoolLine.slice(0, 90);

  const proofItems = await extractProofItemsFromResume(clean);
  return { profilePatch: patch, proofItems };
}

export async function extractProofItemsFromResume(rawText: string): Promise<ProofItem[]> {
  const ai = getGenAI();
  if (ai && rawText.trim().length > 40) {
    try {
      const response = await ai.models.generateContent({
        model: 'gemini-2.5-flash',
        contents: `Extract 4 to 6 concrete, quantified proof items from this resume/bio for founder cold outreach.
STRICT RULES:
- Never invent any metric, title, company, or outcome not explicitly in the text.
- Each item must have: category (short tag like "Founder", "ML", "Infra", "Internship", "Hackathon"), title, metric (numbers-first headline), description (1 crisp sentence), optional url.
Return ONLY valid JSON array: [{"category":"...","title":"...","metric":"...","description":"...","url":""}].

SOURCE TEXT:
${rawText.slice(0, 8000)}`,
        config: { responseMimeType: 'application/json' },
      });
      const parsed = JSON.parse(response.text || '[]');
      if (Array.isArray(parsed) && parsed.length > 0) {
        return parsed.slice(0, 6).map((item, idx) => ({
          id: `extracted-${Date.now()}-${idx}`,
          category: String(item.category || 'Project').slice(0, 28),
          title: String(item.title || 'Project').slice(0, 80),
          metric: String(item.metric || '').slice(0, 80),
          description: String(item.description || '').slice(0, 240),
          url: item.url ? String(item.url) : '',
        }));
      }
    } catch {
      // Fall through to deterministic extraction
    }
  }

  const lines = rawText
    .split(/\n+/)
    .map((l) => l.replace(/^[-•*▪]\s*/, '').trim())
    .filter((l) => l.length > 28 && !/^education$|^experience$|^skills$|^projects$/i.test(l));

  // Prefer lines containing numbers/metrics so proof is concrete
  const ranked = [...lines].sort((a, b) => {
    const hasNum = (s: string) => (/\d/.test(s) ? 1 : 0);
    return hasNum(b) - hasNum(a);
  });

  if (ranked.length === 0) return [];

  return ranked.slice(0, 5).map((line, idx) => {
    const metricMatch = line.match(/(\$?\d[\d,.]*[KMBkmb+%]?(?:\s+[a-zA-Z]+)?)/);
    const titlePart = line.split(/[:—–|-]/)[0]?.trim() || `Highlight ${idx + 1}`;
    return {
      id: `parsed-${Date.now()}-${idx}`,
      category: idx === 0 ? 'Experience' : 'Project',
      title: titlePart.slice(0, 52),
      metric: metricMatch ? metricMatch[0] : 'Shipped in production',
      description: line.slice(0, 220),
      url: '',
    };
  });
}

function rankProofForStartup(proofItems: ProofItem[], startup: StartupRecord): ProofItem[] {
  const hay = `${startup.company} ${startup.one_liner} ${startup.domains.join(' ')}`.toLowerCase();
  const keywords = hay.split(/[^a-z0-9]+/).filter((w) => w.length > 3);
  return [...proofItems].sort((a, b) => {
    const score = (p: ProofItem) => {
      const text = `${p.category} ${p.title} ${p.metric} ${p.description}`.toLowerCase();
      return keywords.reduce((acc, kw) => acc + (text.includes(kw) ? 1 : 0), 0);
    };
    return score(b) - score(a);
  });
}

const ANGLE_NAMES = ['direct-hook', 'first-project-lead', 'builder-peer', 'momentum-hook'] as const;

function buildFallbackOutreach(profile: UserProfile, startup: StartupRecord, appUrl: string): Omit<OutreachItem, 'id' | 'followup_due'> {
  const contact = startup.contacts[0] || {
    name: 'Founder',
    title: 'Co-founder',
    email: '',
    email_confidence: 'unknown' as const,
    linkedin: '',
  };
  const founderFirst = firstName(contact.name);
  const senderFirst = firstName(profile.full_name);
  const topProof = rankProofForStartup(profile.proof_items, startup).slice(0, 3);
  const p1 = topProof[0];
  const p2 = topProof[1];
  const shortHost = appUrl.replace(/^https?:\/\//, '').replace(/\/$/, '');
  const pageUrlDisplay = `${shortHost}/u/${profile.handle}/for/${startup.slug}`;
  const angleIdx = stableHash(`${profile.handle}:${startup.slug}`) % ANGLE_NAMES.length;
  const stageShort = startup.stage.split('·')[0].trim();

  const proofA = p1 ? `${p1.title} (${p1.metric || p1.description.slice(0, 60)})` : profile.headline;
  const proofB = p2 ? `${p2.title} (${p2.metric || p2.description.slice(0, 55)})` : '';
  const combinedProof = [proofA, proofB].filter(Boolean).join(' and ');

  const projectTitle = `a public benchmark & starter kit for ${startup.company}`;
  const signOff = `${senderFirst}\n${profile.portfolio_url ? profile.portfolio_url.replace(/^https?:\/\//, '') : pageUrlDisplay}`;

  let subject = `5 minutes? ${profile.location === 'San Francisco' ? 'SF ' : ''}intern for ${startup.company}`;
  let emailBody = '';

  if (angleIdx === 0) {
    subject = `${startup.company} summer intern — 5 min?`;
    emailBody = `Hi ${founderFirst},

${startup.one_liner} That's a sharp wedge, and I want to help build it at ${startup.company} this summer.

Previously I shipped ${combinedProof}. I study at ${profile.school || 'university'} and can move straight into production code.

I put together a quick one-pager with a concrete first-project idea for ${startup.company}: ${pageUrlDisplay}

Free for a 5-minute call this week or next? I'm in ${profile.location} (${profile.availability}; ${profile.work_auth}).

${signOff}`;
  } else if (angleIdx === 1) {
    subject = `Quick idea for ${startup.company}`;
    emailBody = `Hi ${founderFirst},

I spent time looking at ${startup.company} and wrote up a short first-project idea (${projectTitle}): ${pageUrlDisplay}

Quick context on me: ${combinedProof}. I'm at ${profile.school || 'university'}, based in ${profile.location}, and looking for a summer engineering internship (${profile.availability}; ${profile.work_auth}).

If you have 5 minutes this week or next, I'd love to hear what's actually top of your backlog instead of guessing from the outside.

${signOff}`;
  } else if (angleIdx === 2) {
    subject = `Builder in ${profile.location} -> ${startup.company}`;
    emailBody = `Hi ${founderFirst},

Short note: I want to intern on the engineering team at ${startup.company} this summer.

Proof I ship: ${proofA}.${proofB ? ` Also built ${proofB}.` : ''} ${profile.school ? `Studying at ${profile.school}.` : ''}

I wrote a 60-second brief specifically for ${startup.company}: ${pageUrlDisplay}

Worth a 5-minute chat? In ${profile.location}, available ${profile.availability} (${profile.work_auth}).

${signOff}`;
  } else {
    subject = `Congrats on ${stageShort} — ${startup.company} intern?`;
    emailBody = `Hi ${founderFirst},

Congrats on ${startup.company}'s momentum (${stageShort}). ${startup.one_liner}

I'd love to join as a summer intern and contribute right away. My background: ${combinedProof}, studying at ${profile.school || 'university'}.

Here is a one-page brief I made for you: ${pageUrlDisplay}

Do you have 5 minutes for a call this week or next? I'm in ${profile.location} (${profile.availability}; ${profile.work_auth}).

${signOff}`;
  }

  const linkedinNote = `Hi ${founderFirst} — ${profile.school ? profile.school.split('(')[0].trim() : 'CS'} builder in ${profile.location}. ${p1 ? `Shipped ${p1.title} (${p1.metric}). ` : ''}Sent a quick note + one-pager about interning at ${startup.company} this summer. 5 min sometime?`.slice(0, 295);

  return {
    slug: startup.slug,
    company: startup.company,
    one_liner: startup.one_liner,
    website: startup.website,
    hq: startup.hq,
    stage: startup.stage,
    fit_note: `Matched on ${startup.domains.slice(0, 2).join(' + ') || 'startup stage'} · angle: ${ANGLE_NAMES[angleIdx]} · proof: ${p1?.title || 'profile'}.`,
    sources: startup.sources,
    contacts: startup.contacts,
    status: 'ready',
    email_subject: subject,
    email_body: emailBody,
    linkedin_note: linkedinNote,
    followups: [
      `Hi ${founderFirst}, quick bump. Happy to stop by for 5 minutes in ${profile.location} or hop on a quick call. The brief is at ${pageUrlDisplay}. ${senderFirst}`,
      `Hi ${founderFirst}, last note from me. If a summer intern isn't on the plan right now, no worries. If that changes, I'd love to help build ${startup.company}. ${senderFirst}`,
    ],
    page_data: {
      why: `${startup.one_liner} With ${startup.stage}, you're moving fast on a problem that directly overlaps with what I already build.`,
      bring: topProof.length
        ? topProof.map((p) => `${p.title}${p.metric ? ` (${p.metric})` : ''}: ${p.description}`)
        : [profile.headline || 'Production engineering, fast execution, and end-to-end ownership.'],
      first_project_title: projectTitle,
      first_project: [
        `Build a reproducible public benchmark and developer starter workflow demonstrating ${startup.company} on 10 real-world production scenarios, highlighting latency, accuracy, and edge cases.`,
        `It gives prospective users concrete proof to try ${startup.company} immediately and gives your team an automated regression check. It's an outsider's first idea; I'd rather work on whatever you need most.`,
      ],
    },
    sent_on: null,
    followups_sent: [],
    replied_on: null,
    gmail_draft_id: null,
  };
}

export async function generateOutreachForStartup(
  profile: UserProfile,
  startup: StartupRecord,
  appUrl: string
): Promise<Omit<OutreachItem, 'id' | 'followup_due'>> {
  const ai = getGenAI();
  const fallback = buildFallbackOutreach(profile, startup, appUrl);
  if (!ai) return fallback;

  const shortHost = appUrl.replace(/^https?:\/\//, '').replace(/\/$/, '');
  const pageUrlDisplay = `${shortHost}/u/${profile.handle}/for/${startup.slug}`;
  const contact = startup.contacts[0];
  const angle = ANGLE_NAMES[stableHash(`${profile.handle}:${startup.slug}`) % ANGLE_NAMES.length];

  try {
    const prompt = `You write razor-sharp founder cold outreach for CS/SWE students seeking startup internships.
STRICT GUARDRAILS:
- ONLY use facts about the candidate from CANDIDATE JSON. NEVER invent metrics, titles, schools, or projects.
- Style angle to use: "${angle}" (avoid repetitive cookie-cutter phrasing).
- Email body: 85 to 120 words. Direct, confident, warm. Zero exclamation marks, zero buzzwords ("passionate", "synergy", "I hope this finds you well").
- Must include the brief URL: ${pageUrlDisplay}
- Must ask for a 5-minute call and state availability (${profile.availability}) & work auth (${profile.work_auth}).
- LinkedIn note: <= 280 characters.
- First project idea: concrete, modest, outsider's first idea tied directly to ${startup.company}'s product.

CANDIDATE:
${JSON.stringify({
  full_name: profile.full_name,
  school: profile.school,
  location: profile.location,
  availability: profile.availability,
  work_auth: profile.work_auth,
  portfolio_url: profile.portfolio_url,
  proof_items: profile.proof_items,
})}

STARTUP:
${JSON.stringify({
  company: startup.company,
  one_liner: startup.one_liner,
  stage: startup.stage,
  hq: startup.hq,
  primary_contact: contact,
})}

Return ONLY JSON matching:
{
  "fit_note": "1-sentence match rationale",
  "email_subject": "short plain subject",
  "email_body": "85-120 word email",
  "linkedin_note": "<=280 char note",
  "followups": ["day 4 one-line bump", "day 10 polite final note"],
  "page_data": {
    "why": "2-3 specific sentences about why this startup",
    "bring": ["bullet 1", "bullet 2", "bullet 3"],
    "first_project_title": "short lowercase phrase",
    "first_project": ["paragraph 1", "paragraph 2"]
  }
}`;

    const res = await ai.models.generateContent({
      model: 'gemini-2.5-flash',
      contents: prompt,
      config: { responseMimeType: 'application/json' },
    });

    const parsed = JSON.parse(res.text || '{}');
    if (!parsed.email_body || !parsed.page_data?.why) return fallback;

    return {
      ...fallback,
      fit_note: String(parsed.fit_note || fallback.fit_note),
      email_subject: String(parsed.email_subject || fallback.email_subject),
      email_body: String(parsed.email_body || fallback.email_body),
      linkedin_note: String(parsed.linkedin_note || fallback.linkedin_note).slice(0, 298),
      followups:
        Array.isArray(parsed.followups) && parsed.followups.length >= 2
          ? parsed.followups.slice(0, 2).map(String)
          : fallback.followups,
      page_data: {
        why: String(parsed.page_data.why || fallback.page_data.why),
        bring: Array.isArray(parsed.page_data.bring) && parsed.page_data.bring.length
          ? parsed.page_data.bring.slice(0, 3).map(String)
          : fallback.page_data.bring,
        first_project_title: String(parsed.page_data.first_project_title || fallback.page_data.first_project_title),
        first_project: Array.isArray(parsed.page_data.first_project) && parsed.page_data.first_project.length
          ? parsed.page_data.first_project.slice(0, 2).map(String)
          : fallback.page_data.first_project,
      },
    };
  } catch {
    return fallback;
  }
}
