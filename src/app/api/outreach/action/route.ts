import { NextResponse } from 'next/server';
import { z } from 'zod';
import { applyOutreachAction } from '@/lib/store';

const ActionSchema = z.object({
  slug: z.string().regex(/^[a-z0-9-]{1,80}$/),
  kind: z.enum(['SEND', 'FOLLOWUP', 'REPLIED', 'CLOSE', 'UNDO']),
});

export async function POST(request: Request) {
  try {
    const parsed = ActionSchema.safeParse(await request.json());
    if (!parsed.success) {
      return NextResponse.json({ error: 'Invalid action payload' }, { status: 400 });
    }
    const result = await applyOutreachAction(parsed.data.slug, parsed.data.kind);
    if (!result.item) return NextResponse.json({ error: 'Startup not found' }, { status: 404 });
    return NextResponse.json(result);
  } catch (err) {
    const msg = (err as Error).message || 'Action failed';
    return NextResponse.json({ error: msg }, { status: msg === 'Unauthorized' ? 401 : 500 });
  }
}
