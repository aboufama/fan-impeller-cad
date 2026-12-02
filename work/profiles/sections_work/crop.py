import cv2, sys, numpy as np
cv2.setNumThreads(1)
def crop(n, x0,y0,x1,y1, scale=4, out=None, enh=False, rot=0):
    im=cv2.imread(f'/home/user/fan-cad/photos/{n}.png')
    c=im[y0:y1,x0:x1]
    if enh:
        lab=cv2.cvtColor(c,cv2.COLOR_BGR2LAB)
        cl=cv2.createCLAHE(clipLimit=3.0,tileGridSize=(4,4))
        lab[...,0]=cl.apply(lab[...,0])
        c=cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)
    c=cv2.resize(c,None,fx=scale,fy=scale,interpolation=cv2.INTER_LANCZOS4)
    if enh:
        bl=cv2.GaussianBlur(c,(0,0),scale*1.0)
        c=cv2.addWeighted(c,1.8,bl,-0.8,0)
    if rot==90: c=cv2.rotate(c,cv2.ROTATE_90_CLOCKWISE)
    if rot==-90: c=cv2.rotate(c,cv2.ROTATE_90_COUNTERCLOCKWISE)
    if rot==180: c=cv2.rotate(c,cv2.ROTATE_180)
    out=out or f'c{n}_{x0}_{y0}.png'
    cv2.imwrite(out,c)
    print(out,c.shape)
if __name__=='__main__':
    a=sys.argv
    n=a[1]; x0,y0,x1,y1=map(int,a[2:6]); scale=float(a[6]) if len(a)>6 else 4
    out=a[7] if len(a)>7 else None
    enh=(len(a)>8 and a[8]=='1')
    rot=int(a[9]) if len(a)>9 else 0
    crop(n,x0,y0,x1,y1,scale,out,enh,rot)
