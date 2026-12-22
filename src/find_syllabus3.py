import urllib.request, os
# try to find syllabus by guessing 2026/2025 notification names
names = [
 'Notif-ESEP-26-Engl-170925.pdf',
 'Notif-ESEP-25-Engl-180924.pdf',
 'Notif-ESEP-24-engl-060923.pdf',
 'Notif-ESEP-27-Engl-160926.pdf', # as given
 'Notif-ESEP-2027-Engl-160926.pdf',
 'Notif-ESE-27-Engl-160926.pdf',
 'Notice-ESEP-2027-Engl-160926.pdf',
]
# also try browsing the exam page
for n in names:
    for base in ['https://upsc.gov.in/sites/default/files/','https://www.upsc.gov.in/sites/default/files/']:
        url=base+n
        try:
            req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
            r=urllib.request.urlopen(req,timeout=20)
            data=r.read()
            if data.startswith(b'%PDF'):
                print('OK',len(data),url)
        except Exception as e:
            pass
print('done')
