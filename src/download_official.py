# Try to download 2014-2016 from UPSC official (objective papers)
import os, urllib.request, time
targets = [
    (2014,'ESE_2014_ME_Objective_Paper1.pdf','https://upsc.gov.in/sites/default/files/OBJ-MECH-I.pdf'),
    (2014,'ESE_2014_ME_Objective_Paper2.pdf','https://upsc.gov.in/sites/default/files/OBJ-MECH-II.pdf'),
    (2015,'ESE_2015_ME_Objective_Paper1.pdf','https://upsc.gov.in/sites/default/files/MECH-I.pdf'),
    (2015,'ESE_2015_ME_Objective_Paper2.pdf','https://upsc.gov.in/sites/default/files/MECH_ENGG_II%20%281%29.pdf'),
    (2016,'ESE_2016_ME_Objective_Paper1.pdf','https://upsc.gov.in/sites/default/files/MECH-ENGG-I.pdf'),
    (2016,'ESE_2016_ME_Objective_Paper2.pdf','https://upsc.gov.in/sites/default/files/MECH-ENGG-II.pdf'),
    (2013,'ESE_2013_ME_Objective_Paper1.pdf','https://upsc.gov.in/sites/default/files/MECH-PAPER-I.pdf'),
    (2013,'ESE_2013_ME_Objective_Paper2.pdf','https://upsc.gov.in/sites/default/files/MECH-PAPER-II.pdf'),
    (2012,'ESE_2012_ME_Objective_Paper1.pdf','https://upsc.gov.in/sites/default/files/Mech-Engg-P-I.pdf'),
    (2012,'ESE_2012_ME_Objective_Paper2.pdf','https://upsc.gov.in/sites/default/files/Mech-Engg-P-II.pdf'),
    (2011,'ESE_2011_ME_Objective_Paper1.pdf','https://upsc.gov.in/sites/default/files/MECH-PAPER-I_0.pdf'),
    (2011,'ESE_2011_ME_Objective_Paper2.pdf','https://upsc.gov.in/sites/default/files/MECH-PAPER-II_0.pdf'),
    (2010,'ESE_2010_ME_Objective_Paper1.pdf','https://upsc.gov.in/sites/default/files/MECH_ENG_PAPER-I.pdf'),
    (2010,'ESE_2010_ME_Objective_Paper2.pdf','https://upsc.gov.in/sites/default/files/MECH_ENG_PAPER-II.pdf'),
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
            print('NOT PDF',name, len(data))
            continue
        with open(path,'wb') as f: f.write(data)
        print('saved',name,len(data))
    except Exception as e:
        print('FAILED',name,e)
    time.sleep(1)
