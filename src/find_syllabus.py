import urllib.request, re
# try the syllabus URL variations
candidates = [
 'https://www.upsc.gov.in/sites/default/files/Notif-ESEP-2027-Engl-160926.pdf',
 'https://upsc.gov.in/sites/default/files/Notif-ESEP-2027-Engl-160926.pdf',
 'https://www.upsc.gov.in/sites/default/files/Notif-ESEP-26-Engl-170925.pdf',
 'https://upsc.gov.in/sites/default/files/Notif-ESEP-26-Engl-170925.pdf',
 'https://www.upsc.gov.in/sites/default/files/Notif-ESEP-25-engl-180924.pdf',
]
for u in candidates:
    try:
        req=urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'})
        r=urllib.request.urlopen(req,timeout=30)
        data=r.read()
        print('OK',len(data),u)
    except Exception as e:
        print('ERR',e)
