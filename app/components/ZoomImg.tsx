'use client';
import { useEffect, useRef, useState } from 'react';
import Icon from './Icon';
/** Question image with pinch zoom (two fingers), drag when zoomed, double tap or double click to toggle, Ctrl+wheel, and +/- buttons. */
export default function ZoomImg({ src, alt, onError, onZoom }: { src: string; alt: string; onError?: () => void; onZoom?: (z: number) => void }) {
  const box = useRef<HTMLDivElement>(null); const ptr = useRef(new Map<number, { x: number; y: number }>());
  const [t, setT] = useState({ s: 1, x: 0, y: 0 }); const last = useRef({ d: 0, s: 1, x: 0, y: 0, tap: 0 });
  const clamp = (s: number, x: number, y: number) => {
    const r = box.current?.getBoundingClientRect(); const w = r?.width || 0, h = r?.height || 0; const S = Math.min(4, Math.max(1, s));
    const mx = (w * (S - 1)) / 2, my = (h * (S - 1)) / 2; return { s: S, x: S === 1 ? 0 : Math.max(-mx, Math.min(mx, x)), y: S === 1 ? 0 : Math.max(-my, Math.min(my, y)) };
  };
  const set = (n: { s: number; x: number; y: number }) => { const c = clamp(n.s, n.x, n.y); setT(c); onZoom?.(c.s); };
  useEffect(() => { setT({ s: 1, x: 0, y: 0 }); onZoom?.(1); }, [src]); // eslint-disable-line react-hooks/exhaustive-deps
  const down = (e: React.PointerEvent) => {
    (e.target as Element).setPointerCapture?.(e.pointerId); ptr.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
    last.current = { ...last.current, d: dist(), s: t.s, x: t.x, y: t.y };
    if (ptr.current.size === 1) { const now = Date.now(); if (now - last.current.tap < 300) set(t.s > 1 ? { s: 1, x: 0, y: 0 } : { s: 2.2, x: 0, y: 0 }); last.current.tap = now; }
  };
  const dist = () => { const p = [...ptr.current.values()]; return p.length < 2 ? 0 : Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y); };
  const move = (e: React.PointerEvent) => {
    const p = ptr.current.get(e.pointerId); if (!p) return; const dx = e.clientX - p.x, dy = e.clientY - p.y; ptr.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (ptr.current.size >= 2 && last.current.d) set({ s: (last.current.s * dist()) / last.current.d, x: t.x, y: t.y });
    else if (t.s > 1) set({ s: t.s, x: t.x + dx, y: t.y + dy });
  };
  const up = (e: React.PointerEvent) => { ptr.current.delete(e.pointerId); last.current.d = dist(); };
  const wheel = (e: React.WheelEvent) => { if (!e.ctrlKey) return; e.preventDefault(); set({ s: t.s * (e.deltaY < 0 ? 1.12 : 0.89), x: t.x, y: t.y }); };
  return (
    <div className="zoom">
      <div ref={box} className="zoombox" style={{ touchAction: t.s > 1 ? 'none' : 'pan-y' }} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onWheel={wheel}>
        <img className="qimg zimg" src={src} alt={alt} draggable={false} onError={onError} style={{ transform: `translate(${t.x}px,${t.y}px) scale(${t.s})` }} />
      </div>
      <div className="zbtns" role="group" aria-label="Zoom">
        <button type="button" className="icon-btn" aria-label="Zoom out" onClick={() => set({ s: t.s - 0.6, x: t.x, y: t.y })}><Icon n="zoomout" size={18} /></button>
        <span className="mono">{Math.round(t.s * 100)}%</span>
        <button type="button" className="icon-btn" aria-label="Zoom in" onClick={() => set({ s: t.s + 0.6, x: t.x, y: t.y })}><Icon n="zoomin" size={18} /></button>
        {t.s > 1 && <button type="button" className="icon-btn" aria-label="Reset zoom" onClick={() => set({ s: 1, x: 0, y: 0 })}><Icon n="x" size={18} /></button>}
      </div>
    </div>
  );
}
