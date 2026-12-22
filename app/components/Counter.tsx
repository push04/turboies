'use client';
import { useEffect, useRef, useState } from 'react';
export default function Counter({ to, decimals = 0 }: { to: number; decimals?: number }) {
  const [v, setV] = useState(0); const raf = useRef(0);
  useEffect(() => {
    const t0 = performance.now(); const dur = 900;
    const step = (t: number) => { const k = Math.min(1, (t - t0) / dur); setV(to * (1 - Math.pow(1 - k, 3))); if (k < 1) raf.current = requestAnimationFrame(step); };
    raf.current = requestAnimationFrame(step); return () => cancelAnimationFrame(raf.current);
  }, [to]);
  return <span className="num">{v.toFixed(decimals)}</span>;
}
