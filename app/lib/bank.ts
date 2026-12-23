import type { SupabaseClient } from '@supabase/supabase-js';

/* ---------- types ---------- */
export type QI = { id: string; y: number; p: number; n: number; s: string; t: string; ty: string; img: boolean; un: boolean; key: boolean; cf: number };
export type Mine = { n: number; c: number; lc: boolean | null; at: number; ms: number };
export type Node = { id: string; level: string; parent_id: string | null; name: string; paper: string | null; sort: number };
export type Bank = { list: QI[]; byId: Map<string, QI>; nodes: Map<string, Node>; subjects: Node[]; topicsOf: Map<string, Node[]> };
export type Me = { a: Map<string, Mine>; bm: Set<string>; due: Set<string>; cards: number };
export type Spec = {
  subjects: string[]; topics: string[]; y0: number; y1: number; paper: '' | '1' | '2'; types: string[]; fig: '' | 'with' | 'without';
  status: '' | 'new' | 'seen' | 'wrong' | 'right' | 'bookmarked' | 'due' | 'slow' | 'weak'; hideUnclear: boolean; keyed: boolean;
  order: 'random' | 'newest' | 'oldest' | 'syllabus' | 'weakfirst' | 'hardfirst' | 'stale' | 'interleave'; count: number;
};
export const EMPTY: Spec = { subjects: [], topics: [], y0: 2000, y1: 2026, paper: '', types: [], fig: '', status: '', hideUnclear: false, keyed: false, order: 'random', count: 20 };
export const TYPE_NAMES: Record<string, string> = { conceptual: 'Concept', numerical: 'Numerical', 'assertion-reason': 'Assertion and reason', match: 'Matching', statement: 'Statements' };
export const MARKS = { right: 2, wrongFraction: 1 / 3 };   // ESE prelims: 2 marks, one third negative

/* ---------- loading (one round trip each, cached for the tab) ---------- */
let bankCache: Bank | null = null;
export async function loadBank(sb: SupabaseClient): Promise<Bank> {
  if (bankCache) return bankCache;
  const [idx, nodes] = await Promise.all([sb.rpc('bank_index'), sb.from('syllabus_nodes').select('id,level,parent_id,name,paper,sort').order('sort')]);
  if (idx.error) throw new Error(idx.error.message);
  const all: QI[] = (idx.data as any[]).map((r) => ({ id: r[0], y: r[1], p: r[2], n: r[3], s: r[4], t: r[5], ty: r[6], img: r[7], un: r[8], key: r[9], cf: r[10] }));
  const list = all.filter((q) => q.key); // questions without a verified answer are hidden until their key is loaded
  const nm = new Map<string, Node>(); (nodes.data || []).forEach((x: any) => nm.set(x.id, x));
  const subjects = [...nm.values()].filter((x) => x.level === 'subject').sort((a, b) => a.id.localeCompare(b.id));
  const topicsOf = new Map<string, Node[]>();
  [...nm.values()].filter((x) => x.level === 'topic').sort((a, b) => a.id.localeCompare(b.id)).forEach((t) => { const k = t.parent_id || ''; topicsOf.set(k, [...(topicsOf.get(k) || []), t]); });
  bankCache = { list, byId: new Map(list.map((q) => [q.id, q])), nodes: nm, subjects, topicsOf };
  return bankCache;
}
export async function loadMe(sb: SupabaseClient): Promise<Me> {
  const { data, error } = await sb.rpc('my_state'); if (error) throw new Error(error.message);
  const a = new Map<string, Mine>(); (data.a as any[]).forEach((r) => a.set(r[0], { n: r[1], c: r[2], lc: r[3], at: r[4], ms: r[5] }));
  return { a, bm: new Set(data.b), due: new Set(data.d), cards: data.cards };
}
export const subjectName = (b: Bank, id: string) => b.nodes.get(id)?.name || 'Unclassified';
export const topicName = (b: Bank, id: string) => b.nodes.get(id)?.name || 'Unclassified';
export const label = (q: { id: string }) => q.id.replace('ESE-', '').replace(/-P(\d)-Q0*/, ' / P$1 / Q');

/* ---------- personal difficulty signals ---------- */
export function topicWeakness(b: Bank, me: Me) {
  // weakness 0..1 per topic = 1 - smoothed accuracy; topics with no graded history sit at a neutral 0.5
  const agg = new Map<string, { n: number; c: number; wq: number }>();
  me.a.forEach((m, id) => { const q = b.byId.get(id); if (!q || !q.t || m.lc === null) return; const g = agg.get(q.t) || { n: 0, c: 0, wq: 0 }; g.n += m.n; g.c += m.c; if (m.c < m.n) g.wq++; agg.set(q.t, g); });
  const w = new Map<string, { weak: number; n: number; acc: number; wq: number }>();
  agg.forEach((g, t) => w.set(t, { weak: 1 - (g.c + 1) / (g.n + 2), n: g.n, acc: g.c / g.n, wq: g.wq }));
  return w;
}
const median = (a: number[]) => { if (!a.length) return 0; const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
export function hardness(me: Me, id: string, medMs: number): number {
  const m = me.a.get(id); if (!m) return 0.5;
  const wrong = m.lc === null ? 0.5 : 1 - m.c / m.n; const slow = medMs && m.ms ? Math.min(1, m.ms / (2 * medMs)) : 0.5;
  return 0.7 * wrong + 0.3 * slow;
}

/* ---------- filter, sort, group ---------- */
export function match(b: Bank, me: Me, s: Spec, ignore: 'subjects' | 'topics' | null = null): QI[] {
  const wk = topicWeakness(b, me); const med = median([...me.a.values()].map((m) => m.ms).filter((x) => x > 0));
  return b.list.filter((q) => {
    if (q.y < s.y0 || q.y > s.y1) return false;
    if (s.paper && q.p !== +s.paper) return false;
    if (ignore !== 'subjects' && s.subjects.length && !s.subjects.includes(q.s || '-')) return false;
    if (ignore !== 'topics' && s.topics.length && !s.topics.includes(q.t || '-')) return false;
    if (s.types.length && !s.types.includes(q.ty || 'other')) return false;
    if (s.fig === 'with' && !q.img) return false;
    if (s.hideUnclear && q.un) return false;
    if (s.keyed && !q.key) return false;
    const m = me.a.get(q.id);
    switch (s.status) {
      case 'new': return !m;
      case 'seen': return !!m;
      case 'wrong': return !!m && m.lc === false;
      case 'right': return !!m && m.lc === true;
      case 'bookmarked': return me.bm.has(q.id);
      case 'due': return me.due.has(q.id);
      case 'slow': return !!m && med > 0 && m.ms > 1.5 * med;
      case 'weak': { const t = wk.get(q.t); return !!t && t.wq >= 1; } // any topic you have got a question wrong in
    }
    return true;
  });
}
const shuffle = <T,>(a: T[]) => { const r = [...a]; for (let i = r.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [r[i], r[j]] = [r[j], r[i]]; } return r; };
export function sortQs(b: Bank, me: Me, qs: QI[], order: Spec['order']): QI[] {
  const wk = topicWeakness(b, me); const med = median([...me.a.values()].map((m) => m.ms).filter((x) => x > 0));
  const syl = (q: QI) => (q.t || 'ZZ') + String(2100 - q.y) + String(q.p) + String(q.n).padStart(3, '0');
  switch (order) {
    case 'newest': return [...qs].sort((a, c) => c.y - a.y || a.p - c.p || a.n - c.n);
    case 'oldest': return [...qs].sort((a, c) => a.y - c.y || a.p - c.p || a.n - c.n);
    case 'syllabus': return [...qs].sort((a, c) => syl(a).localeCompare(syl(c)));
    case 'weakfirst': return [...qs].sort((a, c) => (wk.get(c.t)?.weak ?? 0.5) - (wk.get(a.t)?.weak ?? 0.5) || Math.random() - 0.5);
    case 'hardfirst': return [...qs].sort((a, c) => hardness(me, c.id, med) - hardness(me, a.id, med) || Math.random() - 0.5);
    case 'stale': return [...qs].sort((a, c) => (me.a.get(a.id)?.at ?? 0) - (me.a.get(c.id)?.at ?? 0) || Math.random() - 0.5);
    case 'interleave': { // round-robin across topics, weakest topic first, so the same topic never comes twice in a row
      const g = new Map<string, QI[]>(); shuffle(qs).forEach((q) => g.set(q.t || '-', [...(g.get(q.t || '-') || []), q]));
      const keys = [...g.keys()].sort((a, c) => (wk.get(c)?.weak ?? 0.5) - (wk.get(a)?.weak ?? 0.5)); const out: QI[] = [];
      for (let more = true; more;) { more = false; for (const k of keys) { const x = g.get(k)!.shift(); if (x) { out.push(x); more = true; } } }
      return out;
    }
  }
  return shuffle(qs);
}
export const build = (b: Bank, me: Me, s: Spec): QI[] => { const r = sortQs(b, me, match(b, me, s), s.order); return s.count > 0 ? r.slice(0, s.count) : r; };

/** Facet counts: how many questions each subject/topic would give with every OTHER filter applied. */
export function facets(b: Bank, me: Me, s: Spec) {
  const bySubject = new Map<string, number>(); match(b, me, s, 'subjects').forEach((q) => bySubject.set(q.s || '-', (bySubject.get(q.s || '-') || 0) + 1));
  const byTopic = new Map<string, number>(); match(b, me, s, 'topics').forEach((q) => byTopic.set(q.t || '-', (byTopic.get(q.t || '-') || 0) + 1));
  return { bySubject, byTopic };
}

/* ---------- smart sets ---------- */
export type Preset = { key: string; title: string; hint: string; count: number; make: () => QI[]; spec?: Partial<Spec> };
export function presets(b: Bank, me: Me): Preset[] {
  const wk = topicWeakness(b, me); const N = (s: Partial<Spec>) => match(b, me, { ...EMPTY, ...s });
  const weakTopics = [...wk.entries()].filter(([, v]) => v.wq >= 1).sort((a, c) => c[1].weak - a[1].weak).slice(0, 8).map(([t]) => t);
  const mix = (n = 20): QI[] => {
    // daily mix: ~40% due for review, ~30% from your weak topics, ~30% never seen; interleaved by topic, no repeats
    const take = (qs: QI[], k: number, seen: Set<string>) => shuffle(qs.filter((q) => !seen.has(q.id))).slice(0, k).map((q) => (seen.add(q.id), q));
    const seen = new Set<string>(); const due = take(N({ status: 'due' }), Math.round(n * 0.4), seen);
    const weak = take(weakTopics.length ? N({ topics: weakTopics }) : N({ status: 'wrong' }), Math.round(n * 0.3), seen);
    const fresh = take(N({ status: 'new', keyed: false }), n - due.length - weak.length, seen);
    return sortQs(b, me, [...due, ...weak, ...fresh], 'interleave');
  };
  const P: Preset[] = [
    { key: 'mix', title: 'Daily mix', hint: 'Due reviews, weak topics and new questions, interleaved', count: mix().length, make: () => mix() },
    { key: 'due', title: 'Due for review', hint: 'Spaced repetition schedule', count: me.due.size, make: () => N({ status: 'due' }), spec: { status: 'due', order: 'stale' } },
    { key: 'weak', title: 'Weak topics', hint: weakTopics.length ? weakTopics.slice(0, 2).map((t) => topicName(b, t)).join(', ') : 'Needs about 3 graded answers per topic', count: N({ status: 'weak' }).length, make: () => N({ status: 'weak' }), spec: { status: 'weak', order: 'weakfirst' } },
    { key: 'wrong', title: 'Got wrong before', hint: 'Your last answer was wrong', count: N({ status: 'wrong' }).length, make: () => N({ status: 'wrong' }), spec: { status: 'wrong', order: 'stale' } },
    { key: 'new', title: 'Never attempted', hint: 'Fresh questions only', count: N({ status: 'new' }).length, make: () => N({ status: 'new' }), spec: { status: 'new', order: 'interleave' } },
    { key: 'slow', title: 'Slow for you', hint: 'Took over 1.5 times your median time', count: N({ status: 'slow' }).length, make: () => N({ status: 'slow' }), spec: { status: 'slow', order: 'hardfirst' } },
    { key: 'bookmarked', title: 'Bookmarked', hint: 'Questions you starred', count: me.bm.size, make: () => N({ status: 'bookmarked' }), spec: { status: 'bookmarked' } },
  ];
  return P;
}

/* ---------- spaced repetition: a small interval ladder (days) stored in fsrs_cards ---------- */
const LADDER = [0, 1, 3, 7, 16, 35, 80];
export async function srsUpdate(sb: SupabaseClient, qid: string, correct: boolean) {
  const { data } = await sb.from('fsrs_cards').select('stability,reps,lapses').eq('question_id', qid).maybeSingle();
  const step = Math.max(0, Math.min(LADDER.length - 1, Math.round(data?.stability ?? 0)));
  const next = correct ? Math.min(LADDER.length - 1, step + 1) : 0;
  const due = new Date(Date.now() + (next === 0 ? 10 * 60e3 : LADDER[next] * 864e5)).toISOString();
  await sb.from('fsrs_cards').upsert({ question_id: qid, due, stability: next, reps: (data?.reps ?? 0) + 1, lapses: (data?.lapses ?? 0) + (correct ? 0 : 1), last_review: new Date().toISOString(), state: next === 0 ? 1 : 2 }, { onConflict: 'user_id,question_id' });
}

/* ---------- scoring ---------- */
export function score(items: { correct: boolean | null; chosen: string | null }[]) {
  const graded = items.filter((i) => i.chosen && i.correct !== null); const right = graded.filter((i) => i.correct).length; const wrong = graded.length - right;
  const without = right * MARKS.right; const withNeg = without - wrong * MARKS.right * MARKS.wrongFraction;
  return { right, wrong, graded: graded.length, answered: items.filter((i) => i.chosen).length, ungraded: items.filter((i) => i.chosen && i.correct === null).length, without, withNeg, max: items.length * MARKS.right };
}

/* ---------- running session (kept in localStorage so a refresh or lost signal does not lose it) ---------- */
export type Ans = { pick: string | null; ms: number; ch: number; flag: boolean; seen: boolean };
export type Sess = { id: string; mode: 'practice' | 'mock'; title: string; ids: string[]; idx: number; ans: Record<string, Ans>; startedAt: number; endsAt: number | null; minutes: number | null; saved: Record<string, boolean> };
export const SESS_KEY = 'turbo.session';
export const newSess = (mode: Sess['mode'], title: string, ids: string[], minutes: number | null = null): Sess => ({ id: crypto.randomUUID(), mode, title, ids, idx: 0, ans: {}, startedAt: Date.now(), endsAt: minutes ? Date.now() + minutes * 60e3 : null, minutes, saved: {} });
export const saveSess = (s: Sess) => localStorage.setItem(SESS_KEY, JSON.stringify(s));
export const readSess = (): Sess | null => { try { return JSON.parse(localStorage.getItem(SESS_KEY) || 'null'); } catch { return null; } };
