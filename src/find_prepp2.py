import urllib.request, os, re
# Try to fetch prepp.in page content via python with headers
req=urllib.request.Request('https://prepp.in/ies-exam/practice-papers', headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'})
try:
    data=urllib.request.urlopen(req,timeout=60).read().decode('utf-8','ignore')
    # find all mechanical pdf links
    links = re.findall(r'https?://[^"\s\']*Mechanical[^"\s\']*\.pdf', data, re.I)
    links = sorted(set(links))
    print('found',len(links))
    for l in links:
        print(l)
    # also save page for inspection
    open('src/prepp.html','w',encoding='utf-8').write(data[:200000])
    print('saved html')
except Exception as e:
    print('ERR',e)
