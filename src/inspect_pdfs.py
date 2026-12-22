from pypdf import PdfReader
from pathlib import Path
base = Path('ESE_ME_Papers')
for pdf in sorted(base.rglob('*.pdf')):
    try:
        r = PdfReader(str(pdf))
        n = len(r.pages)
        text = ''
        for i in range(min(2,n)):
            t = r.pages[i].extract_text() or ''
            text += t + '\n'
        text = ' '.join(text.split())[:800]
        print('===', pdf.relative_to(base))
        print('pages=', n)
        print(text)
        print()
    except Exception as e:
        print('===', pdf, 'ERROR', e)
