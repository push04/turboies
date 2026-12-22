import urllib.request
# URLs from search results (official UPSC)
urls = {
 '2014_p1':'https://upsc.gov.in/sites/default/files/OBJ-MECH-I.pdf',
 '2014_p2':'https://upsc.gov.in/sites/default/files/OBJ-MECH-II.pdf',
 '2015_p1':'https://upsc.gov.in/sites/default/files/MECH-I.pdf',
 '2015_p2':'https://upsc.gov.in/sites/default/files/MECH_ENGG_II%20%281%29.pdf',
 '2016_p1':'https://upsc.gov.in/sites/default/files/MECH-ENGG-I.pdf',
 '2016_p2':'https://upsc.gov.in/sites/default/files/MECH-ENGG-II.pdf',
}
for k,u in urls.items():
    try:
        req=urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'})
        r=urllib.request.urlopen(req,timeout=30)
        data=r.read()
        print(k,'OK',len(data),data[:4])
    except Exception as e:
        print(k,'ERR',e)
