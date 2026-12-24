'use client';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import Icon from './Icon';
import ZoomImg from './ZoomImg';
import ReportDialog from './ReportDialog';
import { supabaseBrowser } from '@/lib/supabase/client';
import { Bank, Sess, Ans, loadBank, readSess, saveSess, SESS_KEY, srsUpdate, score, topicName, subjectName, TYPE_NAMES } from '@/lib/bank';
type Q = { id: string; year: number; paper: number; number: number; stem: string; options: Record<string, string>; crop_path: string | null; answer: string | null; unclear: boolean };
const blank = (): Ans => ({ pick: null, ms: 0, ch: 0, flag: false, seen: false });
const fmt = (ms: number) => { const s = Math.max(0, Math.floor(ms / 1000)); return `${String(Math.floor(s / 3600) ? Math.floor(s / 3600) + ':' : '')}${String(Math.floor((s % 3600) / 60)).padStart(Math.floor(s / 3600) ? 2 : 2, '0')}:${String(s % 60).padStart(2, '0')}`; };

export default function Runner() {
  const router = useRouter(); const sb = useRef(supabaseBrowser()).current;
  const [S, setS] = useState<Sess | null>(null); const [Qs, setQs] = useState<Record<string, Q>>({}); const [bank, setBank] = useState<Bank | null>(null);
  const [bm, setBm] = useState<Set<string>>(new Set()); const [err, setErr] = useState(''); const [imgOk, setImgOk] = useState<Record<string, boolean>>({});
  const [pal, setPal] = useState(false); const [rep, setRep] = useState(false); const [confirm, setConfirm] = useState(false); const [now, setNow] = useState(Date.now()); const [zoom, setZoom] = useState(1); const [busy, setBusy] = useState(false);
  const ref = useRef<Sess | null>(null); const fin = useRef(false); const touch = useRef<{ x: number; y: number } | null>(null);

  // load the stored session, the question rows and bookmarks
  useEffect(() => {
    const s = readSess(); if (!s || !s.ids.length) { router.replace('/practice'); return; } ref.current = s; setS(s);
    (async () => {
      try {
        const b = await loadBank(sb); setBank(b); const rows: Q[] = [];
        for (let i = 0; i < s.ids.length; i += 120) { const { data, error } = await sb.from('questions').select('id,year,paper,number,stem,options,crop_path,answer,unclear').in('id', s.ids.slice(i, i + 120)); if (error) throw new Error(error.message); rows.push(...(data as Q[])); }
        setQs(Object.fromEntries(rows.map((r) => [r.id, r])));
        const { data: bms } = await sb.from('bookmarks').select('question_id').in('question_id', s.ids.slice(0, 400)); setBm(new Set((bms || []).map((x: any) => x.question_id)));
      } catch (e: any) { setErr(e.message || 'Could not load the questions.'); }
    })();
  }, [router, sb]);

  const upd = useCallback((fn: (s: Sess) => Sess) => { const n = fn(ref.current!); ref.current = n; setS(n); saveSess(n); }, []);
  const qid = S?.ids[S.idx]; const q = qid ? Qs[qid] : undefined; const a = (qid && S?.ans[qid]) || blank(); const mock = S?.mode === 'mock';

  // mark the question visited; clock for time on question (only while the window is visible and focused) and the mock countdown
  useEffect(() => { if (!S || !qid || S.ans[qid]?.seen) return; upd((s) => ({ ...s, ans: { ...s.ans, [qid]: { ...(s.ans[qid] || blank()), seen: true } } })); }, [S?.idx, qid]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    let flush = 0;
    const id = setInterval(() => {
      const s = ref.current; if (!s || fin.current) return; setNow(Date.now());
      const id2 = s.ids[s.idx]; const cur = s.ans[id2] || blank(); const locked = !mock && cur.pick;
      if (!document.hidden && document.hasFocus() && !locked) { s.ans[id2] = { ...cur, ms: cur.ms + 250 }; if (++flush % 8 === 0) saveSess(s); }
      if (s.endsAt && Date.now() >= s.endsAt) finish(true);
    }, 250); return () => clearInterval(id);
  }, [mock]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { // warm the next two images
    if (!S) return; [1, 2].forEach((d) => { const n = Qs[S.ids[S.idx + d]]; if (n?.crop_path) { const im = new Image(); im.src = `/api/img?p=${n.crop_path}`; } });
  }, [S?.idx, Qs]); // eslint-disable-line react-hooks/exhaustive-deps

  const go = (d: number) => upd((s) => ({ ...s, idx: Math.max(0, Math.min(s.ids.length - 1, s.idx + d)) }));
  const jump = (i: number) => { upd((s) => ({ ...s, idx: i })); setPal(false); };
  const letters = q ? (Object.keys(q.options || {}).length ? Object.keys(q.options).sort() : ['A', 'B', 'C', 'D']) : [];
  const revealed = !mock && !!a.pick;
  const choose = async (l: string) => {
    if (!S || !q || !qid) return; if (!mock && a.pick) return;
    const changed = mock && a.pick && a.pick !== l ? 1 : 0; const next = mock && a.pick === l ? null : l;
    upd((s) => ({ ...s, ans: { ...s.ans, [qid]: { ...(s.ans[qid] || blank()), pick: next, ch: (s.ans[qid]?.ch || 0) + changed, seen: true } } }));
    if (!mock && next) {
      const correct = q.answer ? q.answer === next : null; const ms = ref.current!.ans[qid].ms;
      const { error } = await sb.from('attempts').insert({ question_id: qid, chosen: next, correct, time_ms: ms, mode: 'practice', session_id: S.id });
      if (error) setErr(error.message.replace(/^FREE_LIMIT:\s*/, '')); else if (correct !== null) srsUpdate(sb, qid, correct);
    }
  };
  const flag = () => qid && upd((s) => ({ ...s, ans: { ...s.ans, [qid]: { ...(s.ans[qid] || blank()), flag: !s.ans[qid]?.flag } } }));
  const star = async () => {
    if (!qid) return; const on = bm.has(qid); const n = new Set(bm); on ? n.delete(qid) : n.add(qid); setBm(n);
    const { error } = on ? await sb.from('bookmarks').delete().eq('question_id', qid) : await sb.from('bookmarks').insert({ question_id: qid, flag: 'star' }); if (error) { setErr(error.message); setBm(bm); }
  };
  const finish = useCallback(async (auto = false) => {
    const s = ref.current; if (!s || fin.current) return; fin.current = true; setBusy(true); setConfirm(false);
    const rows = s.ids.map((id) => { const x = s.ans[id] || blank(); const qq = Qs[id]; const correct = x.pick && qq?.answer ? qq.answer === x.pick : null; return { id, chosen: x.pick, correct, ms: x.ms, ch: x.ch, flag: x.flag }; });
    try {
      if (s.mode === 'mock') { // mock answers are saved only now, so nothing counts until you submit
        const at = rows.filter((r) => r.chosen).map((r) => ({ question_id: r.id, chosen: r.chosen, correct: r.correct, time_ms: r.ms, mode: 'mock', session_id: s.id, changes: r.ch, flagged: r.flag }));
        for (let i = 0; i < at.length; i += 100) { const { error } = await sb.from('attempts').insert(at.slice(i, i + 100)); if (error) throw new Error(error.message); }
        rows.filter((r) => r.chosen && r.correct !== null).forEach((r) => srsUpdate(sb, r.id, !!r.correct));
      }
      const sc = score(rows.map((r) => ({ correct: r.correct, chosen: r.chosen })));
      const { error } = await sb.from('sessions').insert({ id: s.id, mode: s.mode, title: s.title, config: { minutes: s.minutes, auto }, started_at: new Date(s.startedAt).toISOString(), ended_at: new Date().toISOString(), summary: { items: rows.map((r) => [r.id, r.chosen, r.correct, r.ms, r.ch, r.flag ? 1 : 0]), score: sc, auto } });
      if (error) throw new Error(error.message);
      localStorage.removeItem(SESS_KEY); router.replace(`/review/${s.id}`);
    } catch (e: any) { fin.current = false; setBusy(false); setErr(e.message || 'Could not save the session.'); }
  }, [Qs, router, sb]);

  useEffect(() => { // keyboard: A-D or 1-4 answer, arrows or N/P move, F flag, B bookmark, Enter next
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement; if (e.metaKey || e.ctrlKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test(t?.tagName) || (t as any)?.closest?.('dialog')) return;
      const k = e.key.toUpperCase(); const idx = '1234'.indexOf(k); const L = idx >= 0 ? 'ABCD'[idx] : k;
      if (L.length === 1 && 'ABCD'.includes(L) && k !== 'B') { e.preventDefault(); choose(L); }
      else if (k === 'ARROWRIGHT' || k === 'N' || (k === 'ENTER' && (revealed || mock))) { e.preventDefault(); go(1); }
      else if (k === 'ARROWLEFT' || k === 'P') { e.preventDefault(); go(-1); }
      else if (k === 'F' && mock) { e.preventDefault(); flag(); } else if (k === 'B') { e.preventDefault(); star(); }
    };
    window.addEventListener('keydown', onKey); return () => window.removeEventListener('keydown', onKey);
  });

  const stats = useMemo(() => { if (!S) return { answered: 0, flagged: 0, seen: 0 }; let answered = 0, flagged = 0, seen = 0; S.ids.forEach((id) => { const x = S.ans[id]; if (x?.pick) answered++; if (x?.flag) flagged++; if (x?.seen) seen++; }); return { answered, flagged, seen }; }, [S, now]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!S) return <div className="page"><div className="panel"><div className="sk" style={{ width: '40%', marginBottom: 18 }} /><div className="sk" style={{ height: 160 }} /></div></div>;
  const left = S.endsAt ? S.endsAt - now : null; const ms = a.ms; const showImg = !!q?.crop_path && imgOk[qid!] !== false;
  const cls = (i: number) => { const x = S.ans[S.ids[i]]; return (i === S.idx ? ' cur' : '') + (x?.pick ? ' ans' : x?.seen ? ' vis' : '') + (x?.flag ? ' flg' : ''); };
  const topic = q && bank ? bank.byId.get(q.id) : null;

  return (
    <div className="page run">
      <div className="runtop">
        <div className="runinfo"><span className="chip">{mock ? 'Mock test' : 'Practice'}</span><span className="mono q">Q {S.idx + 1} / {S.ids.length}</span><span className="label hide-s">{stats.answered} answered{mock && stats.flagged ? `, ${stats.flagged} flagged` : ''}</span></div>
        <div className="runact">
          <span className={'mono timer' + (left !== null && left < 300000 ? ' low' : '')} aria-live="off" aria-label={left !== null ? 'Time left' : 'Time on question'}><Icon n={left !== null ? 'timer' : 'clock'} size={16} />{left !== null ? fmt(left) : fmt(ms)}</span>
          <button className="icon-btn palbtn" aria-label="Question palette" aria-expanded={pal} onClick={() => setPal(!pal)}><Icon n="palette" /></button>
          <button className="btn solid" onClick={() => (mock ? setConfirm(true) : finish())} disabled={busy}><Icon n="check" size={18} /><span>{mock ? 'Submit' : 'Finish'}</span></button>
        </div>
      </div>
      <div className="prog" role="progressbar" aria-valuemin={0} aria-valuemax={S.ids.length} aria-valuenow={stats.answered}><i style={{ width: `${(100 * stats.answered) / S.ids.length}%` }} /></div>
      {err && <div className="err" role="alert">{err} {/Plus/.test(err) && <a href="/pricing" style={{ textDecoration: 'underline' }}>See Plus</a>}</div>}
      <div className="runbody">
        {!q ? <section className="panel"><div className="sk" style={{ width: '40%', marginBottom: 18 }} /><div className="sk" style={{ height: 160 }} /></section> : (
          <section className="panel qcard" key={q.id}
            onTouchStart={(e) => { touch.current = { x: e.touches[0].clientX, y: e.touches[0].clientY }; }}
            onTouchEnd={(e) => { const t0 = touch.current; touch.current = null; if (!t0 || zoom > 1) return; const dx = e.changedTouches[0].clientX - t0.x, dy = e.changedTouches[0].clientY - t0.y; if (Math.abs(dx) > 70 && Math.abs(dy) < 50) go(dx < 0 ? 1 : -1); }}>
            <h2><span>ESE {q.year} / Paper {q.paper === 1 ? 'I' : 'II'} / Q{q.number}</span><span className="chips">{topic?.t && bank && <span className="chip">{topicName(bank, topic.t)}</span>}{topic?.ty && TYPE_NAMES[topic.ty] && <span className="chip">{TYPE_NAMES[topic.ty]}</span>}{q.unclear && <span className="chip">text unclear</span>}</span></h2>
            {showImg ? <ZoomImg src={`/api/img?p=${q.crop_path}`} alt={`Question ${q.number}: ${q.stem.slice(0, 120)}`} onError={() => setImgOk((m) => ({ ...m, [q.id]: false }))} onZoom={setZoom} />
              : <div><div className="err" role="status">The page image for this question is not available. The text below is machine-read and formulas or options may be wrong. Use Report a problem so it can be fixed.</div><p style={{ fontSize: 17, lineHeight: 1.6 }}>{q.stem}</p>{Object.entries(q.options || {}).map(([k, v]) => <p key={k} style={{ margin: '6px 0', color: 'var(--soft)' }}><b>{k}.</b> {v}</p>)}</div>}
            <div style={{ marginTop: 18 }}>
              {letters.map((l, i) => (<button key={l} className={'opt' + (revealed && q.answer ? (l === q.answer ? ' right' : a.pick === l ? ' wrong' : '') : '')} aria-pressed={a.pick === l} onClick={() => choose(l)} style={{ ['--i' as any]: i }}><b>{l}</b><span>{showImg ? '' : q.options?.[l] || ''}{showImg && <span className="label">Option {l}</span>}</span><kbd>{l}</kbd></button>))}
            </div>
            {revealed && <div className={'sub verdict ' + (q.answer ? (q.answer === a.pick ? 'ok' : 'bad') : '')} style={{ display: 'flex', alignItems: 'center', gap: 8 }}><Icon n={q.answer ? (q.answer === a.pick ? 'check' : 'x') : 'alert'} size={18} />{q.answer ? (q.answer === a.pick ? 'Correct.' : `Not correct. Answer: ${q.answer}.`) : 'Saved. No answer key is loaded for this question yet.'}</div>}
            <div className="acts">
              <button className="btn" onClick={() => go(-1)} disabled={S.idx === 0}><Icon n="left" size={18} /><span>Previous</span></button>
              <button className="btn solid" onClick={() => go(1)} disabled={S.idx === S.ids.length - 1}><Icon n={revealed || mock ? 'arrow' : 'skip'} size={18} /><span>{revealed || (mock && a.pick) ? 'Next' : mock ? 'Skip' : 'Skip'}</span></button>
              {mock && a.pick && <button className="btn ghost" onClick={() => choose(a.pick!)}><Icon n="x" size={18} /><span>Clear</span></button>}
              {mock && <button className={'btn ghost' + (a.flag ? ' on' : '')} aria-pressed={a.flag} onClick={flag}><Icon n="flag" size={18} /><span>{a.flag ? 'Flagged' : 'Flag'}</span></button>}
              <button className={'btn ghost' + (bm.has(q.id) ? ' on' : '')} aria-pressed={bm.has(q.id)} onClick={star}><Icon n="bookmark" size={18} /><span>{bm.has(q.id) ? 'Saved' : 'Save'}</span></button>
              {!mock && <Link className="btn ghost" href={`/ask?q=${q.id}`}><Icon n="ask" size={18} /><span>Ask AI</span></Link>}
              <button className="btn ghost" onClick={() => setRep(true)}><Icon n="flag" size={18} /><span>Report</span></button>
            </div>
            <p className="label fine">Swipe left or right to move. Keys: A to D answer, arrows move{mock ? ', F flag' : ''}, B save.</p>
          </section>)}
        {pal && <div className="palshade" onClick={() => setPal(false)} aria-hidden="true" />}
        <aside className={'pal panel' + (pal ? ' open' : '')} aria-label="Question palette">
          <h2><span>Palette</span><button className="icon-btn palclose" aria-label="Close palette" onClick={() => setPal(false)}><Icon n="x" size={18} /></button></h2>
          <div className="palgrid">{S.ids.map((id, i) => <button key={id} className={'pb' + cls(i)} onClick={() => jump(i)} aria-label={`Question ${i + 1}${S.ans[id]?.pick ? ', answered' : ''}${S.ans[id]?.flag ? ', flagged' : ''}`} aria-current={i === S.idx}>{i + 1}</button>)}</div>
          <div className="legend"><span><i className="pb ans" />Answered</span><span><i className="pb vis" />Seen</span><span><i className="pb" />Not seen</span>{mock && <span><i className="pb flg" />Flagged</span>}</div>
        </aside>
      </div>
      <ReportDialog qid={qid || null} open={rep} onClose={() => setRep(false)} />
      {confirm && <dialog open className="confirm" role="alertdialog" aria-label="Submit the test">
        <div className="label" style={{ marginBottom: 8 }}>Submit the test?</div>
        <p style={{ marginBottom: 14 }}>{stats.answered} of {S.ids.length} answered{S.ids.length - stats.answered > 0 ? `, ${S.ids.length - stats.answered} left blank` : ''}{stats.flagged ? `, ${stats.flagged} flagged` : ''}.{left !== null && left > 0 ? ` ${fmt(left)} still left.` : ''}</p>
        <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end' }}><button className="btn ghost" onClick={() => setConfirm(false)}><span>Keep working</span></button><button className="btn solid" onClick={() => finish()}><span>Submit</span></button></div>
      </dialog>}
    </div>
  );
}
