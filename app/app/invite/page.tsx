import Link from 'next/link';
import Icon from '@/components/Icon';
import ThemeToggle from '@/components/ThemeToggle';
import Mechanism from '@/components/Mechanism';
export const metadata = { title: 'You are invited: practise Mechanical previous-year papers', description: 'Every ESE Mechanical objective paper from 2000, with answers, mock tests, weak-topic tracking and an AI tutor. Free for college students.' };

const FEATURES: [string, string, string][] = [
  ['target', 'Practise exactly as printed', 'Every question is the cropped page image, so figures and formulas are intact. Filter by year, paper, subject, topic and question type, and answer with the keyboard.'],
  ['timer', 'Mock tests with real marking', 'Timed papers with the ESE scheme: two marks right, one third negative. Flag questions, skip and come back, then see a full review with time per question.'],
  ['alert', 'Weak topics, automatically', 'Every wrong answer is filed under its topic and chapter. Open Weak topics to see what to fix and retry only the questions you missed.'],
  ['grid', 'Your own progress', 'Accuracy by subject, time per question, daily streak and a 26 week calendar. Smart sets pick due reviews, weak topics and new questions for you.'],
  ['search', 'Search and find similar', 'Search by words, a formula term, or a paper such as 2019 q15. Open similar questions to see the same idea asked in other years.'],
  ['ask', 'Ask the AI tutor', 'Type, speak or photograph your working. It explains step by step and checks your steps line by line.'],
  ['play', 'Generate practice questions', 'Choose a topic and the AI writes new questions from real past-paper ones, with answers and short explanations. Clearly labelled as AI written.'],
  ['wave', 'Listen instead of reading', 'Short spoken lessons on a topic, with formulas said in words. Useful on a commute.'],
  ['music', 'Study music', 'A built-in Spotify player you can drag, collapse and keep going while you work.'],
  ['expand', 'Focus mode', 'Full screen study with a paused timer if you leave. Light and dark themes, made for phones and laptops.'],
  ['flag', 'Report and feedback', 'Every question has a report button. A feedback page goes straight to the person who built this.'],
];
const STEPS = ['Open the sign-in page and choose Continue with Google.', 'Pick your college account, the one ending in @gsv.ac.in.', 'Start with Practice, or take a short Mock test to see where you stand.'];

export default function Invite() {
  return (
    <div className="lp">
      <header className="lp-bar">
        <span className="lp-brand"><Icon n="logo" size={28} /><b>Crankwise</b></span>
        <nav aria-label="Account"><ThemeToggle /><Link href="/login" className="btn solid lp-cta"><span>Sign in with Google</span></Link></nav>
      </header>
      <main>
        <section className="lp-hero">
          <div className="lp-copy">
            <p className="label">An invitation for GSV mechanical students</p>
            <h1>Practise every Mechanical paper, with your answers kept.</h1>
            <p className="lp-lead">The Engineering Services objective papers from 2000 onward, with answer keys, timed mocks, weak-topic tracking and a tutor for when something does not click. More exams are being added, starting with GATE.</p>
            <div className="lp-actions"><Link href="/login" className="btn solid"><span>Join with your GSV email</span><Icon n="arrow" size={18} /></Link></div>
            <p className="lp-note">Invite only for GSV students. Use your @gsv.ac.in Google account.</p>
          </div>
          <Mechanism />
        </section>
        <section className="lp-rows reveal"><h2 className="label">Everything inside</h2>
          {FEATURES.map(([ic, h, p]) => <article key={h} className="lp-row"><Icon n={ic} size={22} /><h3>{h}</h3><p>{p}</p></article>)}
        </section>
        <section className="lp-honest reveal"><h2 className="label">How to join</h2>
          <ol className="inv-steps">{STEPS.map((s, i) => <li key={i}><span className="mono">{String(i + 1).padStart(2, '0')}</span><span>{s}</span></li>)}</ol>
        </section>
        <section className="lp-honest reveal"><h2 className="label">Where it stands</h2>
          <p>This is early. Questions were read from scanned papers, so a few may look untidy; that is why each is shown as an image of the original, with a report button. Questions appear in practice once their official answer is loaded, and more are added every week. If something is wrong or missing, tell us from the Feedback page.</p>
        </section>
        <section className="lp-end reveal"><h2>Try one paper this week.</h2><Link href="/login" className="btn solid"><span>Sign in with Google</span><Icon n="arrow" size={18} /></Link></section>
      </main>
      <footer className="lp-foot"><span>Crankwise · <Link href="/privacy">Privacy</Link> · <Link href="/terms">Terms</Link> · <Link href="/pricing">Pricing</Link> · <Link href="/refunds">Refunds</Link> · <Link href="/contact">Contact</Link></span><span className="label">Not affiliated with UPSC, GATE or any exam body.</span></footer>
    </div>
  );
}
