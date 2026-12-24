import nodemailer from 'nodemailer';
const ok = () => !!(process.env.SMTP_HOST && process.env.SMTP_USER && process.env.SMTP_PASS);
export const mailReady = ok;
let tx: ReturnType<typeof nodemailer.createTransport> | null = null;
const transport = () => tx ||= nodemailer.createTransport({ host: process.env.SMTP_HOST, port: Number(process.env.SMTP_PORT || 587), secure: false, requireTLS: true, auth: { user: process.env.SMTP_USER, pass: process.env.SMTP_PASS }, connectionTimeout: 6000, socketTimeout: 8000 });
export const FROM = process.env.MAIL_FROM || 'Crankwise <noreply@crankwise.online>';
export async function sendMail(to: string, subject: string, html: string, text: string) {
  if (!ok()) return false;
  const reply = process.env.NEXT_PUBLIC_CONTACT_EMAIL;
  await transport().sendMail({ from: FROM, to, subject, html, text, replyTo: reply || undefined, headers: { 'X-Auto-Response-Suppress': 'OOF, AutoReply', 'Auto-Submitted': 'auto-generated' } });
  return true;
}
