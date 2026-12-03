import { NextResponse } from 'next/server';
import { z } from 'zod';
import { updateOutreachContent } from '@/lib/store';

const EditSchema = z.object({
  slug: z.string().regex(/^[a-z0-9-]{1,80}$/),
  email_subject: z.string().min(1).max(200),
  email_body: z.string().min(1).max(4000),
  linkedin_note: z.string().max(300),
});

export async function PATCH(request: Request) {
  try {
    const parsed = EditSchema.safeParse(await request.json());
    if (!parsed.success) {
      return NextResponse.json({ error: parsed.error.issues[0]?.message || 'Invalid edit payload' }, { status: 400 });
    }
    const { slug, email_subject, email_body, linkedin_note } = parsed.data;
    const item = await updateOutreachContent(slug, { email_subject, email_body, linkedin_note });
    return NextResponse.json({ ok: true, item });
  } catch (err) {
    const msg = (err as Error).message || 'Could not save edit';
    return NextResponse.json({ error: msg }, { status: msg === 'Unauthorized' ? 401 : 500 });
  }
}
