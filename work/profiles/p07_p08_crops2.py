"""Crops for visual inspection of photos 07/08 (bench strips, held strip). Prefix p07_/p08_ only."""
import cv2, numpy as np, sys
cv2.setNumThreads(1)
P='/home/user/fan-cad/photos/'; O='/home/user/fan-cad/work/profiles/'
def crop(name, roi, z, out, enh=0, grid=None, gamma=None):
    im=cv2.imread(P+name+'.png'); x0,y0,x1,y1=roi
    c=im[y0:y1,x0:x1]
    if enh:
        lab=cv2.cvtColor(c,cv2.COLOR_BGR2LAB)
        cl=cv2.createCLAHE(clipLimit=float(enh),tileGridSize=(4,4))
        lab[...,0]=cl.apply(lab[...,0]); c=cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)
    if gamma:
        c=(255*(c/255.0)**gamma).astype(np.uint8)
    c=cv2.resize(c,None,fx=z,fy=z,interpolation=cv2.INTER_LANCZOS4)
    if grid:
        for u in range((x0//grid+1)*grid,x1,grid):
            cv2.line(c,(int((u-x0)*z),0),(int((u-x0)*z),c.shape[0]),(0,0,255),1)
            cv2.putText(c,str(u),(int((u-x0)*z)+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
        for v in range((y0//grid+1)*grid,y1,grid):
            cv2.line(c,(0,int((v-y0)*z)),(c.shape[1],int((v-y0)*z)),(0,0,255),1)
            cv2.putText(c,str(v),(2,int((v-y0)*z)-2),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    cv2.imwrite(O+out,c)
if __name__=='__main__':
    crop('07',(780,410,1000,700),5,'p07_benchstrips.png',gamma=2.2)
    crop('08',(750,330,990,610),5,'p08_benchstrips.png',gamma=2.2)
    crop('07',(650,580,1110,760),3,'p07_strip3x.png',grid=50)
    crop('08',(680,570,1240,750),2.6,'p08_strip3x.png',grid=50)
