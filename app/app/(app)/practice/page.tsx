'use client';
import Link from 'next/link';
import { useCallback, useEffect, useRef, useState } from 'react';
import Icon from '@/components/Icon';
import { supabaseBrowser } from '@/lib/supabase/client';
type Q = { id: string; year: number; paper: number; number: number; stem: string; options: Record<string, string>; crop_path: string | null; answer: string | null; unclear: boolean };
const KINDS: [string, string][] = [['figure_mismatch', 'Figure does not match the question'], ['diagram_missing', 'Diagram or figure missing'], ['diagram_unclear', 'Diagram unclear'], ['crop_cut_off', 'Image cut off'], ['stem_wrong', 'Question text wrong'], ['option_wrong', 'Option text wrong'], ['options_missing', 'Options missing'], ['answer_wrong', 'Answer wrong'], ['duplicate', 'Duplicate question'], ['wrong_topic', 'Wrong topic'], ['other', 'Other']];
export default function Practice() {
  const sb = useRef(supabaseBrowser()).current;
  const [q, setQ] = useState<Q | null>(null); const [pick, setPick] = useState<string | null>(null); const [busy, setBusy] = useState(true);
  const [year, setYear] = useState(''); const [paper, setPaper] = useState(''); const [ms, setMs] = useState(0); const [imgOk, setImgOk] = useState(true);
  const [err, setErr] = useState(''); const [kind, setKind] = useState('figure_mismatch'); const [note, setNote] = useState(''); const [sent, setSent] = useState(false);
  const dlg = useRef<HTMLDialogElement>(null); const msRef = useRef(0); const done = useRef(false);
  const load = useCallback(async () => {
    setBusy(true); setErr(''); setPick(null); setImgOk(true); done.current = false; msRef.current = 0; setMs(0);
    let c = sb.from('questions').select('id', { count: 'exact', head: true }); if (year) c = c.eq('year', +year); if (paper) c = c.eq('paper', +paper);
    const { count } = await c; if (!count) { setQ(null); setBusy(false); return; }
    let r = sb.from('questions').select('id,year,paper,number,stem,options,crop_path,answer,unclear'); if (year) r = r.eq('year', +year); if (paper) r = r.eq('paper', +paper);
    const off = Math.floor(Math.random() * count); const { data, error } = await r.order('id').range(off, off); if (error) setErr(error.message);
    setQ((data?.[0] as Q) || null); setBusy(false);
  }, [sb, year, paper]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { // keyboard: A-D or 1-4 to answer, N or Enter for next, S to skip
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement; if (e.metaKey || e.ctrlKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test(t?.tagName)) return;
      const k = e.key.toUpperCase(); const idx = '1234'.indexOf(k); const L = idx >= 0 ? 'ABCD'[idx] : k;
      if ('ABCD'.includes(L) && L.length === 1 && !pick) { e.preventDefault(); choose(L); }
      else if (k === 'N' || k === 'S' || (k === 'ENTER' && pick)) { e.preventDefault(); load(); }
    };
    window.addEventListener('keydown', onKey); return () => window.removeEventListener('keydown', onKey);
  });
  useEffect(() => { // counts only while the window is in view and focused
    const id = setInterval(() => { if (!done.current && !document.hidden && document.hasFocus()) { msRef.current += 250; setMs(msRef.current); } }, 250); return () => clearInterval(id);
  }, []);
  const choose = async (o: string) => {
    if (!q || pick) return; setPick(o); done.current = true;
    const { error } = await sb.from('attempts').insert({ question_id: q.id, chosen: o, correct: q.answer ? q.answer === o : null, time_ms: msRef.current }); if (error) setErr(error.message);
  };
  const report = async () => {
    if (!q) return; const { error } = await sb.from('question_reports').insert({ question_id: q.id, kind, note: note.trim() || null });
    if (error) return setErr(error.message); setSent(true); setNote(''); setTimeout(() => { dlg.current?.close(); setSent(false); }, 900);
  };
  const letters = q ? (Object.keys(q.options || {}).length ? Object.keys(q.options).sort() : ['A', 'B', 'C', 'D']) : [];
  const showImg = !!q?.crop_path && imgOk;
  const t = `${String(Math.floor(ms / 60000)).padStart(2, '0')}:${String(Math.floor(ms / 1000) % 60).padStart(2, '0')}`;
  return (
    <div className="page" style={{ maxWidth: 880 }}>
      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 16, alignItems: 'center' }}>
        <select className="sel" style={{ width: 130 }} value={year} onChange={(e) => setYear(e.target.value)} aria-label="Year"><option value="">All years</option>{Array.from({ length: 27 }, (_, i) => 2026 - i).map((y) => <option key={y}>{y}</option>)}</select>
        <select className="sel" style={{ width: 130 }} value={paper} onChange={(e) => setPaper(e.target.value)} aria-label="Paper"><option value="">Both papers</option><option value="1">Paper I</option><option value="2">Paper II</option></select>
        <span style={{ flex: 1 }} /><span className="mono" style={{ fontSize: 22, letterSpacing: '.04em' }} aria-label="Time on question"><Icon n="clock" size={16} style={{ marginRight: 8, verticalAlign: -2 }} />{t}</span>
      </div>
      {err && <div className="err" role="alert">{err}</div>}
      {busy ? <div className="panel"><div className="sk" style={{ width: '40%', marginBottom: 18 }} /><div className="sk" style={{ height: 120 }} /></div>
        : !q ? <div className="empty">No questions match this filter.</div> : (
          <section className="panel" key={q.id}>
            <h2><span>ESE {q.year} / Paper {q.paper === 1 ? 'I' : 'II'} / Q{q.number}</span>{q.unclear && <span className="chip">text unclear</span>}</h2>
            {showImg ? <img key={q.id} className="qimg" src={`/api/img?p=${q.crop_path}`} alt={`Question ${q.number}: ${q.stem.slice(0, 120)}`} onError={() => setImgOk(false)} />
              : <div><div className="err" role="status">The page image for this question is not available. The text below is machine-read and formulas or options may be wrong. Use Report a problem so it can be fixed.</div><p style={{ fontSize: 17, lineHeight: 1.6 }}>{q.stem}</p>{Object.entries(q.options || {}).map(([k, v]) => <p key={k} style={{ margin: '6px 0', color: 'var(--soft)' }}><b>{k}.</b> {v}</p>)}</div>}
            <div style={{ marginTop: 18 }}>
              {letters.map((l, i) => (<button key={l} className={'opt' + (pick && q.answer ? (l === q.answer ? ' right' : pick === l ? ' wrong' : '') : '')} aria-pressed={pick === l} onClick={() => choose(l)} style={{ ['--i' as any]: i }}><b>{l}</b><span>{showImg ? '' : q.options?.[l] || ''}{showImg && <span className="label">Option {l}</span>}</span><kbd>{l}</kbd></button>))}
            </div>
            {pick && <div className="sub" style={{ display: 'flex', alignItems: 'center', gap: 8 }}><Icon n={q.answer ? (q.answer === pick ? 'check' : 'x') : 'alert'} size={18} />{q.answer ? (q.answer === pick ? 'Correct.' : `Not correct. Answer: ${q.answer}.`) : 'Saved. No answer key is loaded for this question yet.'}</div>}
            <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginTop: 22 }}>
              <button className="btn solid" onClick={load}><Icon n={pick ? 'arrow' : 'skip'} size={18} /><span>{pick ? 'Next' : 'Skip'}</span></button>
              <Link className="btn" href={`/ask?q=${q.id}`}><Icon n="ask" size={18} /><span>Ask AI</span></Link>
              <button className="btn ghost" onClick={() => dlg.current?.showModal()}><Icon n="flag" size={18} /><span>Report a problem</span></button>
            </div>
          </section>)}
      <dialog ref={dlg}>
        <div className="label" style={{ marginBottom: 6 }}>Report a problem{q ? ` / ${q.id.replace('ESE-', '')}` : ''}</div>
        <label className="field"><select className="sel" value={kind} onChange={(e) => setKind(e.target.value)}>{KINDS.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        <label className="field"><textarea className="ta" placeholder="What is wrong? (optional)" value={note} onChange={(e) => setNote(e.target.value)} maxLength={500} /></label>
        <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end' }}><button className="btn ghost" onClick={() => dlg.current?.close()}><span>Cancel</span></button><button className="btn solid" onClick={report}><Icon n={sent ? 'check' : 'flag'} size={18} /><span>{sent ? 'Saved' : 'Send report'}</span></button></div>
      </dialog>
    </div>
  );
}
