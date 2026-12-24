import Legal, { Contact } from '@/components/Legal';
export const metadata = { title: 'Privacy policy | Crankwise', description: 'What Crankwise collects, why, who handles it, and how to ask us to delete it.' };
export default function Privacy() {
  return (
    <Legal title="Privacy policy">
      <p>Crankwise is a practice site for mechanical engineering exam papers. This page says what we keep about you, why, and what you can ask us to do. It follows the Digital Personal Data Protection Act, 2023 and the Information Technology Act, 2000 with the rules made under it.</p>

      <h2>What we collect</h2>
      <ul>
        <li><b>Your account.</b> The email address and name on the account you sign in with. With Google sign-in, Google gives us your email, your name and a profile picture link. We never see your Google password. If you use a username and password, we keep the username and a scrambled form of the password, never the password itself.</li>
        <li><b>Your practice.</b> The questions you answer, what you chose, whether it was right, how long you took, what you saved or flagged, your review schedule, and the mock tests you take.</li>
        <li><b>Your settings.</b> Theme, text size and similar choices. Some are stored in your browser only.</li>
        <li><b>Your plan and payments.</b> Whether you have Free or Plus, when it ends, and the id of your subscription. When you pay, Razorpay collects your card, UPI or bank details directly. We never see or store them, and we only receive the payment status and subscription details.</li>
        <li><b>What you send us.</b> Feedback messages and reports on questions, with your email and the page you were on.</li>
        <li><b>What you give the AI tools.</b> If you use Ask, Listen or Generate, the text you type, a photo you attach, or a voice recording you make is sent to produce the reply. We do not keep recordings or photos after the reply is made. Replies are not stored for later.</li>
        <li><b>Technical records.</b> Our hosting provider keeps ordinary server logs, such as IP address, browser type and the time of a request, for security and to keep the service running.</li>
      </ul>
      <p>We do not ask for your phone number, address, bank details or any government ID. Please do not type them into the AI tools or the feedback box.</p>

      <h2>Why we use it</h2>
      <ul>
        <li>To let you sign in and keep your progress.</li>
        <li>To show your accuracy, weak topics and the questions due for review.</li>
        <li>To answer your AI requests and your feedback.</li>
        <li>To take payment, switch Plus on or off, and keep records of payments as the law requires.</li>
        <li>To protect the service from misuse and to fix faults.</li>
        <li>To count, without naming anyone, how the site is used so we know what to improve.</li>
      </ul>
      <p>We rely on your consent, which you give when you sign in and use the features. You can withdraw it at any time by asking us to delete your account.</p>

      <h2>What we do not do</h2>
      <p>We do not sell your data. We do not show advertisements. We do not share your answers or progress with anyone outside the people running the site, except as described below or where the law requires it.</p>

      <h2>Who handles it for us</h2>
      <p>We use these services to run the site. Each receives only what it needs.</p>
      <ul>
        <li><b>Supabase</b> stores accounts, progress, feedback and question images, and handles sign-in.</li>
        <li><b>Vercel</b> hosts the website.</li>
        <li><b>Google</b> provides Google sign-in and, through its Gemini service, the AI replies and speech. Text, photos and voice you give the AI tools are sent to it for that purpose.</li>
        <li><b>Razorpay</b> takes payments for Plus and manages the recurring charge.</li>
        <li><b>Spotify</b> is involved only if you choose to connect it in the music player. The connection token stays in your browser.</li>
      </ul>
      <p>Some of these services process data on servers outside India. They have their own privacy terms, which apply to what they do with your data.</p>

      <h2>Cookies and browser storage</h2>
      <p>We use only what the site needs to work: a sign-in cookie, and browser storage for your settings, your current practice set and the music player. We do not use advertising or tracking cookies. If you block them, you will not be able to stay signed in.</p>

      <h2>How long we keep it</h2>
      <p>We keep your account and progress for as long as the account exists. When you ask us to delete it, we remove your account, your progress, and the feedback you sent within 30 days. Server logs are kept by the host for a short period and then removed. Copies in backups can remain for a short while after deletion before they are overwritten.</p>

      <h2>Your rights</h2>
      <p>You can ask us to show you the data we hold about you, correct it, delete it, or stop using it. You can withdraw your consent whenever you like. You can name another person to exercise these rights for you if you cannot. To do any of this, contact us as set out below. If we do not resolve your complaint, you can take it to the Data Protection Board of India once it is in place.</p>

      <h2>Security</h2>
      <p>Traffic to the site is encrypted. Passwords are stored scrambled. Access to the database is limited to the site itself and to the administrators. No system is perfectly safe. If a breach affects your personal data, we will tell you and the authorities as the law requires.</p>

      <h2>Age</h2>
      <p>The site is for people aged 18 or over. If you are younger, please do not create an account. If we learn that a person under 18 has signed up, we will delete the account.</p>

      <h2>Changes</h2>
      <p>If we change this page in a way that matters, we will say so on the site before it takes effect. The date at the top shows the latest version.</p>

      <h2>Contact and complaints</h2>
      <Contact />
    </Legal>
  );
}
