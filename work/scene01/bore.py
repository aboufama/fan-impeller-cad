import cv2, numpy as np
from scipy import ndimage as ndi
from skimage import measure
from ell import *
from hubtrace import g
# bore: dark hole. sub-pixel contour at half level between hole and surround
u0,v0,u1,v1=462,566,502,606
c=g[v0:v1,u0:u1]
S=8
cb=cv2.resize(c,None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
print('min',c.min(),'surround',np.median(c))
lo=np.percentile(c,1); hi=np.median(c)
lev=(lo+hi)/2
cs=measure.find_contours(cv2.GaussianBlur(c,(0,0),0.6),lev)
cc=max(cs,key=len)[:,::-1]+[u0,v0]
print('level',lev,'contour pts',len(cc),'centroid',cc.mean(0),'bbox',cc.min(0),cc.max(0))
np.save('bore_contour.npy',cc)
# fit ellipse robustly to round part (exclude flat): iterative
p,sel,d,t=robust_fit(cc,thr=0.6,iters=6)
print('ellipse',p,'inliers',sel.sum(),len(cc),'rms',np.sqrt((d[sel]**2).mean()))
# flat: outliers inside ellipse (d<0)
flat=cc[(~sel)&(d<0)]
print('flat pts',len(flat))
if len(flat)>5:
    m=flat.mean(0); uu,ss,vt=np.linalg.svd(flat-m); dr=vt[0]
    print('flat line through',m,'dir',dr,'angle',np.degrees(np.arctan2(dr[1],dr[0])),'max depth of flat inside ellipse',-d[~sel].min())
np.save('bore_fit.npy',dict(p=p,sel=sel,d=d,pts=cc),allow_pickle=True)
big=cv2.cvtColor(np.clip(cv2.resize(g[v0:v1,u0:u1],None,fx=16,fy=16,interpolation=cv2.INTER_CUBIC),0,255).astype(np.uint8),cv2.COLOR_GRAY2BGR)
def T(q): return np.round(((q-[u0,v0]+0.5)*16-0.5)*16).astype(np.int32)
cv2.polylines(big,[T(cc)],True,(0,255,0),1,cv2.LINE_AA,shift=4)
cv2.polylines(big,[T(ellipse_points(p,np.radians(np.arange(0,360,2))))],True,(0,0,255),1,cv2.LINE_AA,shift=4)
cv2.imwrite('overlay_bore_16x.png',big)
print('L inside hole: min',c.min(),'5%',np.percentile(c,5))
im=cv2.imread('/home/user/fan-cad/photos/01.png')
m=np.zeros(g.shape,np.uint8); cv2.fillPoly(m,[np.round(cc).astype(np.int32)],1); m=cv2.erode(m,np.ones((3,3),np.uint8))
print('BGR mean inside bore',im[m>0].mean(0), 'n',int(m.sum()))
