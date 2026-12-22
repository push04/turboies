import urllib.request, re, os
# Try common UPSC URL patterns for ESE papers
# The new pattern seems to be /sites/default/files/QP-ESEM-...
# Also try the previous-question-papers pages with different exam name encodings
urls = [
 'https://www.upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services+%28Preliminary%29+Examination%2C+2024',
 'https://www.upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services+%28Preliminary%29+Examination%2C+2023',
 'https://www.upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services+%28Preliminary%29+Examination%2C+2022',
 'https://www.upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services+%28Preliminary%29+Examination%2C+2021',
 'https://www.upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services+%28Preliminary%29+Examination%2C+2020',
]
all_links=[]
for url in urls:
    try:
        req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        data=urllib.request.urlopen(req,timeout=60).read().decode('utf-8','ignore')
        links = re.findall(r'href="([^"]*\.pdf[^"]*)"', data, re.I)
        mech = [l for l in links if 'mech' in l.lower()]
        print('URL:', url[-30:])
        print('  total pdf:', len(links), 'mech:', len(mech))
        for l in mech:
            print('   ', l)
        all_links.extend(mech)
    except Exception as e:
        print('ERR',e)
# dedupe
print('---ALL MECH---')
for l in sorted(set(all_links)):
    print(l)
