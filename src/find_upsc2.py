import urllib.request, re, os
# Try to fetch UPSC question paper pages
urls = [
    'https://upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services+%28Preliminary%29+Examination%2C+2024',
    'https://upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services',
    'https://upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=All',
]
for url in urls:
    try:
        req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        data=urllib.request.urlopen(req,timeout=60).read().decode('utf-8','ignore')
        links = re.findall(r'href="([^"]*(?:MECH|Mechanical)[^"]*\.pdf[^"]*)"', data, re.I)
        print('URL:', url[:80])
        print('  mech links:', len(links))
        for l in links[:10]:
            print('  ',l)
    except Exception as e:
        print('ERR',e,'for',url[:60])
