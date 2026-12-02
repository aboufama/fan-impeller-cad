import cv2, numpy as np
P='/home/user/fan-cad/photos/'
O='/home/user/fan-cad/work/profiles/'
def enh(name,x0,y0,x1,y1,s,out,unsharp=True):
    im=cv2.imread(P+name)
    c=im[y0:y1,x0:x1]
    c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
    lab=cv2.cvtColor(c,cv2.COLOR_BGR2LAB)
    cl=cv2.createCLAHE(clipLimit=4.0,tileGridSize=(4,4))
    lab[...,0]=cl.apply(lab[...,0])
    c2=cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)
    if unsharp:
        g=cv2.GaussianBlur(c2,(0,0),s*2.0)
        c2=cv2.addWeighted(c2,2.2,g,-1.2,0)
    cv2.imwrite(O+out,c2)
enh('09.png',490,630,760,900,5,'p09_bench_enh.png')
enh('06.png',330,590,640,820,5,'p06_bench_enh.png')
