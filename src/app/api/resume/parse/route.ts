import { NextResponse } from 'next/server';
import { extractText } from 'unpdf';
import { extractResumeProfile, generateOutreachForStartup } from '@/lib/generator';
import { DEFAULT_DEMO_PROFILE, SHARED_STARTUPS } from '@/lib/seed-startups';
import { getAppUrl } from '@/lib/store';
import type { OutreachItem, UserProfile } from '@/lib/types';

export async function POST(request: Request) {
  try {
    const contentType = request.headers.get('content-type') || '';
    let rawText = '';

    if (contentType.includes('multipart/form-data')) {
      const form = await request.formData();
      const file = form.get('file');
      const fallbackText = form.get('text');

      if (file && file instanceof File) {
        if (file.size > 5 * 1024 * 1024) {
          return NextResponse.json({ error: 'File too large (max 5 MB).' }, { status: 400 });
        }
        const buf = new Uint8Array(await file.arrayBuffer());
        if (file.name.toLowerCase().endsWith('.pdf') || file.type === 'application/pdf') {
          const parsed = await extractText(buf, { mergePages: true });
          rawText = Array.isArray(parsed.text) ? parsed.text.join('\n') : String(parsed.text || '');
        } else {
          rawText = new TextDecoder('utf-8').decode(buf);
        }
      } else if (typeof fallbackText === 'string') {
        rawText = fallbackText;
      }
    } else {
      const body = await request.json().catch(() => ({}));
      rawText = typeof body?.text === 'string' ? body.text : '';
    }

    if (rawText.trim().length < 25) {
      return NextResponse.json(
        { error: 'Could not read enough text from that file. Try a text-based PDF or paste your resume bullets.' },
        { status: 400 }
      );
    }

    const { profilePatch, proofItems } = await extractResumeProfile(rawText);
    const mergedProfile: UserProfile = {
      ...DEFAULT_DEMO_PROFILE,
      ...profilePatch,
      proof_items: proofItems.length > 0 ? proofItems : DEFAULT_DEMO_PROFILE.proof_items,
    };

    const appUrl = getAppUrl();
    const items: OutreachItem[] = [];
    for (const startup of SHARED_STARTUPS.slice(0, 3)) {
      const gen = await generateOutreachForStartup(mergedProfile, startup, appUrl);
      items.push({ ...gen, id: `custom-${startup.slug}-${Date.now()}`, followup_due: null });
    }

    return NextResponse.json({
      profile: mergedProfile,
      items,
      extractedCount: proofItems.length,
    });
  } catch (err) {
    return NextResponse.json({ error: (err as Error).message || 'Resume parse failed' }, { status: 500 });
  }
}
