import re
html=open('src/prepp.html',encoding='utf-8',errors='ignore').read()
links = re.findall(r'https?://[^"\'\s]+\.pdf', html)
links = sorted(set(links))
mech = [l for l in links if 'mech' in l.lower()]
print('mech pdfs',len(mech))
for l in mech:
    print(l)
