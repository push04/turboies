'use client';
import { useEffect, useRef, useState } from 'react';
import { THOUGHTS } from '../lib/thoughts';

const EVERY = 7000;
export default function Thoughts() {
  const [i, setI] = useState(0); const [hold, setHold] = useState(false); const [dir, setDir] = useState(1); const [tick, setTick] = useState(0);
  const sx = useRef<number | null>(null);
  useEffect(() => { // start somewhere different each day, so it does not always open on the same line
    const d = Math.floor(Date.now() / 86400000); setI(d % THOUGHTS.length);
  }, []);
  useEffect(() => {
    if (hold) return; const t = setTimeout(() => { setDir(1); setI((x) => (x + 1) % THOUGHTS.length); setTick((n) => n + 1); }, EVERY);
    return () => clearTimeout(t);
  }, [i, hold]);
  const go = (d: number) => { setDir(d); setI((x) => (x + d + THOUGHTS.length) % THOUGHTS.length); setTick((n) => n + 1); };
  return (
    <div className="thoughts" role="region" aria-roledescription="carousel" aria-label="Thought of the day"
      onPointerEnter={() => setHold(true)} onPointerLeave={() => setHold(false)}
      onTouchStart={(e) => { sx.current = e.touches[0].clientX; setHold(true); }}
      onTouchEnd={(e) => { const s = sx.current; sx.current = null; setHold(false); if (s !== null) { const dx = e.changedTouches[0].clientX - s; if (Math.abs(dx) > 40) go(dx < 0 ? 1 : -1); } }}>
      <div className="th-head"><span className="label">Thought of the day</span><span className="mono th-n">{String(i + 1).padStart(3, '0')} / {THOUGHTS.length}</span></div>
      <div className="th-stage" aria-live="polite">
        <p key={i} className={dir > 0 ? 'th-line fwd' : 'th-line back'}>{THOUGHTS[i]}</p>
      </div>
      <div className="th-foot">
        <div className="th-bar" aria-hidden="true"><i key={`${i}-${tick}-${hold}`} className={hold ? 'held' : ''} style={{ animationDuration: `${EVERY}ms` }} /></div>
        <button type="button" className="th-btn" onClick={() => go(-1)} aria-label="Previous thought"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.6"><path d="M15 5l-7 7 7 7" /></svg></button>
        <button type="button" className="th-btn" onClick={() => go(1)} aria-label="Next thought"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.6"><path d="M9 5l7 7-7 7" /></svg></button>
      </div>
    </div>
  );
}
