import urllib.request, os
# download the syllabus/notification PDF
url = 'https://www.upsc.gov.in/sites/default/files/Notif-ESEP-2027-Engl-160926.pdf'
dest = 'ESE_ME_Papers/Notif-ESEP-2027-Engl-160926.pdf'
os.makedirs('ESE_ME_Papers', exist_ok=True)
req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
try:
    data=urllib.request.urlopen(req,timeout=120).read()
    open(dest,'wb').write(data)
    print('saved',len(data))
except Exception as e:
    print('ERR',e)
