import urllib.request, os
# try syllabus from common locations
candidates = [
 'https://www.upsc.gov.in/sites/default/files/Notif-ESEP-2026-Engl-171025.pdf',
 'https://www.upsc.gov.in/sites/default/files/Notif-ESEP-2026-Engl-270925.pdf',
 'https://www.upsc.gov.in/sites/default/files/Notif-ESEP-2025-Engl-180924.pdf',
 'https://www.upsc.gov.in/sites/default/files/Notif-ESEP-2024-Engl-060923.pdf',
 'https://www.upsc.gov.in/sites/default/files/Notif-ESEP-23-engl-140922.pdf',
 'https://www.upsc.gov.in/sites/default/files/Notif-ESEP-2022-engl-220921.pdf',
]
for u in candidates:
    try:
        req=urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'})
        r=urllib.request.urlopen(req,timeout=30)
        data=r.read()
        if data.startswith(b'%PDF'):
            name = u.rsplit('/',1)[-1]
            open(os.path.join('ESE_ME_Papers',name),'wb').write(data)
            print('SAVED',len(data),name)
        else:
            print('NOTPDF',len(data),u)
    except Exception as e:
        print('ERR',e)
