import urllib.request, re, os
# Try to find more prepp.in ESE mechanical papers
base='https://prepp.in/ies-exam/practice-papers'
req=urllib.request.Request(base, headers={'User-Agent':'Mozilla/5.0'})
try:
    data=urllib.request.urlopen(req,timeout=60).read().decode('utf-8','ignore')
    # find mechanical paper links
    links = re.findall(r'https://cdn-images\.prepp\.in[^"\']*Mechanical[^"\']*\.pdf', data, re.I)
    links = sorted(set(links))
    print('found',len(links))
    for l in links:
        print(l)
except Exception as e:
    print('ERR',e)
