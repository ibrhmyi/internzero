import { NextResponse } from 'next/server';
import { z } from 'zod';
import { extractProofItemsFromResume } from '@/lib/generator';

const BodySchema = z.object({
  text: z.string().min(20, 'Paste at least a few bullets from your resume or bio.'),
});

export async function POST(request: Request) {
  try {
    const parsed = BodySchema.safeParse(await request.json());
    if (!parsed.success) {
      return NextResponse.json({ error: parsed.error.issues[0]?.message || 'Invalid text' }, { status: 400 });
    }
    const items = await extractProofItemsFromResume(parsed.data.text);
    return NextResponse.json({ items });
  } catch (err) {
    return NextResponse.json({ error: (err as Error).message || 'Extraction failed' }, { status: 500 });
  }
}
