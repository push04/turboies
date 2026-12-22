import urllib.request, re
url='https://www.upsc.gov.in/examinations/question-papers/question-papers-year-2014'
req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
try:
    data=urllib.request.urlopen(req,timeout=60).read().decode('utf-8','ignore')
    # find mech links
    for m in re.finditer(r'href="([^"]*[Mm]ech[^"]*\.pdf[^"]*)"', data):
        print(m.group(1))
    print('---')
    # also look around Mechanical
    for i,m in enumerate(re.finditer(r'Mechanical', data)):
        s=max(0,m.start()-100); e=min(len(data), m.end()+200)
        print(data[s:e].replace('\n',' ')[:250])
        print()
except Exception as e:
    print('ERR',e)
