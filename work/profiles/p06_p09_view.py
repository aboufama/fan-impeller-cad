"""Crop / enhance helper for photos 06 and 09 (p06_/p09_ scratch views)."""
import cv2, numpy as np, sys
cv2.setNumThreads(1)
P='/home/user/fan-cad/photos/'
O='/home/user/fan-cad/work/profiles/'
def view(name,x0,y0,x1,y1,s,out,enh=False,step=10,lab=50,gridon=True):
    im=cv2.imread(P+name)
    c=im[y0:y1,x0:x1].copy()
    if enh:
        labc=cv2.cvtColor(c,cv2.COLOR_BGR2LAB)
        cl=cv2.createCLAHE(clipLimit=3.0,tileGridSize=(4,4))
        labc[...,0]=cl.apply(labc[...,0])
        c=cv2.cvtColor(labc,cv2.COLOR_LAB2BGR)
    c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
    if gridon:
        for x in range((x0//step+1)*step,x1,step):
            X=int(round((x-x0+0.5)*s-0.5))
            if x%lab==0:
                cv2.line(c,(X,0),(X,22),(0,0,255),1)
                cv2.putText(c,str(x),(X+2,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
            else: cv2.line(c,(X,0),(X,6),(0,0,255),1)
        for y in range((y0//step+1)*step,y1,step):
            Y=int(round((y-y0+0.5)*s-0.5))
            if y%lab==0:
                cv2.line(c,(0,Y),(22,Y),(0,0,255),1)
                cv2.putText(c,str(y),(24,Y+4),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
            else: cv2.line(c,(0,Y),(6,Y),(0,0,255),1)
    cv2.imwrite(O+out,c); print(out,c.shape)
if __name__=='__main__':
    a=sys.argv
    view(a[1],int(a[2]),int(a[3]),int(a[4]),int(a[5]),float(a[6]),a[7],enh=(len(a)>8 and a[8]=='1'))
