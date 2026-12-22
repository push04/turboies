const BASE = 'https://generativelanguage.googleapis.com/v1beta/models/';
type Part = { text?: string; inline_data?: { mime_type: string; data: string } };
async function one(model: string, body: unknown, method = 'generateContent') {
  const r = await fetch(`${BASE}${model}:${method}`, {
    method: 'POST', headers: { 'x-goog-api-key': process.env.GEMINI_API_KEY!, 'Content-Type': 'application/json' }, body: JSON.stringify(body), cache: 'no-store', signal: AbortSignal.timeout(40000),
  });
  const j = await r.json();
  if (!r.ok) throw new Error(`${model}: ${j?.error?.message?.slice(0, 140) || r.status}`);
  return j;
}
/** try each model of a comma list in order (spikes and quotas differ per model) */
export async function geminiTry(models: string | undefined, body: unknown, method = 'generateContent') {
  let last: unknown = new Error('no model configured');
  for (const m of (models || '').split(',').map((s) => s.trim()).filter(Boolean)) {
    try { return await one(m, body, method); } catch (e) { last = e; }
  }
  throw last;
}
export const textOf = (j: any): string => (j?.candidates?.[0]?.content?.parts || []).map((p: any) => p.text || '').join('').trim();
export const SYSTEM_TUTOR =
  'You are a calm, precise tutor for the UPSC Engineering Services Examination (Mechanical Engineering, objective papers). ' +
  'Explain step by step, state every formula you use, and keep numbers consistent. Say plainly when a figure or option text looks incomplete, ' +
  'and never present a guessed answer as official. Be concise. No filler, no emojis. ' +
  'Format in Markdown. Write every formula, symbol, fraction, exponent, subscript, unit expression and Greek letter in LaTeX: inline as $...$ and displayed equations as $$...$$ ' +
  '(for example $\\eta = 1 - T_L/T_H$ and $$W = \\int p\\,dV$$). Never use plain-text approximations such as ^ or _ outside LaTeX. ' +
  'Put units in \\mathrm{}. Use a numbered list for steps and a Markdown table for comparisons.';
export type { Part };
