import { NextResponse } from 'next/server';
import { requireUser, withinDailyCap } from '@/lib/auth';
import { featureOn } from '@/lib/admin';
import { geminiTry } from '@/lib/gemini';
export const maxDuration = 60;
const wav = (pcm: Buffer, rate = 24000) => {
  const h = Buffer.alloc(44); h.write('RIFF', 0); h.writeUInt32LE(36 + pcm.length, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20);
  h.writeUInt16LE(1, 22); h.writeUInt32LE(rate, 24); h.writeUInt32LE(rate * 2, 28); h.writeUInt16LE(2, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(pcm.length, 40);
  return Buffer.concat([h, pcm]);
};
/** The model reads out whatever it is given, so no instructions go in with the text. Only tidy markdown marks that would be spoken aloud. */
const spoken = (t: string) => t.replace(/```[\s\S]*?```/g, ' ').replace(/[*_`#>|~]+/g, '').replace(/^\s*[-+]\s+/gm, '').replace(/\s+\n/g, '\n').trim();
export async function POST(req: Request) {
  const user = await requireUser(12); if (!user) return NextResponse.json({ error: 'unauthorized or rate limited' }, { status: 401 });
  if (!(await featureOn('listen'))) return NextResponse.json({ error: 'This feature is switched off right now.' }, { status: 403 });
  if (!(await withinDailyCap(user.id, 'ai', 150))) return NextResponse.json({ error: 'You have used today\'s allowance for AI help. It resets tomorrow.' }, { status: 429 });
  const { text, voice } = await req.json() as { text: string; voice?: string };
  if (!text || text.length > 3000) return NextResponse.json({ error: 'text must be 1-3000 characters' }, { status: 400 });
  try {
    const j = await geminiTry(process.env.GEMINI_TTS_MODELS, {
      contents: [{ parts: [{ text: spoken(text) }] }],
      generationConfig: { responseModalities: ['AUDIO'], speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: voice || 'Kore' } } } },
    });
    const d = j.candidates[0].content.parts[0].inlineData as { data: string; mimeType: string };
    const raw = Buffer.from(d.data, 'base64');
    const out = /wav/i.test(d.mimeType) ? raw : wav(raw, Number(/rate=(\d+)/.exec(d.mimeType)?.[1] || 24000));
    return new NextResponse(new Uint8Array(out), { headers: { 'Content-Type': 'audio/wav', 'Cache-Control': 'private, max-age=3600' } });
  } catch (e: any) { return NextResponse.json({ error: e.message }, { status: 502 }); }
}
