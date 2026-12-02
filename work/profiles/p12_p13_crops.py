import cv2, numpy as np
cv2.setNumThreads(1)
P='/home/user/fan-cad/photos/'
def crop(name, x0,y0,x1,y1, z, out, enh=False):
    im=cv2.imread(P+name)
    c=im[y0:y1,x0:x1]
    if enh:
        lab=cv2.cvtColor(c,cv2.COLOR_BGR2LAB)
        cl=cv2.createCLAHE(clipLimit=3.0,tileGridSize=(4,4))
        lab[...,0]=cl.apply(lab[...,0])
        c=cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)
    c=cv2.resize(c,None,fx=z,fy=z,interpolation=cv2.INTER_LANCZOS4)
    cv2.imwrite(out,c)
    print(out,c.shape)
crop('02.png',90,750,340,1040,4,'p12_ref02_strips.png')
crop('05.png',200,900,520,1260,3,'p12_ref05_strips.png')
# photo 12: strip region and bench region
crop('12.png',380,560,580,880,4,'p12_strip.png')
crop('12.png',680,380,1016,900,3,'p12_bench.png')
crop('12.png',680,380,1016,900,3,'p12_bench_enh.png',enh=True)
crop('13.png',380,700,580,1010,4,'p13_strip.png')
crop('13.png',720,540,960,960,3,'p13_bench.png')
crop('13.png',720,540,960,960,3,'p13_bench_enh.png',enh=True)
