import type { Metadata, Viewport } from 'next';
import { Barlow, Barlow_Condensed } from 'next/font/google';
import './globals.css';
import Touch from '../components/Touch';
const body = Barlow({ subsets: ['latin'], weight: ['400','500','600'], variable: '--f-body', display: 'swap' });
const cond = Barlow_Condensed({ subsets: ['latin'], weight: ['300','400','500','600'], variable: '--f-cond', display: 'swap' });
export const metadata: Metadata = { title: 'Crankwise', description: 'Practice tool for mechanical engineering exams', manifest: '/manifest.webmanifest', icons: { icon: [{ url: '/icon.svg', type: 'image/svg+xml' }, { url: '/icon-192.png', sizes: '192x192', type: 'image/png' }], apple: '/icon-180.png' }, robots: { index: false, follow: false } };
export const viewport: Viewport = { themeColor: [{ media: '(prefers-color-scheme: light)', color: '#f3f3f3' }, { media: '(prefers-color-scheme: dark)', color: '#0b0b0b' }], viewportFit: 'cover' };
const boot = `try{var t=localStorage.getItem('theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');document.documentElement.dataset.theme=t}catch(e){document.documentElement.dataset.theme='light'}`;
export default function Root({ children }: { children: React.ReactNode }) {
  return (<html lang="en" data-theme="light" className={`${body.variable} ${cond.variable}`} suppressHydrationWarning><head><script dangerouslySetInnerHTML={{ __html: boot }} /></head><body><Touch />{children}</body></html>);
}
