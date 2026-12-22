import type { Metadata, Viewport } from 'next';
import './globals.css';
export const metadata: Metadata = { title: 'turboIES', description: 'Focused practice for the ESE mechanical papers', manifest: '/manifest.webmanifest', icons: { icon: '/icon.svg' }, robots: { index: false, follow: false } };
export const viewport: Viewport = { themeColor: [{ media: '(prefers-color-scheme: light)', color: '#f3f3f3' }, { media: '(prefers-color-scheme: dark)', color: '#0b0b0b' }], viewportFit: 'cover' };
const boot = `try{var t=localStorage.getItem('theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');document.documentElement.dataset.theme=t}catch(e){document.documentElement.dataset.theme='light'}`;
export default function Root({ children }: { children: React.ReactNode }) {
  return (<html lang="en" data-theme="light" suppressHydrationWarning><head><script dangerouslySetInnerHTML={{ __html: boot }} /></head><body>{children}</body></html>);
}
