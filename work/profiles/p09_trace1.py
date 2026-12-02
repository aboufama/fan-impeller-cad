# pass 1: row-wise scan of the low-chroma silhouette of the held strip in photo 09
import cv2, numpy as np
from p06_p09_lib import *
bgr,L,a,b,C=load('09.png')
Cs=cv2.GaussianBlur(C,(0,0),0.6)
rows=[]
xr_prev=None
for y in range(474,770):
    row=Cs[y,440:600]
    m=row<16
    # connected runs
    lab,n=ndi.label(m)
    best=None
    for i in range(1,n+1):
        idx=np.where(lab==i)[0]
        if len(idx)<5: continue
        xl,xr=idx[0]+440,idx[-1]+440
        if xr_prev is None:
            if 460<xl<490: best=(xl,xr)
        else:
            if xl<=xr_prev+3 and xr>=xr_prev-25:
                if best is None or abs(xr-xr_prev)<abs(best[1]-xr_prev): best=(xl,xr)
    if best is None: continue
    xl,xr=best
    # subpixel half-level (16) crossing on the right
    def cross(x_in,x_out):
        v0,v1=Cs[y,x_in],Cs[y,x_out]
        return x_in+(16-v0)/(v1-v0)*(x_out-x_in) if v1!=v0 else x_in
    xrs=cross(xr,xr+1) if xr+1<C.shape[1] else xr
    xls=cross(xl,xl-1)
    rows.append((y,xls,xrs))
    xr_prev=xr
rows=np.array(rows)
np.save(O+'p09_rows.npy',rows)
for r in rows[::8]: print('%d  left %.1f right %.1f  width %.1f'%(r[0],r[1],r[2],r[2]-r[1]))
