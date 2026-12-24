import { NextResponse } from 'next/server';
import { requireUser, aiAllowed } from '@/lib/auth';
import { featureOn } from '@/lib/admin';
import { geminiTry, textOf } from '@/lib/gemini';
export const maxDuration = 60;
export async function POST(req: Request) {
  const user = await requireUser(15); if (!user) return NextResponse.json({ error: 'unauthorized or rate limited' }, { status: 401 });
  if (!(await featureOn('ask'))) return NextResponse.json({ error: 'This feature is switched off right now.' }, { status: 403 });
  { const g = await aiAllowed(user.id); if (!g.ok) return NextResponse.json({ error: g.msg }, { status: 429 }); }
  const { wav } = await req.json() as { wav: string };
  if (!wav || wav.length > 6_000_000) return NextResponse.json({ error: 'audio too large' }, { status: 400 });
  try {
    const j = await geminiTry(process.env.GEMINI_STT_MODELS, { contents: [{ parts: [{ inline_data: { mime_type: 'audio/wav', data: wav } }, { text: 'Transcribe this audio exactly. Output only the transcript.' }] }] });
    return NextResponse.json({ text: textOf(j) });
  } catch (e: any) { return NextResponse.json({ error: e.message }, { status: 502 }); }
}
