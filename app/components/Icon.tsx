import type { SVGProps } from 'react';
/** Custom 24px line icons, drawn for this app: square caps and mitred joins, no fills. */
const P: Record<string, string> = {
  logo: 'M12 9.2a2.8 2.8 0 1 0 0 5.6 2.8 2.8 0 0 0 0-5.6zM12 9.2C12 5.5 13.6 3.6 17 3M14.8 12c3.7 0 5.6 1.6 6.2 5M12 14.8c0 3.7-1.600 5.600-5 6.200M9.200 12c-3.700 0-5.600-1.600-6.200-5',
  grid: 'M4 4h7v7H4zM13 4h7v4h-7zM13 10h7v10h-7zM4 13h7v7H4z',
  target: 'M12 3.500a8.500 8.500 0 1 0 0 17 8.500 8.500 0 0 0 0-17zM12 8.500a3.500 3.500 0 1 0 0 7 3.500 3.500 0 0 0 0-7zM12 1.500v3M12 19.500v3M1.500 12h3M19.500 12h3',
  ask: 'M4 5h16v11H11l-4 4v-4H4zM8 9.500h8M8 12.500h5',
  wave: 'M4 10v4M8 6v12M12 3v18M16 7v10M20 10v4',
  sliders: 'M4 7h9M17 7h3M4 17h3M11 17h9M13 5v4M7 15v4',
  sun: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v3M12 19v3M2 12h3M19 12h3M4.900 4.900l2.100 2.100M17 17l2.100 2.100M4.900 19.100L7 17M17 7l2.100-2.100',
  moon: 'M20 14.500A8 8 0 0 1 9.500 4a8 8 0 1 0 10.500 10.500z',
  lock: 'M6 11h12v9H6zM9 11V8a3 3 0 0 1 6 0v3M12 14.500v2',
  play: 'M8 5l11 7-11 7z',
  pause: 'M8 5v14M16 5v14',
  check: 'M5 12.500l4.500 4.500L19 7',
  x: 'M6 6l12 12M18 6L6 18',
  flag: 'M6 21V4M6 5h11l-2 4 2 4H6',
  mic: 'M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM6 11a6 6 0 0 0 12 0M12 17v4',
  expand: 'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5',
  out: 'M10 4H5v16h5M14 8l4 4-4 4M18 12H9',
  clock: 'M12 3.500a8.500 8.500 0 1 0 0 17 8.500 8.500 0 0 0 0-17zM12 7.500V12l3 2',
  arrow: 'M5 12h14M13 6l6 6-6 6',
  send: 'M4 12L20 4l-6 16-3-7z',
  image: 'M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4',
  user: 'M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM4 21a8 8 0 0 1 16 0',
  skip: 'M5 5l8 7-8 7zM16 5v14',
  eye: 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9.500a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5z',
  eyeoff: 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9.500a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5zM4 4l16 16',
  google: 'M18.100 5.900A8 8 0 1 0 20 12H12.500M12.500 12H20',
  alert: 'M12 3l10 18H2zM12 10v5M12 17.500v.5',
  music: 'M9 18V6l10-2v12M9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0zM19 16a3 3 0 1 1-6 0 3 3 0 0 1 6 0z',
  search: 'M10.500 4a6.500 6.500 0 1 0 0 13 6.500 6.500 0 0 0 0-13zM15.500 15.500L20 20',
  timer: 'M12 6a7.500 7.500 0 1 0 0 15 7.500 7.500 0 0 0 0-15zM12 10v4l2.500 1.500M9.500 2.500h5M12 2.500V6',
  bookmark: 'M6.500 3.500h11v17L12 16.500l-5.500 4z',
  zoomin: 'M10.500 4a6.500 6.500 0 1 0 0 13 6.500 6.500 0 0 0 0-13zM15.500 15.500L20 20M8 10.500h5M10.500 8v5',
  zoomout: 'M10.500 4a6.500 6.500 0 1 0 0 13 6.500 6.500 0 0 0 0-13zM15.500 15.500L20 20M8 10.500h5',
  left: 'M15 5l-7 7 7 7',
  right: 'M9 5l7 7-7 7',
  palette: 'M4 4h4v4H4zM10 4h4v4h-4zM16 4h4v4h-4zM4 10h4v4H4zM10 10h4v4h-4zM16 10h4v4h-4zM4 16h4v4H4zM10 16h4v4h-4z',
  link: 'M10 14a4 4 0 0 0 5.500 0l3-3a4 4 0 0 0-5.600-5.600L11.500 6.900M14 10a4 4 0 0 0-5.500 0l-3 3a4 4 0 0 0 5.600 5.600l1.400-1.400',
  retry: 'M4 12a8 8 0 1 0 2.500-5.800M4 4v4.500h4.500',
  text: 'M4 19l5-14 5 14M6 14h6M17 9v10M14.500 11h5',
};
export default function Icon({ n, size = 20, ...rest }: { n: keyof typeof P | string; size?: number } & SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="square" strokeLinejoin="miter" aria-hidden="true" {...rest}>
      <path d={P[n] || ''} />
    </svg>
  );
}
