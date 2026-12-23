'use client';
import { useEffect, useRef, useState } from 'react';
import Icon from './Icon';
import { supabaseBrowser } from '@/lib/supabase/client';
export const KINDS: [string, string][] = [['figure_mismatch', 'Figure does not match the question'], ['diagram_missing', 'Diagram or figure missing'], ['diagram_unclear', 'Diagram unclear'], ['crop_cut_off', 'Image cut off'], ['stem_wrong', 'Question text wrong'], ['option_wrong', 'Option text wrong'], ['options_missing', 'Options missing'], ['answer_wrong', 'Answer wrong'], ['duplicate', 'Duplicate question'], ['wrong_topic', 'Wrong topic'], ['other', 'Other']];
/** Report a problem with one question. Controlled: render with open=true, onClose resets it. */
export default function ReportDialog({ qid, open, onClose }: { qid: string | null; open: boolean; onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null); const [kind, setKind] = useState('figure_mismatch'); const [note, setNote] = useState(''); const [sent, setSent] = useState(false); const [err, setErr] = useState('');
  useEffect(() => { const d = ref.current; if (!d) return; if (open && !d.open) d.showModal(); if (!open && d.open) d.close(); }, [open]);
  const send = async () => {
    if (!qid) return; setErr(''); const { error } = await supabaseBrowser().from('question_reports').insert({ question_id: qid, kind, note: note.trim() || null });
    if (error) return setErr(error.message); setSent(true); setNote(''); setTimeout(() => { setSent(false); onClose(); }, 900);
  };
  return (
    <dialog ref={ref} onClose={onClose} onCancel={onClose}>
      <div className="label" style={{ marginBottom: 6 }}>Report a problem{qid ? ` / ${qid.replace('ESE-', '')}` : ''}</div>
      {err && <div className="err" role="alert">{err}</div>}
      <label className="field"><select className="sel" value={kind} onChange={(e) => setKind(e.target.value)} aria-label="Kind of problem">{KINDS.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
      <label className="field"><textarea className="ta" placeholder="What is wrong? (optional)" value={note} onChange={(e) => setNote(e.target.value)} maxLength={500} /></label>
      <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end' }}><button className="btn ghost" onClick={onClose}><span>Cancel</span></button><button className="btn solid" onClick={send}><Icon n={sent ? 'check' : 'flag'} size={18} /><span>{sent ? 'Saved' : 'Send report'}</span></button></div>
    </dialog>
  );
}
