import { NextResponse } from 'next/server';
import { generateNextBatch, getActiveWorkspace } from '@/lib/store';

export async function POST(request: Request) {
  try {
    const body = await request.json().catch(() => ({}));
    const count = typeof body?.count === 'number' ? body.count : undefined;
    const result = await generateNextBatch(count);
    const ws = await getActiveWorkspace();
    return NextResponse.json({ ...result, items: ws.items, profile: ws.profile });
  } catch (err) {
    const msg = (err as Error).message || 'Generation failed';
    return NextResponse.json({ error: msg }, { status: msg === 'Unauthorized' ? 401 : 500 });
  }
}
