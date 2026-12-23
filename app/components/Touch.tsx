'use client';
import { useEffect } from 'react';

/* Touch and pointer feedback: tap ripple, panel spotlight, haptic tick, scroll reveal. Greys only; off with reduced motion. */
const TAP = '.btn,.opt,.seg button,.chip.btn,button.row,.tile,.pick,.ripple';
export default function Touch() {
  useEffect(() => {
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const down = (e: PointerEvent) => {
      const el = (e.target as HTMLElement | null)?.closest?.(TAP) as HTMLElement | null;
      if (!el || (el as HTMLButtonElement).disabled) return;
      if ('vibrate' in navigator && e.pointerType === 'touch') try { navigator.vibrate(6); } catch {}
      if (calm) return;
      const r = el.getBoundingClientRect(); const d = Math.max(r.width, r.height) * 2.2;
      const s = document.createElement('span'); s.className = 'rip';
      s.style.cssText = `width:${d}px;height:${d}px;left:${e.clientX - r.left - d / 2}px;top:${e.clientY - r.top - d / 2}px`;
      if (getComputedStyle(el).position === 'static') el.style.position = 'relative';
      el.classList.add('has-rip'); el.appendChild(s); setTimeout(() => s.remove(), 650);
    };
    let raf = 0;
    const move = (e: PointerEvent) => {
      if (e.pointerType !== 'mouse' || calm) return; cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        const p = (e.target as HTMLElement | null)?.closest?.('.panel,.opt,.lp-card') as HTMLElement | null; if (!p) return;
        const r = p.getBoundingClientRect(); p.style.setProperty('--mx', `${e.clientX - r.left}px`); p.style.setProperty('--my', `${e.clientY - r.top}px`);
      });
    };
    const io = calm ? null : new IntersectionObserver((es) => es.forEach((x) => { if (x.isIntersecting) { x.target.classList.add('seen-in'); io!.unobserve(x.target); } }), { threshold: 0.08 });
    const scan = () => io && document.querySelectorAll('.reveal:not(.seen-in),.qrow:not(.seen-in),.lp-sec:not(.seen-in)').forEach((n) => io.observe(n));
    scan(); const mo = new MutationObserver(scan); mo.observe(document.body, { childList: true, subtree: true });
    document.addEventListener('pointerdown', down, { passive: true }); document.addEventListener('pointermove', move, { passive: true });
    return () => { document.removeEventListener('pointerdown', down); document.removeEventListener('pointermove', move); mo.disconnect(); io?.disconnect(); cancelAnimationFrame(raf); };
  }, []);
  return null;
}
