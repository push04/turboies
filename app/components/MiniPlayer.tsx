'use client';
import Link from 'next/link';
import { useCallback, useEffect, useRef, useState } from 'react';
import Icon from './Icon';
import { useSpotify } from './SpotifyProvider';
const fmt = (ms: number) => { const s = Math.floor(ms / 1000); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };
const KEY = 'turbo.mp';
type Pos = { x: number; y: number } | null;
/** Persistent mini player. Drag it anywhere (mouse, finger, or arrow keys on the grip), collapse it to a small pill, double-click the grip to reset. */
export default function MiniPlayer() {
  const sp = useSpotify(); const [open, setOpen] = useState(false); const [pos, setPos] = useState<Pos>(null); const [min, setMin] = useState(false); const [drag, setDrag] = useState(false);
  const box = useRef<HTMLDivElement>(null); const off = useRef({ x: 0, y: 0 });
  useEffect(() => { try { const s = JSON.parse(localStorage.getItem(KEY) || '{}'); if (s.pos) setPos(s.pos); if (s.min) setMin(true); } catch {} }, []);
  const save = (p: Pos, m: boolean) => { try { localStorage.setItem(KEY, JSON.stringify({ pos: p, min: m })); } catch {} };
  const clamp = useCallback((x: number, y: number) => { const r = box.current?.getBoundingClientRect(); const w = r?.width || 340, h = r?.height || 90; return { x: Math.max(4, Math.min(window.innerWidth - w - 4, x)), y: Math.max(4, Math.min(window.innerHeight - h - 4, y)) }; }, []);
  useEffect(() => { const f = () => setPos((p) => (p ? clamp(p.x, p.y) : p)); window.addEventListener('resize', f); return () => window.removeEventListener('resize', f); }, [clamp]);
  const down = (e: React.PointerEvent) => {
    if ((e.target as HTMLElement).closest('button,a,input,label')) return; const r = box.current!.getBoundingClientRect();
    off.current = { x: e.clientX - r.left, y: e.clientY - r.top }; (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId); setDrag(true); e.preventDefault();
  };
  const move = (e: React.PointerEvent) => { if (!drag) return; setPos(clamp(e.clientX - off.current.x, e.clientY - off.current.y)); };
  const up = (e: React.PointerEvent) => { if (!drag) return; setDrag(false); (e.currentTarget as HTMLElement).releasePointerCapture?.(e.pointerId); save(pos, min); };
  const key = (e: React.KeyboardEvent) => {
    const d = e.shiftKey ? 40 : 12; const m: Record<string, [number, number]> = { ArrowLeft: [-d, 0], ArrowRight: [d, 0], ArrowUp: [0, -d], ArrowDown: [0, d] }; if (!m[e.key]) return; e.preventDefault();
    const r = box.current!.getBoundingClientRect(); const n = clamp((pos?.x ?? r.left) + m[e.key][0], (pos?.y ?? r.top) + m[e.key][1]); setPos(n); save(n, min);
  };
  const reset = () => { setPos(null); save(null, min); };
  if (!sp.connected || !sp.track) return null; const t = sp.track;
  const style: React.CSSProperties = pos ? { left: pos.x, top: pos.y, right: 'auto', bottom: 'auto', ...(min ? {} : {}) } : {};
  return (
    <div ref={box} className={'mp' + (open ? ' open' : '') + (min ? ' min' : '') + (drag ? ' dragging' : '')} style={style} role="region" aria-label="Music player" onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}>
      <div className="mp-grip" role="button" tabIndex={0} aria-label="Move the player. Drag it, or use the arrow keys. Double-click to put it back." title="Drag to move. Double-click to reset." onKeyDown={key} onDoubleClick={reset}><i /><i /><i /></div>
      <div className="mp-row">
        {t.art && <img className="mp-art" src={t.art} alt="" width={40} height={40} draggable={false} />}
        {!min && <div className="mp-meta"><a href={t.url} target="_blank" rel="noreferrer" className="mp-title" title="Open in Spotify">{t.name}</a><span className="mp-artist">{t.artists}</span></div>}
        <div className="mp-ctl">
          {!min && <button className="icon-btn" aria-label="Previous track" onClick={sp.prev}><Icon n="skip" size={16} style={{ transform: 'scaleX(-1)' }} /></button>}
          <button className="icon-btn solid" aria-label={sp.paused ? 'Play' : 'Pause'} onClick={sp.toggle}><Icon n={sp.paused ? 'play' : 'pause'} size={18} /></button>
          {!min && <button className="icon-btn" aria-label="Next track" onClick={sp.next}><Icon n="skip" size={16} /></button>}
          {!min && <button className="icon-btn mp-more" aria-label={open ? 'Hide controls' : 'More controls'} aria-expanded={open} onClick={() => setOpen(!open)}><Icon n="sliders" size={16} /></button>}
          <button className="icon-btn" aria-label={min ? 'Expand the player' : 'Collapse the player'} aria-expanded={!min} onClick={() => { setMin(!min); save(pos, !min); }}><Icon n={min ? 'expand' : 'x'} size={16} /></button>
        </div>
      </div>
      {!min && <div className="mp-bar"><span className="mono">{fmt(sp.pos)}</span><input type="range" min={0} max={t.duration} value={sp.pos} aria-label="Seek" onChange={(e) => sp.seek(+e.target.value)} style={{ ['--p' as any]: `${(100 * sp.pos) / Math.max(1, t.duration)}%` }} /><span className="mono">{fmt(t.duration)}</span></div>}
      {!min && open && <div className="mp-extra"><label className="mp-vol"><span className="label">Volume</span><input type="range" min={0} max={1} step={0.02} value={sp.volume} aria-label="Volume" onChange={(e) => sp.setVolume(+e.target.value)} style={{ ['--p' as any]: `${sp.volume * 100}%` }} /></label><Link className="linkbtn" href="/music">Open the music page</Link><a className="linkbtn" href={t.url} target="_blank" rel="noreferrer">Open in Spotify</a>{pos && <button className="linkbtn" onClick={reset}>Reset position</button>}</div>}
    </div>
  );
}
