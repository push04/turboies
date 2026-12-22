import urllib.request, re
# try the UPSC exam page for ESEP 2027
url='https://www.upsc.gov.in/examinations/Engineering%20Services%20%28Preliminary%29%20Examination%2C%202027'
req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
try:
    data=urllib.request.urlopen(req,timeout=60).read().decode('utf-8','ignore')
    # find all pdf links
    pdfs = re.findall(r'href="([^"]+\.pdf)"', data, re.I)
    for p in pdfs:
        print(p)
    # also find notification links
    for m in re.finditer(r'href="([^"]+)"[^>]*>([^<]*Notif[^<]*)', data, re.I):
        print('NOTIF:', m.group(2).strip(), '->', m.group(1))
except Exception as e:
    print('ERR',e)
