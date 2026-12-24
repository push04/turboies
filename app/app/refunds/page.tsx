import Legal, { Contact } from '@/components/Legal';
export const metadata = { title: 'Refund and cancellation | Crankwise', description: 'How to cancel Crankwise Plus and when you get a refund.' };
export default function Refunds() {
  return (
    <Legal title="Refund and cancellation policy">
      <p>Crankwise Plus is a digital subscription. This page says how to cancel it and when we give your money back.</p>
      <h2>Cancelling</h2>
      <p>You can cancel at any time from the <a href="/pricing">Pricing page</a>. After you cancel, you are not charged again. Plus stays on until the end of the period you already paid for, and then your account goes back to the Free plan. You keep all your progress.</p>
      <h2>Refunds</h2>
      <ul>
        <li><b>First 7 days.</b> If you ask within 7 days of your first payment, and you have used fewer than 20 AI answers since paying, we refund the full amount.</li>
        <li><b>Charged by mistake.</b> If you were charged twice, or charged after you cancelled, we refund that charge in full whenever you tell us.</li>
        <li><b>Plus did not switch on.</b> If you paid and Plus did not start and we cannot fix it within 2 days, we refund in full.</li>
        <li><b>Otherwise.</b> We do not refund the part of a period that has already started, because Plus is available to you for the whole period.</li>
      </ul>
      <h2>How refunds are paid</h2>
      <p>Approved refunds go back to the same card, UPI id or bank account you paid from. Razorpay processes them, and the money usually reaches you in 5 to 7 working days after we approve it.</p>
      <h2>How to ask</h2>
      <p>Tell us the email you signed in with and roughly when you paid.</p>
      <Contact />
    </Legal>
  );
}
