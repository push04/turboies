import pymupdf, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
doc=pymupdf.open('ESE_ME_Papers/Notif-ESEP-2027-Engl-160926.pdf')
for i in range(44,50):
    print('========== PAGE',i+1,'==========')
    print(doc[i].get_text('text'))
