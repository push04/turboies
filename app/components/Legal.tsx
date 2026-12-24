import Link from 'next/link';
import Icon from './Icon';
import ThemeToggle from './ThemeToggle';

export const UPDATED = '24 December 2026';
const email = process.env.NEXT_PUBLIC_CONTACT_EMAIL; const operator = process.env.NEXT_PUBLIC_OPERATOR_NAME;
/** Who to write to. Set NEXT_PUBLIC_CONTACT_EMAIL and NEXT_PUBLIC_OPERATOR_NAME in the host to show them here. */
export function Contact() {
  return (
    <p>
      {operator ? <>Crankwise is run by {operator}. </> : null}
      {email ? <>Write to <a href={`mailto:${email}`}>{email}</a>, or </> : <>Write to us </>}
      through the <Link href="/feedback">Feedback page</Link> after you sign in. We read every message and reply within 7 days to anything about your data, and finish a request to see, correct or delete it within 30 days.
    </p>
  );
}
export default function Legal({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="lp">
      <header className="lp-bar">
        <Link href="/" className="lp-brand"><Icon n="logo" size={28} /><b>Crankwise</b></Link>
        <nav aria-label="Account"><ThemeToggle /><Link href="/login" className="lp-link">Sign in</Link></nav>
      </header>
      <main>
        <article className="legal">
          <p className="label">Last updated {UPDATED}</p>
          <h1>{title}</h1>
          {children}
        </article>
      </main>
      <footer className="lp-foot"><span><Link href="/privacy">Privacy</Link> · <Link href="/terms">Terms</Link> · <Link href="/refunds">Refunds</Link> · <Link href="/pricing">Pricing</Link> · <Link href="/contact">Contact</Link></span><span className="label">Not affiliated with UPSC, GATE or any exam body.</span></footer>
    </div>
  );
}
