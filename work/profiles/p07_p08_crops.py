"""Crops / upscales for visual inspection of photos 07 and 08 (bench strips, held strip)."""
import cv2, numpy as np, sys
P='/home/user/fan-cad/photos/'; O='/home/user/fan-cad/work/profiles/'
def crop(name, roi, z, out, enh=False, grid=None):
    im=cv2.imread(P+name+'.png'); x0,y0,x1,y1=roi
    c=im[y0:y1,x0:x1]
    if enh:
        lab=cv2.cvtColor(c,cv2.COLOR_BGR2LAB)
        cl=cv2.createCLAHE(clipLimit=3.0,tileGridSize=(4,4))
        lab[...,0]=cl.apply(lab[...,0]); c=cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)
    c=cv2.resize(c,None,fx=z,fy=z,interpolation=cv2.INTER_LANCZOS4)
    if enh:
        bl=cv2.GaussianBlur(c,(0,0),z*1.2); c=cv2.addWeighted(c,2.0,bl,-1.0,0)
    if grid:
        for u in range((x0//grid+1)*grid,x1,grid):
            cv2.line(c,(int((u-x0)*z),0),(int((u-x0)*z),c.shape[0]),(0,0,255),1)
            cv2.putText(c,str(u),(int((u-x0)*z)+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
        for v in range((y0//grid+1)*grid,y1,grid):
            cv2.line(c,(0,int((v-y0)*z)),(c.shape[1],int((v-y0)*z)),(0,0,255),1)
            cv2.putText(c,str(v),(2,int((v-y0)*z)-2),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    cv2.imwrite(O+out,c)
if __name__=='__main__':
    crop('07',(760,400,1260,700),3,'p07_bench.png')
    crop('07',(760,400,1260,700),3,'p07_bench_enh.png',enh=True)
    crop('08',(740,320,1230,620),3,'p08_bench.png')
    crop('08',(740,320,1230,620),3,'p08_bench_enh.png',enh=True)
    crop('07',(640,560,1130,780),3,'p07_strip.png',grid=50)
    crop('08',(670,560,1250,760),2.5,'p08_strip.png',grid=50)
