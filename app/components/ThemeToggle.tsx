'use client';
import Icon from './Icon';
export default function ThemeToggle() {
  const flip = (e: React.MouseEvent<HTMLButtonElement>) => {
    const el = document.documentElement; const next = el.dataset.theme === 'dark' ? 'light' : 'dark';
    // reveal grows from the centre of the button (also right for keyboard activation), far enough to cover the farthest corner
    const b = e.currentTarget.getBoundingClientRect(); const x = b.left + b.width / 2, y = b.top + b.height / 2;
    const r = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
    el.style.setProperty('--tx', x + 'px'); el.style.setProperty('--ty', y + 'px'); el.style.setProperty('--tr', r + 'px');
    const apply = () => {
      el.dataset.theme = next; try { localStorage.setItem('theme', next); } catch {}
      document.querySelector('meta[name="theme-color"]:not([media])')?.setAttribute('content', next === 'dark' ? '#0b0b0b' : '#f3f3f3');
    };
    const d: any = document;
    if (!d.startViewTransition || matchMedia('(prefers-reduced-motion: reduce)').matches) return apply();
    el.classList.add('theming');                       // no colour transitions while the snapshots are taken
    const t = d.startViewTransition(apply);
    t.finished.finally(() => el.classList.remove('theming'));
  };
  return (<button className="icon-btn theme-btn" onClick={flip} aria-label="Switch theme" title="Switch theme"><span className="i-moon"><Icon n="moon" /></span><span className="i-sun"><Icon n="sun" /></span></button>);
}
