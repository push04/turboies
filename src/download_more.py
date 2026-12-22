import urllib.request, re, os
# Try to get 2014-2016 from prepp.in CDN links we saw in search results
targets = [
    (2014,'ESE_2014_ME_Objective_Paper1.pdf','https://cdn-images.prepp.in/public/image/ESE_Mechanical_2014_Paper_1_English_07a9c27ecd09872168b15afc0d5c5c7c.pdf'),
    (2014,'ESE_2014_ME_Objective_Paper2.pdf','https://cdn-images.prepp.in/public/image/ESE_Mechanical_2014_Paper_2_English_d870d3bf052130dbee18106fb21d52de.pdf'),
]
# Also try educationobserver links (may not be direct pdf)
# Try adda247 patterns
more = [
    (2015,'ESE_2015_ME_Objective_Paper1.pdf','https://upsc.gov.in/sites/default/files/MECH-ENGG-P-I_0.pdf'),
    (2015,'ESE_2015_ME_Objective_Paper2.pdf','https://upsc.gov.in/sites/default/files/MECH-ENGG-PAPER-II.pdf'),
    (2016,'ESE_2016_ME_Objective_Paper1.pdf','https://upsc.gov.in/sites/default/files/MECH-ENGG-P-I.pdf'),
    (2016,'ESE_2016_ME_Objective_Paper2.pdf','https://upsc.gov.in/sites/default/files/MECH-ENGG-P-II.pdf'),
]
for year,name,url in targets+more:
    folder=os.path.join('ESE_ME_Papers',str(year))
    os.makedirs(folder,exist_ok=True)
    path=os.path.join(folder,name)
    if os.path.exists(path) and os.path.getsize(path)>10000:
        print('exists',name); continue
    try:
        req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        data=urllib.request.urlopen(req,timeout=120).read()
        if not data.startswith(b'%PDF'):
            print('NOT PDF',name,len(data),data[:80])
            continue
        with open(path,'wb') as f: f.write(data)
        print('saved',name,len(data))
    except Exception as e:
        print('FAILED',name,e)
