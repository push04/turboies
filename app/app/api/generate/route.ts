import { NextResponse } from 'next/server';
import { requireUser, withinDailyCap } from '@/lib/auth';
import { featureOn } from '@/lib/admin';
import { supabaseAdminFetch } from '@/lib/supabase/server';
import { geminiTry, textOf } from '@/lib/gemini';
export const maxDuration = 60;

/* New practice questions written by the model, grounded ONLY in real bank questions of the chosen topic.
   Nothing is stored: the questions are returned to the page and are labelled as AI-written. */
const SYSTEM =
  'You write multiple-choice practice questions for the UPSC Engineering Services Examination (Mechanical Engineering, objective papers). ' +
  'You are given real past-paper questions from ONE topic, with their official answers. Write NEW questions that test the same concepts at the same level and in the same style. ' +
  'Use only concepts, formulas and facts that the given questions rely on; do not bring in other topics. Do not copy a given question: change the numbers, the wording or the angle. ' +
  'Each question has exactly four options A to D and exactly one correct option; work the arithmetic carefully and make sure the marked answer is right. ' +
  'Write every formula, symbol, unit with a power and number with an exponent in LaTeX between single dollar signs, e.g. $\\frac{T_1}{T_2}$ or $\\eta = 1 - \\frac{T_L}{T_H}$; never put maths in plain text and never use $$, markdown or bullet lists. Keep each option short, one line. Keep the explanation to two or three lines. No emojis.';

/* JSON turns a LaTeX "\frac" into a form feed and "\times" into a tab, which is what jumbled the formulas.
   Parse tolerantly, then put the control characters back as backslash commands inside the maths. */
const CTRL: Record<string, string> = { '\f': '\\f', '\t': '\\t', '\b': '\\b', '\r': '\\r', '\v': '\\v', '\x07': '\\a' };
function parseLoose(raw: string) {
  try { return JSON.parse(raw); } catch { return JSON.parse(raw.replace(/\\(?!["\\/bfnrtu])/g, '\\\\')); }
}
function fixMath(t: string) {
  const fix = (m: string) => m.replace(/[\f\t\b\r\v\x07]/g, (c) => CTRL[c] || c).replace(/\n(?=[A-Za-z])/g, '\\n');
  return String(t).replace(/\$\$[\s\S]+?\$\$|\$[^$]+\$/g, fix).replace(/[\f\v\x07\b]/g, '').replace(/\u0000/g, '');
}
export async function POST(req: Request) {
  const user = await requireUser(8); if (!user) return NextResponse.json({ error: 'unauthorized or rate limited' }, { status: 401 });
  if (!(await featureOn('generate'))) return NextResponse.json({ error: 'This feature is switched off right now.' }, { status: 403 });
  if (!(await withinDailyCap(user.id, 'ai', 150))) return NextResponse.json({ error: 'You have used today\'s allowance for AI help. It resets tomorrow.' }, { status: 429 });
  const { topic, count } = await req.json() as { topic: string; count?: number };
  if (!topic || !/^P[12]-S\d{2}-T\d{2}$/.test(topic)) return NextResponse.json({ error: 'choose a topic' }, { status: 400 });
  const n = Math.max(1, Math.min(5, Math.floor(count || 3)));
  const r = await supabaseAdminFetch(`/rest/v1/questions?topic_id=eq.${topic}&answer=not.is.null&unclear=eq.false&select=id,stem,options,answer&limit=60`);
  const pool = (await r.json()) as { id: string; stem: string; options: Record<string, string>; answer: string }[];
  const usable = (pool || []).filter((q) => q.stem && q.stem.length > 25 && q.options && Object.keys(q.options).length === 4);
  if (usable.length < 3) return NextResponse.json({ error: 'This topic has too few answered questions to write from yet. Pick another topic.' }, { status: 422 });
  const seeds = usable.sort(() => Math.random() - 0.5).slice(0, 8);
  const src = seeds.map((q, i) => `Question ${i + 1}: ${q.stem}\n` + Object.entries(q.options).map(([k, v]) => `(${k}) ${v}`).join('\n') + `\nOfficial answer: ${q.answer}`).join('\n\n');
  const prompt = `Past-paper questions from this topic (the text was machine-read from scans and may contain small errors):\n\n${src}\n\nWrite ${n} new questions. Reply with JSON only: {"questions":[{"stem":string,"options":{"A":string,"B":string,"C":string,"D":string},"answer":"A"|"B"|"C"|"D","explanation":string}]}`;
  try {
    const j = await geminiTry(process.env.GEMINI_TEXT_MODELS, { systemInstruction: { parts: [{ text: SYSTEM }] }, contents: [{ role: 'user', parts: [{ text: prompt }] }], generationConfig: { temperature: 0.8, responseMimeType: 'application/json', maxOutputTokens: 4096 } });
    const raw = textOf(j).replace(/^```(?:json)?|```$/gm, '').trim(); const out = parseLoose(raw)?.questions;
    const ok = (Array.isArray(out) ? out : []).filter((q: any) => q?.stem && q?.options && ['A', 'B', 'C', 'D'].every((k) => typeof q.options[k] === 'string') && ['A', 'B', 'C', 'D'].includes(q.answer))
      .slice(0, n).map((q: any) => ({ stem: fixMath(q.stem), options: Object.fromEntries(['A', 'B', 'C', 'D'].map((k) => [k, fixMath(q.options[k])])), answer: q.answer, explanation: fixMath(q.explanation || '') }));
    if (!ok.length) return NextResponse.json({ error: 'The model did not return usable questions. Try again.' }, { status: 502 });
    return NextResponse.json({ questions: ok, from: seeds.length });
  } catch (e: any) { return NextResponse.json({ error: e.message }, { status: 502 }); }
}
