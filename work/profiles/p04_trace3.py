import cv2, numpy as np, json
from scipy.ndimage import percentile_filter, median_filter
from p03_p04_lib import *
im,L,C,a,b=load('04')
d=np.load(O+'p04_straight1.npz'); offs=d['offs']; s=d['s']; c=d['c']; n=d['n']
e=np.load(O+'p04_edges2.npz'); top=e['top']
# --- pass 2: reference curve = top edge + 7.8 px inward
ok=(s>32)&(s<334)&np.isfinite(top)
spl=robust_spline(s[ok],top[ok],s_factor=0.05)
sref=np.arange(26,345,0.5)   # extrapolates a little at both ends
ci=np.c_[np.interp(sref,s,c[:,0]),np.interp(sref,s,c[:,1])]
ni=np.c_[np.interp(sref,s,n[:,0]),np.interp(sref,s,n[:,1])]
ni/=np.linalg.norm(ni,axis=1)[:,None]
c2=ci+(spl(np.clip(sref,32,334))+7.8)[:,None]*ni
c2=extend_curve(c2,50,40,fitlen=40)
c2,s2=resample_arclen(c2,0.5)
t2,n2=tangents_normals(c2,sm=12)
half=24
SL,offs=straighten(L,c2,n2,half=half,dn=0.25)
SC,_=straighten(C,c2,n2,half=half,dn=0.25)
chs=[straighten(im[...,i].astype(np.float32),c2,n2,half=half,dn=0.25)[0] for i in range(3)]
rgb=np.transpose(np.dstack(chs).clip(0,255).astype(np.uint8),(1,0,2))
np.savez(O+'p04_straight2.npz',c=c2,s=s2,t=t2,n=n2,SL=SL,SC=SC,offs=offs,rgb=rgb)
print('pass2 curve len',s2[-1])
