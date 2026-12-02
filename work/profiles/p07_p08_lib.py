"""Shared helpers for tracing the held strip's sawn edge in photos 07 and 08 (own copy; no dependency on other agents' files)."""
import os, json, cv2, numpy as np
from scipy.interpolate import UnivariateSpline, LSQUnivariateSpline, CubicSpline
from scipy.ndimage import map_coordinates, gaussian_filter1d, gaussian_filter, median_filter
cv2.setNumThreads(1)
P='/home/user/fan-cad/photos/'; O='/home/user/fan-cad/work/profiles/'

# hand-seeded initial centre polylines (full-res px), read off 6x gridded crops; refined by code later
SEED={'07':[(684,722),(700,716),(740,708),(780,696),(820,680),(860,663),(900,647),(940,631),(980,622),(1020,622),(1060,626),(1080,632),(1096,636)],
      '08':[(694,718),(740,712),(780,706),(820,699),(860,689),(900,672),(940,654),(980,637),(1020,624),(1060,616),(1100,612),(1140,612),(1180,615),(1210,622),(1220,628)]}

def load(name):
    im=cv2.imread(P+name+'.png')
    lab=cv2.cvtColor(im.astype(np.float32)/255.0,cv2.COLOR_BGR2LAB)
    L=lab[...,0]; a=lab[...,1]; b=lab[...,2]
    return im,L,np.hypot(a,b),a,b

def seed_curve(name, step=0.5, ext=(0,0)):
    p=np.array(SEED[name],float)
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
    cs=CubicSpline(d,p,bc_type='natural')
    s=np.arange(-ext[0],d[-1]+ext[1]+1e-9,step)
    return cs(s), s

def resample(c, step=0.5):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]
    s=np.arange(0,d[-1]+1e-9,step)
    return np.c_[np.interp(s,d,c[:,0]),np.interp(s,d,c[:,1])], s

def tangents_normals(c, sm=10):
    t=np.gradient(c,axis=0)
    t=np.c_[gaussian_filter1d(t[:,0],sm,mode='nearest'),gaussian_filter1d(t[:,1],sm,mode='nearest')]
    t/=np.linalg.norm(t,axis=1)[:,None]
    n=np.c_[-t[:,1],t[:,0]]       # tangent rotated +90 deg (u->v). For a curve running left->right, n points DOWN on screen (+v)
    return t,n

def straighten(img, c, n, half=40, dn=0.25, order=3):
    offs=np.arange(-half,half+1e-9,dn)
    X=c[:,0][:,None]+offs[None,:]*n[:,0][:,None]
    Y=c[:,1][:,None]+offs[None,:]*n[:,1][:,None]
    return map_coordinates(img,[Y,X],order=order,mode='nearest'), offs

def robust_lsq_spline(x, y, knots, k=3, iters=10, huber=1.5, w0=None, asym=None):
    """IRLS least-squares spline with fixed interior knots. asym=(w_pos,w_neg) multiplies weights of positive/negative residuals."""
    ok=np.isfinite(y); x=x[ok]; y=y[ok]
    base=np.ones(len(x)) if w0 is None else w0[ok].copy()
    w=base.copy(); sig=1.0
    for it in range(iters):
        spl=LSQUnivariateSpline(x,y,knots,w=w,k=k)
        r=y-spl(x)
        sig=max(1.4826*np.median(np.abs(r-np.median(r))),0.1)
        w=base/np.sqrt(np.maximum(1.0,(np.abs(r)/(huber*sig))**2))
        if asym is not None: w=w*np.where(r>0,asym[0],asym[1])
    return spl, sig

def save_json(path, obj):
    tmp=path+'.tmp%d'%os.getpid()
    with open(tmp,'w') as f: json.dump(obj,f,indent=1)
    os.replace(tmp,path)
