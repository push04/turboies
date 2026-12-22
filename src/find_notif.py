import urllib.request, re
# try to find the actual notification PDF
url='https://www.upsc.gov.in/examinations/Engineering%20Services%20%28Preliminary%29%20Examination%2C%202027'
req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
try:
    data=urllib.request.urlopen(req,timeout=60).read().decode('utf-8','ignore')
    pdfs = re.findall(r'href="([^"]*Notif[^"]*ESE[^"]*\.pdf[^"]*)"', data, re.I)
    print('pdfs',pdfs[:10])
    # also any pdf
    allpdf = re.findall(r'href="([^"]+\.pdf)"', data, re.I)
    for p in allpdf[:20]:
        if 'notif' in p.lower() or 'syllab' in p.lower() or 'mech' in p.lower():
            print(' ',p)
except Exception as e:
    print('ERR',e)
