"""List open question reports from Supabase (service role, server-side only). Usage: python -I src/fetch_reports.py [--kind figure_mismatch] [--all]
Writes question_bank/reports_open.json so fixes can be done in bulk; mark fixed with --fix ID "note"."""
import json, sys, urllib.request, urllib.parse
env = dict(l.strip().split('=', 1) for l in open('.env', encoding='utf-8') if '=' in l and not l.startswith('#'))
H = {'apikey': env['SUPABASE_SECRET_KEY'], 'Authorization': 'Bearer ' + env['SUPABASE_SECRET_KEY'], 'Content-Type': 'application/json'}
def rest(path, method='GET', body=None):
    r = urllib.request.Request(env['SUPABASE_URL'] + '/rest/v1/' + path, data=json.dumps(body).encode() if body else None, headers=H, method=method)
    return json.load(urllib.request.urlopen(r, timeout=30))
a = sys.argv[1:]
if '--fix' in a:
    i = a.index('--fix'); rest(f'question_reports?id=eq.{a[i+1]}', 'PATCH', {'status': 'fixed', 'fix_note': a[i+2] if len(a) > i+2 else '', 'resolved_at': 'now()'}); print('marked fixed', a[i+1]); sys.exit()
q = 'question_reports?select=id,question_id,kind,note,status,created_at,questions(year,paper,number,crop_path)&order=created_at.desc'
if '--all' not in a: q += '&status=eq.open'
if '--kind' in a: q += '&kind=eq.' + a[a.index('--kind') + 1]
rows = rest(q); json.dump(rows, open('question_bank/reports_open.json', 'w'), indent=1)
by = {}
for r in rows: by[r['kind']] = by.get(r['kind'], 0) + 1
print(len(rows), 'reports', by)
