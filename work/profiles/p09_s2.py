# photo 09, step 2: sub-pixel clean (right, +Z-face side) silhouette edge -> smooth spline; re-straighten about it
import cv2, numpy as np
cv2.setNumThreads(1)
from p06_p09_lib import *
from scipy.interpolate import splprep, splev, UnivariateSpline
from scipy.ndimage import gaussian_filter1d, median_filter
bgr,L,a,b,C=load('09.png')
d=np.load(O+'p09_straight_seed.npz'); cl=d['cl']; s=d['s']; offs=d['offs']; n=d['n']
Ls=d['L']; Cs=d['C']
# smooth lightly along station (rows) to suppress noise: 1.5 px = 3 rows
Lf=gaussian_filter1d(Ls,2,axis=0); Cf=gaussian_filter1d(Cs,2,axis=0)
edge=[]   # (station, offset, kind)
for i in range(len(s)):
    cprof=Cf[i]; lprof=Lf[i]
    # walk from the far right (most negative offset) inward
    j0=np.searchsorted(offs,-24); j1=np.searchsorted(offs,2)
    seg=cprof[j0:j1]; segL=lprof[j0:j1]; o=offs[j0:j1]
    bgC=np.median(seg[:16])   # 4 px of far background
    if bgC>15:   # chromatic background (skin / bench): half-level of chroma
        inC=np.min(seg)
        thr=0.5*(bgC+max(inC,3.0))
        k=np.where(seg<thr)[0]
        if len(k)==0: continue
        k=k[0]
        if k==0: continue
        oe=o[k-1]+(thr-seg[k-1])/(seg[k]-seg[k-1])*(o[k]-o[k-1])
        edge.append((s[i],oe,0))
    else:        # white blurred bench strip behind: use lightness step (bright background -> grey face)
        bgL=np.median(segL[:16])
        # inside level: median of L in the 3..7 px inside zone found iteratively: take min-smoothed plateau
        inL=np.percentile(segL,20)
        thr=0.5*(bgL+inL)
        k=np.where(segL<thr)[0]
        if len(k)==0: continue
        k=k[0]
        if k==0: continue
        oe=o[k-1]+(thr-segL[k-1])/(segL[k]-segL[k-1])*(o[k]-o[k-1])
        edge.append((s[i],oe,1))
edge=np.array(edge)
np.save(O+'p09_cleanedge_raw.npy',edge)
print('n edge',len(edge),' kinds',np.bincount(edge[:,2].astype(int)))
for st in range(0,305,15):
    m=np.abs(edge[:,0]-st)<0.3
    print(st,edge[m][:,1:])
