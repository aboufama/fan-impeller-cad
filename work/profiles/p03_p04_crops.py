import cv2, numpy as np, sys
P='/home/user/fan-cad/photos/'
O='/home/user/fan-cad/work/profiles/'
def crop(name, x0,y0,x1,y1, s, out, enh=False):
    im=cv2.imread(P+name)
    c=im[y0:y1,x0:x1]
    c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
    if enh:
        lab=cv2.cvtColor(c,cv2.COLOR_BGR2LAB)
        cl=cv2.createCLAHE(clipLimit=3.0,tileGridSize=(4,4))
        lab[...,0]=cl.apply(lab[...,0])
        c=cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)
    cv2.imwrite(O+out,c)
    print(out,c.shape)
if __name__=='__main__':
    crop('02.png',80,750,580,1050,3,'p03_ref02_strips.png')
    crop('05.png',200,920,720,1230,3,'p03_ref05_strips.png')
    crop('03.png',400,440,800,700,4,'p03_bench.png')
    crop('03.png',400,440,800,700,4,'p03_bench_enh.png',True)
    crop('03.png',200,460,500,720,5,'p03_strip.png')
    crop('04.png',540,560,1020,1000,3,'p04_bench.png')
    crop('04.png',540,560,1020,1000,3,'p04_bench_enh.png',True)
    crop('04.png',300,580,640,900,5,'p04_strip.png')
