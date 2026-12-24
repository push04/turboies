'use client';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useMemo, useRef, useState } from 'react';
import Icon from '@/components/Icon';
import { supabaseBrowser } from '@/lib/supabase/client';
import { Bank, Me, QI, MARKS, loadBank, loadMe, newSess, saveSess, readSess, SESS_KEY, topicWeakness, subjectName } from '@/lib/bank';
type Kind = 'paper' | 'mix' | 'weak';
const shuffle = <T,>(a: T[]) => { const r = [...a]; for (let i = r.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [r[i], r[j]] = [r[j], r[i]]; } return r; };
export default function Mock() {
  const router = useRouter(); const sb = useRef(supabaseBrowser()).current;
  const [bank, setBank] = useState<Bank | null>(null); const [me, setMe] = useState<Me | null>(null); const [err, setErr] = useState(''); const [lim, setLim] = useState('');
  const [kind, setKind] = useState<Kind>('paper'); const [year, setYear] = useState(2024); const [paper, setPaper] = useState('2'); const [n, setN] = useState(60); const [mins, setMins] = useState(48); const [unseen, setUnseen] = useState(true); const [minsEdited, setEdited] = useState(false);
  const [running, setRunning] = useState<string | null>(null);
  useEffect(() => { Promise.all([loadBank(sb), loadMe(sb)]).then(([b, m]) => { setBank(b); setMe(m); }).catch((e) => setErr(e.message)); const r = readSess(); if (r?.mode === 'mock') setRunning(r.title); }, [sb]);
  const paperQs = useMemo(() => (bank ? bank.list.filter((q) => q.y === year && q.p === +paper).sort((a, b) => a.n - b.n) : []), [bank, year, paper]);
  const count = kind === 'paper' ? paperQs.length : n;
  useEffect(() => { if (!minsEdited) setMins(Math.max(5, Math.round(count * 0.8))); }, [count, minsEdited]);
  const years = useMemo(() => (bank ? [...new Set(bank.list.map((q) => q.y))].sort((a, b) => b - a) : []), [bank]);
  const make = (): QI[] => {
    if (!bank || !me) return [];
    if (kind === 'paper') return paperQs;
    const pool = bank.list.filter((q) => (!paper || q.p === +paper) && q.img && (!unseen || !me.a.has(q.id)));
    const take = (arr: QI[], k: number) => shuffle(arr).slice(0, k);
    if (kind === 'mix') { // proportional to how many questions each subject has had in past papers
      const by = new Map<string, QI[]>(); pool.forEach((q) => by.set(q.s || '-', [...(by.get(q.s || '-') || []), q]));
      const tot = pool.length || 1; let out: QI[] = []; by.forEach((arr) => { out = out.concat(take(arr, Math.round((n * arr.length) / tot))); });
      if (out.length < n) { const have = new Set(out.map((q) => q.id)); out = out.concat(take(pool.filter((q) => !have.has(q.id)), n - out.length)); }
      return shuffle(out).slice(0, n);
    }
    const wk = topicWeakness(bank, me); // weak-spot: draw with probability proportional to how weak the topic is for you
    const w = pool.map((q) => ({ q, k: Math.pow(Math.random(), 1 / Math.max(0.05, (wk.get(q.t)?.weak ?? 0.5) + 0.1)) }));
    return w.sort((a, b) => b.k - a.k).slice(0, n).map((x) => x.q);
  };
  const start = async () => { const qs = make(); if (!qs.length) return; setLim(''); const { data: gate } = await sb.rpc('can_start_mock'); if (gate && gate.ok === false) { setLim(`Free includes 3 mock tests a week and you have taken ${gate.used}. Plus is unlimited.`); return; } const title = kind === 'paper' ? `ESE ${year} Paper ${paper === '1' ? 'I' : 'II'}` : kind === 'mix' ? `Syllabus mix of ${qs.length}` : `Weak-spot mock of ${qs.length}`; saveSess(newSess('mock', title, qs.map((q) => q.id), mins)); router.push('/practice/run'); };
  if (err) return <div className="page"><div className="err" role="alert">{err}</div></div>;
  if (!bank || !me) return <div className="page" style={{ maxWidth: 760 }}><div className="panel"><div className="sk" style={{ width: '40%', marginBottom: 18 }} /><div className="sk" style={{ height: 160 }} /></div></div>;
  const keyed = kind === 'paper' ? paperQs.filter((q) => q.key).length : null;
  return (
    <div className="page" style={{ maxWidth: 820 }}>
      {running && <section className="panel resume"><h2><span>Test in progress</span></h2><p>{running}</p><div className="acts"><Link className="btn solid" href="/practice/run"><Icon n="play" size={18} /><span>Resume</span></Link><button className="btn ghost" onClick={() => { localStorage.removeItem(SESS_KEY); setRunning(null); }}><Icon n="x" size={18} /><span>Discard</span></button></div></section>}
      <section className="panel" style={{ ['--i' as any]: 0 }}>
        <h2><span>Mock test</span><span>{MARKS.right} marks each, minus 1/3 for a wrong answer</span></h2>
        <div className="seg big" role="group" aria-label="Kind of test">{([['paper', 'A past paper'], ['mix', 'Syllabus mix'], ['weak', 'Weak-spot mock']] as [Kind, string][]).map(([k, v]) => <button key={k} aria-pressed={kind === k} onClick={() => setKind(k)}>{v}</button>)}</div>
        <p className="sub" style={{ margin: '12px 0 18px' }}>{kind === 'paper' ? 'Every question of one real paper, in its own order.' : kind === 'mix' ? 'Questions drawn from each subject in proportion to how often it has appeared in past papers.' : 'Drawn mostly from the topics where your accuracy is lowest.'}</p>
        <div className="frow">
          {kind === 'paper' && <label className="field"><span className="label">Year</span><select className="sel" value={year} onChange={(e) => setYear(+e.target.value)}>{years.map((y) => <option key={y}>{y}</option>)}</select></label>}
          <label className="field"><span className="label">Paper</span><select className="sel" value={paper} onChange={(e) => setPaper(e.target.value)}>{kind !== 'paper' && <option value="">Both</option>}<option value="1">Paper I</option><option value="2">Paper II</option></select></label>
          {kind !== 'paper' && <div className="field"><span className="label">Questions</span><div className="seg" role="group" aria-label="Number of questions">{[30, 60, 100, 150].map((c) => <button key={c} aria-pressed={n === c} onClick={() => setN(c)}>{c}</button>)}</div></div>}
          <label className="field"><span className="label">Minutes</span><input className="in" type="number" min={5} max={240} value={mins} onChange={(e) => { setEdited(true); setMins(Math.max(5, Math.min(240, +e.target.value || 5))); }} /></label>
        </div>
        {kind !== 'paper' && <label className="check"><input type="checkbox" checked={unseen} onChange={(e) => setUnseen(e.target.checked)} /><span>Prefer questions I have not attempted</span></label>}
        <div className="sub" style={{ margin: '14px 0' }}>{count} questions, {mins} minutes, out of {count * MARKS.right} marks.{keyed !== null && keyed < count ? ` Answer key loaded for ${keyed} of ${count}; the rest will be saved but not scored.` : ''}</div>
        {lim && <div className="err" role="alert" style={{ marginBottom: 10 }}>{lim} <Link href="/pricing" style={{ textDecoration: 'underline' }}>See Plus</Link></div>}
        <div className="acts"><button className="btn solid" disabled={!count} onClick={start}><Icon n="timer" size={18} /><span>Start test</span></button><Link className="btn ghost" href="/practice"><Icon n="target" size={18} /><span>Practice instead</span></Link></div>
        <p className="label fine" style={{ marginTop: 16 }}>The timer runs on the clock, so leaving the page does not pause it. Your answers are saved when you submit, or automatically when time runs out.</p>
      </section>
    </div>
  );
}
