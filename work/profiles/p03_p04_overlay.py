import cv2, numpy as np, sys
from p03_p04_lib import *
def overlay(name, roi, z, curves, out, pts=None, lw=1):
    """curves: list of (Nx2 full-res px array, BGR colour)."""
    im=cv2.imread(P+name+'.png')
    x0,y0,x1,y1=roi
    cr=cv2.resize(im[y0:y1,x0:x1],None,fx=z,fy=z,interpolation=cv2.INTER_LANCZOS4)
    def tp(p): return np.round(((p-np.array([x0,y0]))*z+(z-1)/2.0)*8).astype(np.int32)   # pixel-centre aware, 3 fractional bits
    for cv_,col in curves:
        cv2.polylines(cr,[tp(cv_).reshape(-1,1,2)],False,col,lw,cv2.LINE_AA,shift=3)
    if pts is not None:
        for p,col in pts:
            q=tp(np.array(p,float)); cv2.circle(cr,(int(q[0]),int(q[1])),4*8,col,1,cv2.LINE_AA,shift=3)
    cv2.imwrite(O+out,cr); return cr.shape
if __name__=='__main__':
    t=np.load(O+'p04_trace.npz')
    curves=[(t['upper'],(0,0,255)),(t['lower'],(255,80,0)),(t['center'],(0,220,0)),(t['lower_meas'],(255,0,255)),(t['sil_low'],(0,200,255))]
    print(overlay('04',(330,620,480,770),8,curves,'p04_chk_a.png'))
    print(overlay('04',(440,700,620,870),8,curves,'p04_chk_b.png'))
