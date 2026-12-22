import Link from 'next/link';
import Icon from '@/components/Icon';
import ThemeToggle from '@/components/ThemeToggle';
export const metadata = { title: 'turboIES: ESE Mechanical previous-year questions, 2000 to 2026', description: 'Practise every UPSC Engineering Services objective question in Mechanical Engineering, shown exactly as printed. Track your accuracy and ask for step-by-step explanations.' };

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
        <span className="lp-brand"><Icon n="logo" size={28} /><b>turboIES</b></span>
        <nav aria-label="Account"><ThemeToggle /><Link href="/login" className="lp-link">Sign in</Link><Link href="/login?mode=up" className="btn solid lp-cta"><span>Create account</span></Link></nav>
      </header>

      <main>
        <section className="lp-hero">
          <div className="lp-copy">
            <p className="label lp-kicker">UPSC ESE &middot; Mechanical Engineering &middot; Objective papers</p>
            <h1>Every ESE mechanical paper since 2000, ready to practise.</h1>
            <p className="lp-lead">Work through past questions the way they were printed, find the topics that cost you marks, and get a clear explanation when something does not click.</p>
            <div className="lp-actions">
              <Link href="/login?mode=up" className="btn solid"><span>Start practising</span><Icon n="arrow" size={18} /></Link>
              <Link href="/login" className="btn"><span>I have an account</span></Link>
            </div>
            <p className="lp-note">Free for personal use. Targeting ESE 2028.</p>
          </div>
          <svg className="lp-art" viewBox="0 0 320 320" role="img" aria-label="Line drawing of a gear train with a shaft">
            <g fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round">
              <circle cx="120" cy="150" r="78" /><circle cx="120" cy="150" r="64" strokeDasharray="3 5" /><circle cx="120" cy="150" r="22" /><circle cx="120" cy="150" r="6" />
              <circle cx="250" cy="96" r="42" /><circle cx="250" cy="96" r="12" /><circle cx="236" cy="250" r="28" /><circle cx="236" cy="250" r="8" />
              <path d="M120 72V28M120 228v44M42 150H8M198 150h40" /><path d="M120 150L168 102M120 150L72 198M120 150L72 102M120 150L168 198" />
              <path d="M12 300h296M12 300v8M312 300v8M162 300v8" strokeWidth="1" />
            </g>
          </svg>
        </section>

        <section className="lp-facts" aria-label="Contents">
          {FACTS.map(([n, t]) => <div key={t}><span className="lp-num">{n}</span><span>{t}</span></div>)}
        </section>

        <section className="lp-rows">
          <h2 className="label">What you get</h2>
          {ROWS.map(([ic, h, p]) => (
            <article key={h} className="lp-row"><Icon n={ic} size={22} /><h3>{h}</h3><p>{p}</p></article>
          ))}
        </section>

        <section className="lp-honest">
          <h2 className="label">Where it stands</h2>
          <p>The questions were read from scanned papers, so a few have untidy text. That is why each one is shown as an image of the original page, and why every question has a report button for anything that looks wrong. Official answer keys are being added year by year. Until a key is loaded, a question is saved to your history but not marked right or wrong.</p>
        </section>

        <section className="lp-end">
          <h2>Start with one paper.</h2>
          <Link href="/login?mode=up" className="btn solid"><span>Create an account</span><Icon n="arrow" size={18} /></Link>
        </section>
      </main>

      <footer className="lp-foot"><span>turboIES</span><span className="label">Not affiliated with UPSC. Question papers belong to their publisher.</span></footer>
    </div>
  );
}
