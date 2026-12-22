'use client';
import Icon from './Icon';
export default function ThemeToggle() {
  const flip = (e: React.MouseEvent) => {
    const el = document.documentElement; const next = el.dataset.theme === 'dark' ? 'light' : 'dark';
    el.style.setProperty('--tx', e.clientX + 'px'); el.style.setProperty('--ty', e.clientY + 'px');
    const apply = () => { el.dataset.theme = next; try { localStorage.setItem('theme', next); } catch {} };
    const d: any = document; d.startViewTransition ? d.startViewTransition(apply) : apply();
  };
  return (<button className="icon-btn" onClick={flip} aria-label="Switch theme" title="Switch theme"><span className="i-moon"><Icon n="moon" /></span><span className="i-sun"><Icon n="sun" /></span></button>);
}
