'use client';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import Icon from './Icon';
import ThemeToggle from './ThemeToggle';
import FocusGuard from './FocusGuard';
import { supabaseBrowser } from '@/lib/supabase/client';
import { applyPrefs } from '@/lib/prefs';
import SpotifyProvider from './SpotifyProvider';
import MiniPlayer from './MiniPlayer';
import { useEffect } from 'react';
const NAV = [['/', 'Dashboard', 'grid'], ['/practice', 'Practice', 'target'], ['/mock', 'Mock test', 'timer'], ['/weak', 'Weak topics', 'alert'], ['/search', 'Search', 'search'], ['/generate', 'Generate', 'ask'], ['/music', 'Music', 'music'], ['/ask', 'Ask', 'ask'], ['/listen', 'Listen', 'wave'], ['/settings', 'Settings', 'sliders']] as const;
export default function Shell({ children, email }: { children: React.ReactNode; email: string }) {
  const path = usePathname(); const router = useRouter();
  const title = NAV.find(([h]) => (h === '/' ? path === '/' : path.startsWith(h)))?.[1] || (path.startsWith('/review') ? 'Review' : '');
  useEffect(() => { applyPrefs(); }, []);
  const out = async () => { await supabaseBrowser().auth.signOut(); router.replace('/login'); router.refresh(); };
  return (
    <FocusGuard>
      <SpotifyProvider>
      <div className="shell">
        <nav className="rail" aria-label="Main">
          <div className="brand"><Icon n="logo" size={30} /></div>
          {NAV.map(([h, label, ic]) => (<Link key={h} href={h} className="nav" aria-current={(h === '/' ? path === '/' : path.startsWith(h)) ? 'page' : undefined} aria-label={label}><Icon n={ic} /><span className="tip">{label}</span></Link>))}
          <div className="grow" />
        </nav>
        <div className="main">
          <header className="bar">
            <div className="t"><span className="label">turboIES</span><h1>{title}</h1></div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
              <span className="label email" style={{ maxWidth: 180, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{email}</span>
              <ThemeToggle />
              <button className="icon-btn" onClick={out} aria-label="Sign out" title="Sign out"><Icon n="out" /></button>
            </div>
          </header>
          {children}
        </div>
      </div>
      <MiniPlayer />
      </SpotifyProvider>
    </FocusGuard>
  );
}
