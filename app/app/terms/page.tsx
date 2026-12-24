import Legal, { Contact } from '@/components/Legal';
export const metadata = { title: 'Terms of use | Crankwise', description: 'The rules for using Crankwise, what it is and is not, and where the question papers come from.' };
export default function Terms() {
  return (
    <Legal title="Terms of use">
      <p>By creating an account or using Crankwise you agree to these terms. If you do not agree, please do not use the site.</p>

      <h2>What Crankwise is</h2>
      <p>Crankwise is a study tool. It lets you practise previous-year objective questions for mechanical engineering exams, take timed mocks and see your progress. It is not run by, endorsed by or connected with the Union Public Service Commission, the GATE organising institutes or any other exam body. Their names are used only to say which papers a question came from.</p>

      <h2>Who can use it</h2>
      <p>You must be 18 or over. Access may be limited to invited students of a particular college, and we can open or close sign-ups at any time. You are responsible for your account and for keeping your password safe. Give us accurate information and do not share your account with others.</p>

      <h2>The question papers</h2>
      <p>The papers and the questions in them belong to the bodies that set them. They are shown here as images of the original so that students can practise from them. Answer keys come from the published keys where one exists. For some older papers we show an answer only where it could be checked, and a few may still be wrong.</p>
      <p>You may use the questions for your own study. You may not copy them in bulk, resell them, publish them elsewhere or use them to build a competing service. If you are a rights holder and want something taken down, contact us and we will look at it promptly.</p>

      <h2>AI features</h2>
      <p>Explanations, spoken lessons, answers from the tutor and generated questions are written by an AI model. They can be wrong, including in arithmetic and in the final answer. Check anything important against a textbook or your teacher. Generated questions are marked as AI written and are not real exam questions.</p>

      <h2>No promise of results</h2>
      <p>Crankwise helps you practise. We do not promise that you will pass or score any particular rank, that the site will always be available, or that it is free of errors. The service is provided as it is. We may change it, add or remove features, or stop it, with or without notice.</p>

      <h2>What you must not do</h2>
      <ul>
        <li>Break the law or use the site to harm anyone.</li>
        <li>Try to get into accounts, the database or admin pages that are not yours, or probe the site for weaknesses.</li>
        <li>Use scripts or bots to download questions or to flood the AI features.</li>
        <li>Upload or write anything unlawful, abusive, or that you do not have the right to share.</li>
        <li>Pass off AI output as the work of someone else in an exam or assessment where that is not allowed.</li>
      </ul>
      <p>If you break these terms, we may limit or end your access and delete your account.</p>

      <h2>Free and Plus</h2>
      <p>Crankwise has a Free plan with daily limits and a paid plan called Plus. The limits and prices are on the <a href="/pricing">Pricing page</a>. We may change them, and a change to a price does not affect a period you have already paid for. Plus renews each month or year until you cancel. You can cancel at any time, and the <a href="/refunds">refund and cancellation policy</a> says when we give money back. Payments are handled by Razorpay.</p>

      <h2>Your feedback</h2>
      <p>When you send feedback or report a question, you allow us to use it to improve the site, without paying you. We will not publish your name or email with it.</p>

      <h2>Liability</h2>
      <p>To the extent the law allows, we are not responsible for loss that comes from using the site, such as a missed exam result, lost study time or lost progress. Nothing in these terms limits any right you have by law that cannot be limited, or any liability that the law does not allow us to exclude.</p>

      <h2>Your data</h2>
      <p>How we handle your personal data is set out in the <a href="/privacy">privacy policy</a>.</p>

      <h2>Changes and law</h2>
      <p>We may update these terms. If a change matters, we will say so on the site before it applies, and using the site afterwards means you accept it. These terms are governed by the laws of India, and the courts of India with proper jurisdiction will hear any dispute.</p>

      <h2>Contact</h2>
      <Contact />
    </Legal>
  );
}
