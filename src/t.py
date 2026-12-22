import pymupdf, numpy as np
doc=pymupdf.open('ESE_ME_Papers/2026/ESE_2026_ME_Prelims.pdf')
for dpi in [150,180,220,300]:
    pix=doc[1].get_pixmap(dpi=dpi)
    img=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,pix.n)
    print(dpi, pix.width, pix.height, pix.n, img.shape, img.flags['C_CONTIGUOUS'])
