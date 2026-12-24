import { NextResponse } from 'next/server';
import { requireUser, withinDailyCap } from '@/lib/auth';
import { featureOn } from '@/lib/admin';
import { supabaseAdminFetch } from '@/lib/supabase/server';
import { geminiTry, textOf, SYSTEM_TUTOR, type Part } from '@/lib/gemini';
export const maxDuration = 60;
export async function POST(req: Request) {
  const user = await requireUser(20); if (!user) return NextResponse.json({ error: 'unauthorized or rate limited' }, { status: 401 });
  if (!(await featureOn('ask'))) return NextResponse.json({ error: 'This feature is switched off right now.' }, { status: 403 });
  if (!(await withinDailyCap(user.id, 'ai', 150))) return NextResponse.json({ error: 'You have used today\'s allowance for AI help. It resets tomorrow.' }, { status: 429 });
  const { prompt, qid, history, images } = await req.json() as { prompt: string; qid?: string; history?: { role: 'user' | 'model'; text: string; images?: string[] }[]; images?: string[] };
  let image = '', ctx = '';
  if (qid && /^ESE-\d{4}-P[12]-Q\d{3}$/.test(qid)) {
    const im = await supabaseAdminFetch(`/storage/v1/object/question-images/crops/${qid}.png`);
    if (im.ok) image = Buffer.from(await im.arrayBuffer()).toString('base64');
    const qr = await supabaseAdminFetch(`/rest/v1/questions?id=eq.${qid}&select=stem,options`); const q = (await qr.json())?.[0];
    if (q) ctx = `\n\n[Extracted text of the attached question, may contain OCR errors]\n${q.stem}\n${JSON.stringify(q.options)}`;
  }
  const clean = (a?: string[]) => (a || []).filter((x) => typeof x === 'string' && /^[A-Za-z0-9+/=]+$/.test(x) && x.length < 2_000_000).slice(0, 4);
  const mine = clean(images);
  if (!prompt || prompt.length > 4000) return NextResponse.json({ error: 'bad prompt' }, { status: 400 });
  const hint = mine.length ? '\n\n[The attached photo(s) are from the student: a question, a diagram or handwritten working. Read them carefully. If it is handwritten working, first transcribe the key steps, then check each step, point out the first error and why, and give the corrected line. Say plainly if any part is illegible instead of guessing.]' : '';
  const parts: Part[] = [{ text: prompt + ctx + hint }];
  for (const d of mine) parts.unshift({ inline_data: { mime_type: 'image/jpeg', data: d } });
  if (image) parts.unshift({ inline_data: { mime_type: 'image/png', data: image } });
  let budget = 4;
  const past = (history || []).slice(-8).map((h) => { const im = h.role === 'user' ? clean(h.images).slice(0, Math.max(0, budget)) : []; budget -= im.length; return { role: h.role, parts: [...im.map((d) => ({ inline_data: { mime_type: 'image/jpeg', data: d } })), { text: h.text }] as Part[] }; });
  const contents = [...past, { role: 'user', parts }];
  try {
    const j = await geminiTry(image || mine.length || past.some((m) => m.parts.some((x) => x.inline_data)) ? process.env.GEMINI_VISION_MODELS : process.env.GEMINI_TEXT_MODELS, { systemInstruction: { parts: [{ text: SYSTEM_TUTOR }] }, contents, generationConfig: { temperature: 0.3, maxOutputTokens: 1800 } });
    return NextResponse.json({ text: textOf(j) });
  } catch (e: any) { return NextResponse.json({ error: e.message }, { status: 502 }); }
}
