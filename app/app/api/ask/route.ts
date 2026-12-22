import { NextResponse } from 'next/server';
import { requireUser } from '@/lib/auth';
import { supabaseAdminFetch } from '@/lib/supabase/server';
import { geminiTry, textOf, SYSTEM_TUTOR, type Part } from '@/lib/gemini';
export const maxDuration = 60;
export async function POST(req: Request) {
  const user = await requireUser(20); if (!user) return NextResponse.json({ error: 'unauthorized or rate limited' }, { status: 401 });
  const { prompt, qid, history } = await req.json() as { prompt: string; qid?: string; history?: { role: 'user' | 'model'; text: string }[] };
  let image = '', ctx = '';
  if (qid && /^ESE-\d{4}-P[12]-Q\d{3}$/.test(qid)) {
    const im = await supabaseAdminFetch(`/storage/v1/object/question-images/crops/${qid}.png`);
    if (im.ok) image = Buffer.from(await im.arrayBuffer()).toString('base64');
    const qr = await supabaseAdminFetch(`/rest/v1/questions?id=eq.${qid}&select=stem,options`); const q = (await qr.json())?.[0];
    if (q) ctx = `\n\n[Extracted text of the attached question, may contain OCR errors]\n${q.stem}\n${JSON.stringify(q.options)}`;
  }
  if (!prompt || prompt.length > 4000) return NextResponse.json({ error: 'bad prompt' }, { status: 400 });
  const parts: Part[] = [{ text: prompt + ctx }];
  if (image) parts.unshift({ inline_data: { mime_type: 'image/png', data: image } });
  const contents = [...(history || []).slice(-8).map((h) => ({ role: h.role, parts: [{ text: h.text }] })), { role: 'user', parts }];
  try {
    const j = await geminiTry(image ? process.env.GEMINI_VISION_MODELS : process.env.GEMINI_TEXT_MODELS, { systemInstruction: { parts: [{ text: SYSTEM_TUTOR }] }, contents, generationConfig: { temperature: 0.3, maxOutputTokens: 1800 } });
    return NextResponse.json({ text: textOf(j) });
  } catch (e: any) { return NextResponse.json({ error: e.message }, { status: 502 }); }
}
