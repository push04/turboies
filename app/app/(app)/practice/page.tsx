'use client';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { Suspense, useEffect, useMemo, useRef, useState } from 'react';
import Icon from '@/components/Icon';
import { supabaseBrowser } from '@/lib/supabase/client';
import { Bank, Me, Spec, EMPTY, TYPE_NAMES, loadBank, loadMe, match, build, facets, presets, newSess, saveSess, readSess, SESS_KEY, subjectName, topicName } from '@/lib/bank';
const STATUS: [Spec['status'], string][] = [['', 'Any'], ['new', 'Never attempted'], ['seen', 'Attempted'], ['wrong', 'Wrong before'], ['right', 'Right before'], ['bookmarked', 'Bookmarked'], ['due', 'Due for review'], ['slow', 'Slow for me'], ['weak', 'In weak topics']];
const ORDER: [Spec['order'], string][] = [['random', 'Random'], ['interleave', 'Mixed topics, weakest first'], ['syllabus', 'Grouped by topic (syllabus order)'], ['weakfirst', 'Weakest topics first'], ['hardfirst', 'Hardest for me first'], ['stale', 'Longest ago first'], ['newest', 'Newest year first'], ['oldest', 'Oldest year first']];
const COUNTS = [10, 20, 40, 0];
function Page() {
  const router = useRouter(); const params = useSearchParams(); const sb = useRef(supabaseBrowser()).current;
  const [bank, setBank] = useState<Bank | null>(null); const [me, setMe] = useState<Me | null>(null); const [err, setErr] = useState('');
  const [spec, setSpec] = useState<Spec>(EMPTY); const [open, setOpen] = useState<Record<string, boolean>>({}); const [resume, setResume] = useState<{ n: number; a: number; title: string } | null>(null);
  useEffect(() => {
    (async () => {
      try {
        const [b, m] = await Promise.all([loadBank(sb), loadMe(sb)]); setBank(b); setMe(m);
        const p = params.get('preset'); const pr = p ? presets(b, m).find((x) => x.key === p) : null;
        const tp = params.get('topic'); if (tp) setSpec({ ...EMPTY, topics: [tp] }); else if (pr?.spec) setSpec({ ...EMPTY, ...pr.spec }); else { try { const s = JSON.parse(localStorage.getItem('turbo.spec') || 'null'); if (s) setSpec({ ...EMPTY, ...s }); } catch {} }
        const r = readSess(); if (r && r.mode === 'practice') setResume({ n: r.ids.length, a: Object.values(r.ans).filter((x) => x.pick).length, title: r.title });
      } catch (e: any) { setErr(e.message || 'Could not load the question bank.'); }
    })();
  }, [sb, params]);
  const set = (p: Partial<Spec>) => { const n = { ...spec, ...p }; setSpec(n); localStorage.setItem('turbo.spec', JSON.stringify(n)); };
  const toggle = (k: 'subjects' | 'topics' | 'types', v: string) => set({ [k]: spec[k].includes(v) ? spec[k].filter((x) => x !== v) : [...spec[k], v] } as any);
  const all = useMemo(() => (bank && me ? match(bank, me, spec) : []), [bank, me, spec]);
  const F = useMemo(() => (bank && me ? facets(bank, me, spec) : null), [bank, me, spec]);
  const P = useMemo(() => (bank && me ? presets(bank, me) : []), [bank, me]);
  const start = (ids: string[], title: string) => { if (!ids.length) return; saveSess(newSess('practice', title, ids)); router.push('/practice/run'); };
  const go = () => { if (!bank || !me) return; const qs = build(bank, me, spec); const parts = [spec.subjects.map((s) => subjectName(bank, s)).slice(0, 2).join(', ') || 'All subjects', spec.status ? STATUS.find((x) => x[0] === spec.status)![1] : '']; start(qs.map((q) => q.id), parts.filter(Boolean).join(' / ')); };
  const taken = spec.count > 0 ? Math.min(spec.count, all.length) : all.length;
  const compo = useMemo(() => { if (!bank || !me) return []; const m = new Map<string, number>(); build(bank, me, spec).forEach((q) => m.set(q.s || '-', (m.get(q.s || '-') || 0) + 1)); return [...m.entries()].sort((a, b) => b[1] - a[1]).slice(0, 5); }, [bank, me, spec]);
  if (err) return <div className="page"><div className="err" role="alert">{err}</div></div>;
  if (!bank || !me || !F) return <div className="page" style={{ maxWidth: 980 }}><div className="grid g4">{[0, 1, 2, 3].map((i) => <section className="panel" key={i}><div className="sk" style={{ width: '60%', marginBottom: 14 }} /><div className="sk" style={{ height: 40 }} /></section>)}</div></div>;
  const papers = [['Paper I', bank.subjects.filter((s) => s.paper === 'P1' || s.id.startsWith('P1'))], ['Paper II', bank.subjects.filter((s) => s.paper === 'P2' || s.id.startsWith('P2'))]] as const;
  const yrs = Array.from({ length: 27 }, (_, i) => 2000 + i);
  return (
    <div className="page setup">
      {resume && <section className="panel resume"><h2><span>Unfinished session</span></h2><p>{resume.title || 'Practice'}: {resume.a} of {resume.n} answered.</p><div className="acts"><Link className="btn solid" href="/practice/run"><Icon n="play" size={18} /><span>Resume</span></Link><button className="btn ghost" onClick={() => { localStorage.removeItem(SESS_KEY); setResume(null); }}><Icon n="x" size={18} /><span>Discard</span></button></div></section>}
      <section className="panel" style={{ ['--i' as any]: 0 }}>
        <h2><span>Start from a smart set</span><span>{me.a.size} attempted so far</span></h2>
        <div className="presets">{P.map((p, i) => (
          <button key={p.key} className="preset" disabled={!p.count} style={{ ['--i' as any]: i }} onClick={() => start(p.make().slice(0, p.key === 'mix' ? 20 : 30).map((q) => q.id), p.title)}>
            <b>{p.title}</b><span className="n">{p.count}</span><span className="label">{p.hint}</span>
          </button>))}</div>
      </section>
      <section className="panel" style={{ ['--i' as any]: 1, marginTop: 16 }}>
        <h2><span>Build your own</span><button className="linkbtn" onClick={() => { setSpec(EMPTY); localStorage.removeItem('turbo.spec'); }}>Reset filters</button></h2>
        <div className="frow">
          <div className="field"><span className="label">Years</span><div className="pair"><select className="sel" value={spec.y0} onChange={(e) => set({ y0: Math.min(+e.target.value, spec.y1) })} aria-label="From year">{yrs.map((y) => <option key={y}>{y}</option>)}</select><span>to</span><select className="sel" value={spec.y1} onChange={(e) => set({ y1: Math.max(+e.target.value, spec.y0) })} aria-label="To year">{yrs.map((y) => <option key={y}>{y}</option>)}</select></div></div>
          <label className="field"><span className="label">Paper</span><select className="sel" value={spec.paper} onChange={(e) => set({ paper: e.target.value as any })}><option value="">Both papers</option><option value="1">Paper I</option><option value="2">Paper II</option></select></label>
          <label className="field"><span className="label">Order</span><select className="sel" value={spec.order} onChange={(e) => set({ order: e.target.value as any })}>{ORDER.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        </div>
        <div className="field"><span className="label">My history</span><div className="chips" role="group" aria-label="History">{STATUS.map(([k, v]) => <button key={k} className="tgl" aria-pressed={spec.status === k} onClick={() => set({ status: k })}>{v}</button>)}</div></div>
        <div className="field"><span className="label">Kind of question</span><div className="chips" role="group" aria-label="Kind">
          {Object.entries(TYPE_NAMES).filter(([k]) => bank.list.some((q) => q.ty === k)).map(([k, v]) => <button key={k} className="tgl" aria-pressed={spec.types.includes(k)} onClick={() => toggle('types', k)}>{v}</button>)}
          <button className="tgl" aria-pressed={spec.hideUnclear} onClick={() => set({ hideUnclear: !spec.hideUnclear })}>Hide unclear text</button>
          <button className="tgl" aria-pressed={spec.keyed} onClick={() => set({ keyed: !spec.keyed })}>Only with answer key</button></div></div>
        <div className="field"><span className="label">Subjects and topics <span className="mute">(tap a subject to choose it, the arrow opens its topics)</span></span>
          {papers.map(([pn, subs]) => <div key={pn} className="paperblock"><div className="label ph">{pn}</div>
            {subs.map((s) => { const n = F.bySubject.get(s.id) || 0; const topics = bank.topicsOf.get(s.id) || []; const isOpen = open[s.id]; const sel = spec.subjects.includes(s.id);
              return (<div key={s.id} className={'subj' + (sel ? ' on' : '')}>
                <div className="subjrow"><button className="tgl wide" aria-pressed={sel} onClick={() => toggle('subjects', s.id)}><span>{s.name}</span><span className="n">{n}</span></button>
                  <button className="icon-btn" aria-label={`${isOpen ? 'Hide' : 'Show'} topics of ${s.name}`} aria-expanded={!!isOpen} onClick={() => setOpen({ ...open, [s.id]: !isOpen })}><Icon n="right" size={18} style={{ transform: isOpen ? 'rotate(90deg)' : 'none', transition: 'transform .2s' }} /></button></div>
                {isOpen && <div className="chips topics">{topics.map((t) => <button key={t.id} className="tgl sm" aria-pressed={spec.topics.includes(t.id)} onClick={() => toggle('topics', t.id)} disabled={!F.byTopic.get(t.id) && !spec.topics.includes(t.id)}>{t.name}<span className="n">{F.byTopic.get(t.id) || 0}</span></button>)}</div>}
              </div>); })}</div>)}
          {(F.bySubject.get('-') || 0) > 0 && <div className="paperblock"><div className="subj"><div className="subjrow"><button className="tgl wide" aria-pressed={spec.subjects.includes('-')} onClick={() => toggle('subjects', '-')}><span>Unclassified</span><span className="n">{F.bySubject.get('-')}</span></button></div></div></div>}
        </div>
      </section>
      <div className="stickybar" role="region" aria-label="Start">
        <div className="sbinfo"><b>{all.length}</b> match<span className="mute"> / session of <b>{taken}</b></span>
          <div className="compo">{compo.map(([k, n]) => <span key={k} className="chip">{k === '-' ? 'Unclassified' : subjectName(bank, k)} {n}</span>)}</div></div>
        <div className="sbact"><div className="seg" role="group" aria-label="Number of questions">{COUNTS.map((c) => <button key={c} aria-pressed={spec.count === c} onClick={() => set({ count: c })}>{c || 'All'}</button>)}</div>
          <button className="btn solid" disabled={!all.length} onClick={go}><Icon n="play" size={18} /><span>Start</span></button>
          <Link className="btn ghost" href="/mock"><Icon n="timer" size={18} /><span>Mock test</span></Link></div>
      </div>
    </div>
  );
}
export default function Practice() { return <Suspense fallback={<div className="page"><div className="panel"><div className="sk" style={{ height: 120 }} /></div></div>}><Page /></Suspense>; }
