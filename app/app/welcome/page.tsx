import Link from 'next/link';
import Icon from '@/components/Icon';
import ThemeToggle from '@/components/ThemeToggle';
import Mechanism from '@/components/Mechanism';
const YEARS = Array.from({ length: 27 }, (_, i) => 2000 + i);
export const metadata = { title: 'Crankwise: ESE Mechanical previous-year questions, 2000 to 2026', description: 'Practise every UPSC Engineering Services objective question in Mechanical Engineering, shown exactly as printed. Track your accuracy and ask for step-by-step explanations.' };

const FACTS: [string, string][] = [['27', 'years of papers, 2000 to 2026'], ['44', 'question papers'], ['5,300+', 'questions, each shown as printed'], ['4', 'options, A to D']];
const ROWS: [string, string, string][] = [
  ['target', 'Practise as printed', 'Every question appears as the cropped page image, with its figure and formulas intact. Filter by year and paper, answer with the keyboard, and move on.'],
  ['grid', 'See where you lose marks', 'Attempts, accuracy, daily streak and time spent are kept for you. A calendar shows the weeks you worked.'],
  ['ask', 'Ask when you are stuck', 'Type, speak, or photograph your own working. The tutor checks it line by line and writes formulas properly.'],
  ['wave', 'Listen instead of reading', 'Pick a topic and get a short spoken lesson with the formulas said in words. Useful on a commute.'],
  ['expand', 'A full-screen study mode', 'Fullscreen only, and it pauses the timer if you leave. Turn on Do Not Disturb on your device for silence.'],
];

export default function Welcome() {
  return (
    <div className="lp">
      <header className="lp-bar">
        <span className="lp-brand"><Icon n="logo" size={28} /><b>Crankwise</b></span>
        <nav aria-label="Account"><ThemeToggle /><Link href="/login" className="lp-link">Sign in</Link><Link href="/invite" className="btn solid lp-cta"><span>Join with college email</span></Link></nav>
      </header>

      <main>
        <section className="lp-hero">
          <div className="lp-copy">
            <h1>Every ESE mechanical paper since 2000, ready to practise.</h1>
            <p className="lp-lead">Work through past questions the way they were printed, find the topics that cost you marks, and get a clear explanation when something does not click.</p>
            <div className="lp-actions">
              <Link href="/invite" className="btn solid"><span>Start practising</span><Icon n="arrow" size={18} /></Link>
              <Link href="/login" className="btn"><span>I have an account</span></Link>
            </div>
            <p className="lp-note">Free for personal use. Targeting ESE 2028.</p>
          </div>
          <Mechanism />
        </section>

        <div className="lp-ticker" aria-hidden="true"><div>{[0, 1].map((k) => <ul key={k}>{YEARS.map((y) => <li key={y}>{y}</li>)}</ul>)}</div></div>

        <section className="lp-facts reveal" aria-label="Contents">
          {FACTS.map(([n, t]) => <div key={t}><span className="lp-num">{n}</span><span>{t}</span></div>)}
        </section>

        <section className="lp-rows reveal">
          <h2 className="label">What you get</h2>
          {ROWS.map(([ic, h, p]) => (
            <article key={h} className="lp-row"><Icon n={ic} size={22} /><h3>{h}</h3><p>{p}</p></article>
          ))}
        </section>

        <section className="lp-honest reveal">
          <h2 className="label">Where it stands</h2>
          <p>The questions were read from scanned papers, so a few have untidy text. That is why each one is shown as an image of the original page, and why every question has a report button for anything that looks wrong. Official answer keys are being added year by year. Until a key is loaded, a question is saved to your history but not marked right or wrong.</p>
        </section>

        <section className="lp-end reveal">
          <h2>Start with one paper.</h2>
          <Link href="/invite" className="btn solid"><span>Join with your GSV email</span><Icon n="arrow" size={18} /></Link>
        </section>
      </main>

      <footer className="lp-foot"><span>Crankwise · <Link href="/privacy">Privacy</Link> · <Link href="/terms">Terms</Link> · <Link href="/pricing">Pricing</Link> · <Link href="/refunds">Refunds</Link> · <Link href="/contact">Contact</Link></span><span className="label">Not affiliated with UPSC. Question papers belong to their publisher.</span></footer>
    </div>
  );
}
