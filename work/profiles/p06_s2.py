# photo 06, step 2: per-station centre / width of the defocused band from the chroma dip (valid where the
# background on both sides is chromatic: skin or bench), plus weak lightness cues over the white bench strips
import cv2, numpy as np
cv2.setNumThreads(1)
from scipy.ndimage import gaussian_filter1d
O='/home/user/fan-cad/work/profiles/'
d=np.load(O+'p06_straight_seed.npz'); offs=d['offs']; s=d['s']; L=d['L']; C=d['C']; cl=d['cl']; n=d['n']
Cf=gaussian_filter1d(C,4,axis=0); Lf=gaussian_filter1d(L,4,axis=0)   # 2 px along station
rows=[]
for i in range(0,len(s),2):   # every 1 px
    c=Cf[i]
    # band core: minimum chroma within |o|<14
    core=(np.abs(offs)<14)
    j=np.where(core)[0][np.argmin(c[core])]
    cmin=c[j]
    # backgrounds: median chroma 26..40 px to each side
    bl=np.median(c[(offs>26)&(offs<42)]); br=np.median(c[(offs<-26)&(offs>-42)])
    ok = (bl>17) and (br>17) and (cmin<12)
    # half-level crossings walking outward from the core
    def cross(sign,bg):
        thr=0.5*(bg+cmin); k=j
        while 0<k<len(offs)-1 and c[k]<thr: k+=sign
        k0=k-sign
        if c[k]==c[k0]: return offs[k]
        return offs[k0]+(thr-c[k0])/(c[k]-c[k0])*(offs[k]-offs[k0])
    ol=cross(+1,bl); orr=cross(-1,br)
    # 25% / 75% levels for an edge-blur estimate (left side)
    rows.append((s[i],ol,orr,0.5*(ol+orr),ol-orr,cmin,bl,br,float(ok),Lf[i,j]))
rows=np.array(rows); np.save(O+'p06_s2_rows.npy',rows)
np.set_printoptions(linewidth=200,suppress=True,precision=1)
print('   s   left  right  centre width cmin  bgL  bgR ok  Lcore')
for r in rows[::10]: print(' '.join(f'{v:6.1f}' for v in r))
