'use client';
import { useEffect, useRef, useState } from 'react';
import Icon from '@/components/Icon';
import Rich from '@/components/Rich';
const VOICES = ['Kore', 'Puck', 'Charon', 'Fenrir', 'Aoede', 'Leda', 'Orus', 'Zephyr'];
export default function Listen() {
  const [text, setText] = useState(''); const [voice, setVoice] = useState('Kore'); const [busy, setBusy] = useState(false); const [err, setErr] = useState('');
  const [src, setSrc] = useState(''); const [mode, setMode] = useState<'explain' | 'read'>('explain'); const [len, setLen] = useState('standard'); const [stage, setStage] = useState(''); const [script, setScript] = useState(''); const [playing, setPlaying] = useState(false); const [pos, setPos] = useState(0); const [rate, setRate] = useState(1);
  const a = useRef<HTMLAudioElement>(null); const bars = useRef<HTMLDivElement>(null); const an = useRef<AnalyserNode | null>(null); const raf = useRef(0);
  useEffect(() => { setVoice(localStorage.getItem('voice') || 'Kore'); }, []);
  const make = async () => {
    setErr(''); setBusy(true); if (src) URL.revokeObjectURL(src); setSrc(''); setScript('');
    const post = async (url: string, body: unknown) => { const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }); if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || 'Request failed'); return r; };
    try {
      let spoken = text;
      if (mode === 'explain') { setStage('Writing the lesson'); spoken = (await (await post('/api/explain', { topic: text, length: len })).json()).script; setScript(spoken); }
      setStage('Recording the voice');
      setSrc(URL.createObjectURL(await (await post('/api/tts', { text: spoken, voice })).blob()));
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); setStage(''); }
  };
  const draw = () => {
    const el = bars.current; if (!el || !an.current) return; const d = new Uint8Array(an.current.frequencyBinCount); an.current.getByteFrequencyData(d);
    [...el.children].forEach((c, i) => ((c as HTMLElement).style.height = 4 + (d[i * 2] / 255) * 52 + 'px')); raf.current = requestAnimationFrame(draw);
  };
  const toggle = async () => {
    const el = a.current!; if (!an.current) { const ctx = new AudioContext(); const s = ctx.createMediaElementSource(el); an.current = ctx.createAnalyser(); an.current.fftSize = 128; s.connect(an.current); an.current.connect(ctx.destination); }
    if (el.paused) { await el.play(); } else el.pause();
  };
  useEffect(() => () => cancelAnimationFrame(raf.current), []);
  return (
    <div className="page" style={{ maxWidth: 760 }}>
      <section className="panel">
        <h2><span>Audio lesson</span><span>{text.length} / {mode === 'read' ? 3000 : 1500}</span></h2>
        <div className="tabs" role="tablist"><button type="button" role="tab" aria-selected={mode === 'explain'} onClick={() => setMode('explain')}>Explain a topic</button><button type="button" role="tab" aria-selected={mode === 'read'} onClick={() => setMode('read')}>Read my text aloud</button></div>
        <textarea className="ta" rows={7} maxLength={mode === 'read' ? 3000 : 1500} placeholder={mode === 'explain' ? 'A topic or a question, for example: gyroscopic couple in a ship turning' : 'Paste a note or an explanation to hear it read aloud.'} value={text} onChange={(e) => setText(e.target.value)} />
        <div style={{ display: 'flex', gap: 10, marginTop: 12, flexWrap: 'wrap' }}>
          {mode === 'explain' && <select className="sel" style={{ width: 150 }} value={len} onChange={(e) => setLen(e.target.value)} aria-label="Length"><option value="short">About 1 min</option><option value="standard">About 2 min</option><option value="deep">About 3 min</option></select>}
          <select className="sel" style={{ width: 150 }} value={voice} onChange={(e) => { setVoice(e.target.value); localStorage.setItem('voice', e.target.value); }} aria-label="Voice">{VOICES.map((v) => <option key={v}>{v}</option>)}</select>
          <button className="btn solid" onClick={make} disabled={busy || text.trim().length < 3}><Icon n="wave" size={18} /><span>{busy ? stage || 'Working' : mode === 'explain' ? 'Explain and speak' : 'Generate audio'}</span></button>
        </div>
        {busy && <div className="scale" style={{ marginTop: 14 }} aria-hidden><i style={{ ['--v' as any]: stage.startsWith('Writing') ? 40 : 80 }} /></div>}
        {err && <div className="err" role="alert">{err}</div>}
        {src && (<div style={{ marginTop: 22, borderTop: '1px solid var(--line)', paddingTop: 18 }}>
          <audio ref={a} src={src} onPlay={() => { setPlaying(true); draw(); }} onPause={() => { setPlaying(false); cancelAnimationFrame(raf.current); }} onEnded={() => setPlaying(false)} onTimeUpdate={(e) => setPos(e.currentTarget.currentTime / (e.currentTarget.duration || 1))} />
          <div className="wave" ref={bars} aria-hidden>{Array.from({ length: 48 }).map((_, i) => <i key={i} />)}</div>
          <div className="scale" style={{ marginTop: 14, cursor: 'pointer' }} onClick={(e) => { const r = e.currentTarget.getBoundingClientRect(); a.current!.currentTime = ((e.clientX - r.left) / r.width) * a.current!.duration; }}><i style={{ ['--v' as any]: pos * 100, animation: 'none', transform: 'none' }} /></div>
          <div style={{ display: 'flex', gap: 10, marginTop: 14, alignItems: 'center' }}>
            <button className="btn solid" onClick={toggle}><Icon n={playing ? 'pause' : 'play'} size={18} /><span>{playing ? 'Pause' : 'Play'}</span></button>
            {[0.8, 1, 1.25, 1.5].map((r) => <button key={r} className="btn ghost" style={{ padding: '0 12px' }} onClick={() => { setRate(r); a.current!.playbackRate = r; }} aria-pressed={rate === r}><span className="mono">{r}x</span></button>)}
          </div></div>)}
        {script && <details open style={{ marginTop: 20 }}><summary className="label" style={{ cursor: 'pointer' }}>Transcript</summary><div style={{ marginTop: 8, whiteSpace: 'pre-wrap', lineHeight: 1.7 }}>{script}</div></details>}
      </section>
    </div>
  );
}
