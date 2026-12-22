import urllib.request, os, re, time

targets = [
 (2013,'ESE_2013_ME_Objective_Paper1.pdf','https://drive.google.com/uc?export=download&id=1gPHGW3A6BfpC_CBuv8HR7z5mftvQDHLF'),
 (2013,'ESE_2013_ME_Objective_Paper2.pdf','https://drive.google.com/uc?export=download&id=1p0qdnADZd23MnIrjcGvk67Vd8diQHUM2'),
 (2016,'ESE_2016_ME_Objective_Paper2.pdf','https://web.archive.org/web/20160910110541id_/http://www.upsc.gov.in/sites/default/files/MECH%20ENGG%20%20PAPER-2A.pdf'),
 (2016,'ESE_2016_ME_Objective_Paper2_newtondesk.pdf','https://drive.google.com/uc?export=download&id=19UbCVW0F8cjHewGB0HDuJodUeihOxlvB'),
]

def get(url):
    req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
    return urllib.request.urlopen(req,timeout=90).read()

for year,name,url in targets:
    folder=os.path.join('ESE_ME_Papers',str(year))
    os.makedirs(folder,exist_ok=True)
    path=os.path.join(folder,name)
    if os.path.exists(path) and os.path.getsize(path)>10000:
        print('exists',name); continue
    try:
        data=get(url)
        if data.startswith(b'%PDF'):
            open(path,'wb').write(data)
            print('SAVED',name,len(data),url[:70])
        else:
            m=re.search(r'confirm=([0-9A-Za-z_-]+)', data.decode('utf-8','ignore'))
            if m:
                data=get(url+'&confirm='+m.group(1))
                if data.startswith(b'%PDF'):
                    open(path,'wb').write(data)
                    print('SAVED',name,len(data),'confirm')
                else:
                    print('NOTPDF',name,len(data))
            else:
                print('NOTPDF',name,len(data),data[:40])
    except Exception as e:
        print('FAILED',name,str(e)[:80])
    time.sleep(0.5)
