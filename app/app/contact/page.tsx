import Legal, { Contact } from '@/components/Legal';
export const metadata = { title: 'Contact | Crankwise', description: 'How to reach the people behind Crankwise.' };
const phone = process.env.NEXT_PUBLIC_CONTACT_PHONE; const addr = process.env.NEXT_PUBLIC_CONTACT_ADDRESS; const biz = process.env.NEXT_PUBLIC_OPERATOR_NAME;
export default function ContactPage() {
  return (
    <Legal title="Contact us">
      <p>Questions about your account, a payment, a wrong question, or your data? Write to us and a person will reply.</p>
      <Contact />
      {(biz || phone || addr) && <>
        <h2>Business details</h2>
        <ul>{biz && <li><b>Name.</b> {biz}</li>}{addr && <li><b>Address.</b> {addr}</li>}{phone && <li><b>Phone.</b> {phone}</li>}</ul>
      </>}
      <h2>What to include</h2>
      <p>For a payment problem, send the email you signed in with and the date you paid. For a wrong question, use the Report button on the question itself, so we can find it straight away.</p>
    </Legal>
  );
}
