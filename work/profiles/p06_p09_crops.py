import cv2, sys
P='/home/user/fan-cad/photos/'
O='/home/user/fan-cad/work/profiles/'
def crop(name, x0,y0,x1,y1, s, out):
    im=cv2.imread(P+name)
    c=im[y0:y1,x0:x1]
    c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
    cv2.imwrite(O+out,c)
    print(out,c.shape)
crop('02.png',90,760,340,1040,5,'p06_ref02_strips.png')
crop('05.png',0,0,954,1360,1,'p06_ref05_full.png')
crop('06.png',300,380,600,900,4,'p06_strip.png')
crop('06.png',320,580,660,830,4,'p06_bench.png')
crop('09.png',420,440,620,800,5,'p09_strip.png')
crop('09.png',480,620,780,920,4,'p09_bench.png')
