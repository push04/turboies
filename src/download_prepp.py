import urllib.request, os, time
targets = [
    (2015,'ESE_2015_ME_Objective_Paper1.pdf','https://cdn-images.prepp.in/public/image/ESE_Mechanical_2015_Paper_1_English_c3b6e4cd61091af1fce9b56de8b9be2c.pdf'),
    (2015,'ESE_2015_ME_Objective_Paper2.pdf','https://cdn-images.prepp.in/public/image/ESE_Mechanical_2015_Paper_2_English_982ae5ad425a4102ce4f0e02bd73ceeb.pdf'),
    (2016,'ESE_2016_ME_Objective_Paper1.pdf','https://cdn-images.prepp.in/public/image/ESE_Mechanical_2016_Paper_1_English_dd728280f60bdaa3a8a22efcab570848.pdf'),
]
for year,name,url in targets:
    folder=os.path.join('ESE_ME_Papers',str(year))
    os.makedirs(folder,exist_ok=True)
    path=os.path.join(folder,name)
    if os.path.exists(path) and os.path.getsize(path)>10000:
        print('exists',name); continue
    try:
        req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        data=urllib.request.urlopen(req,timeout=120).read()
        if not data.startswith(b'%PDF'):
            print('NOT PDF',name,len(data))
            continue
        with open(path,'wb') as f: f.write(data)
        print('saved',name,len(data))
    except Exception as e:
        print('FAILED',name,e)
    time.sleep(1)
