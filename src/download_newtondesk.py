import urllib.request, os, re, time

IDS = {
2000:('13DXdYwxjZa-Tr3Zp85EgbNSIWbUEU-mS','1ibYKyTDB_Cpl-xmJBYwz1rARUMATeLGP'),
2001:('1n4B7gXeWKrdXMyC6mrWJ7BrQER-QDi0G','142VQAXsdcn77xy4jasSAbc3jamlQhuAF'),
2002:('1so3or6nPPgbcuzoFPx_wt2_sHCt3czY9','1YuBBWpg2cYWkqSMNbSF53xMgxrhIN7-m'),
2003:('1Z5kwGSm625RSi3eCVhe-Z3ag4ML8cEWw','1LuW8Ed6T5y2rIf-h4kPvzYvQfXXRCWNQ'),
2004:('1UnnsvVIsVnFHrX5htCMYwLYUBrQPy6xR','10h59cQLK4J2CoOy0wkmqpBw9ZgGXnVS4'),
2005:('15RGRkedtMexGN-7rT58sPj_3R56v_pV4','1PIc09ht_wow37K3xrLCNKBwbMU4UBg7N'),
2006:('1po8uY2ls-ymiVBj6hf7xvGXgt7VxtElr','1gdf7UNwChACc61Eg1o3hyafHnLiPMw3L'),
2007:('17It37_O_yuzlzFwlGVzVRFwLlWJNH30Z','1aa2iMIIJRG7F_q941QXgblgSvx90hgjU'),
2008:('1fkAO64Yk7H26A7amP1wOOT1sTj1ODCif','1bch5jMBGmzCsL0Go6q4x-lMxyPIoL01-'),
2009:('16EGslx3BvzcRouPwoGg5POmLqNBVMAeo','10tznbATr-G9capA74UbUQxFyha-gTaTc'),
2010:('1MVTcpZonk_taivHXvT3d5_gEoDGXD60S','1nBQ1CkKaouUtbVHpmRD50eZQ2wscxVW7'),
2011:('1f9XUPKDThHEU7Xz8l08uGpWuoSK6Q6tk','1ovvmtj8R7nyOUX_5bzhtdmutS4aoSzWE'),
2012:('1JBzxeevLIluF1WFgcXjJEdbyt20sc5Rj','1hxUakkCjqLCucvN7IU1jgqgvL6QxCI3A'),
}

def get(url):
    req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
    return urllib.request.urlopen(req,timeout=90).read()

def gdrive(fid):
    for base in [f'https://drive.google.com/uc?export=download&id={fid}',
                 f'https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t']:
        try:
            data=get(base)
            if data.startswith(b'%PDF'):
                return data, base
            # parse confirm token
            m=re.search(r'confirm=([0-9A-Za-z_-]+)', data.decode('utf-8','ignore'))
            if m:
                u=f'https://drive.google.com/uc?export=download&confirm={m.group(1)}&id={fid}'
                data=get(u)
                if data.startswith(b'%PDF'):
                    return data, u
            print('  not pdf', len(data), data[:40])
        except Exception as e:
            print('  err',str(e)[:80])
    return None,None

for year,(p1,p2) in IDS.items():
    for n,fid in ((1,p1),(2,p2)):
        name=f'ESE_{year}_ME_Objective_Paper{n}.pdf'
        folder=os.path.join('ESE_ME_Papers',str(year))
        os.makedirs(folder,exist_ok=True)
        path=os.path.join(folder,name)
        if os.path.exists(path) and os.path.getsize(path)>10000:
            print('exists',name); continue
        data,src=gdrive(fid)
        if data:
            open(path,'wb').write(data)
            print('SAVED',name,len(data),src[:60])
        else:
            print('FAILED',name,fid)
        time.sleep(0.3)
