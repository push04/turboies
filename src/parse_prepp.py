import re
html=open('src/prepp.html',encoding='utf-8',errors='ignore').read()
# find all pdf urls
links = re.findall(r'https?://[^"\s\']+\.pdf', html, re.I)
links = sorted(set(links))
mech = [l for l in links if 'mechan' in l.lower() or 'mech' in l.lower()]
print('mech pdfs',len(mech))
for l in mech:
    print(l)
