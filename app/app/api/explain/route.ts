import { NextResponse } from 'next/server';
import { requireUser, withinDailyCap } from '@/lib/auth';
import { featureOn } from '@/lib/admin';
import { geminiTry, textOf } from '@/lib/gemini';
export const maxDuration = 60;
const LEN: Record<string, [number, string]> = { short: [140, 'about one minute'], standard: [300, 'about two minutes'], deep: [420, 'about three minutes'] };
export async function POST(req: Request) {
  const user = await requireUser(10); if (!user) return NextResponse.json({ error: 'unauthorized or rate limited' }, { status: 401 });
  if (!(await featureOn('ask'))) return NextResponse.json({ error: 'This feature is switched off right now.' }, { status: 403 });
  if (!(await withinDailyCap(user.id, 'ai', 150))) return NextResponse.json({ error: 'You have used today\'s allowance for AI help. It resets tomorrow.' }, { status: 429 });
  const { topic, length } = await req.json() as { topic: string; length?: string };
  const t = (topic || '').trim(); if (t.length < 2 || t.length > 1500) return NextResponse.json({ error: 'topic must be 2-1500 characters' }, { status: 400 });
  const [words, mins] = LEN[length || 'standard'] || LEN.standard;
  const prompt =
    `Write the script of a spoken audio lesson for an aspirant of the UPSC Engineering Services Examination, Mechanical Engineering, on this request:\n"${t}"\n\n` +
    `Rules:\n- Actually teach the subject; never repeat or read the request back. Start directly with the topic.\n- About ${words} words, ${mins} when spoken.\n` +
    `- Order: what it is and why it matters, how it works with an intuitive picture, the key formulas, one short worked example with numbers, the points and traps that appear in the objective papers, and a three-line recap.\n` +
    `- Plain spoken English only. No markdown, no bullet symbols, no LaTeX, no headings, no emojis, no stage directions.\n` +
    `- Say every formula in words, for example "omega p equals I times omega times omega s" or "torque equals the rate of change of angular momentum". Spell units out ("newton metres", "radians per second").\n` +
    `- Be correct. If something depends on convention, say which one you use.`;
  try {
    const j = await geminiTry(process.env.GEMINI_TEXT_MODELS, { contents: [{ parts: [{ text: prompt }] }], generationConfig: { temperature: 0.5, maxOutputTokens: 1400 } });
    let script = textOf(j).replace(/[*#_`$\\]/g, '').replace(/\s+\n/g, '\n').trim();
    if (script.length < 80) throw new Error('The model returned too little text. Try again.');
    if (script.length > 2950) { script = script.slice(0, 2950); script = script.slice(0, Math.max(script.lastIndexOf('. '), script.lastIndexOf('.\n')) + 1); }
    return NextResponse.json({ script });
  } catch (e: any) { return NextResponse.json({ error: e.message }, { status: 502 }); }
}
