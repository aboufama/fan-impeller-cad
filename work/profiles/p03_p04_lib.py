"""Shared helpers for tracing the held strip's sawn edge in photos 03 and 04."""
import cv2, numpy as np
from scipy.interpolate import UnivariateSpline, splprep, splev
from scipy.ndimage import map_coordinates, gaussian_filter1d, median_filter, uniform_filter1d
P='/home/user/fan-cad/photos/'; O='/home/user/fan-cad/work/profiles/'

def load(name):
    im=cv2.imread(P+name+'.png')
    lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
    L=lab[...,0]*100/255; a=lab[...,1]-128; b=lab[...,2]-128
    C=np.hypot(a,b)
    return im,L,C,a,b

def initial_centerline(C, L, roi, c_thr, seed, n_knots=6, l_min=None):
    """low-chroma connected component containing seed -> PCA-axis column midpoints -> smooth curve.
    returns points (N,2) in full-res (u,v), ordered along PCA axis."""
    x0,y0,x1,y1=roi
    m=(C[y0:y1,x0:x1]<c_thr)
    if l_min is not None: m&=(L[y0:y1,x0:x1]>l_min)
    m=m.astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    n,lab,st,cen=cv2.connectedComponentsWithStats(m,connectivity=8)
    sl=lab[seed[1]-y0,seed[0]-x0]
    assert sl>0,'seed not on mask'
    mm=(lab==sl)
    ys,xs=np.nonzero(mm)
    pts=np.c_[xs+x0,ys+y0].astype(float)
    mu=pts.mean(0); u,s,vt=np.linalg.svd(pts-mu,full_matrices=False)
    ax=vt[0]; 
    if ax[0]<0: ax=-ax
    nr=np.array([-ax[1],ax[0]])
    t=(pts-mu)@ax; n=(pts-mu)@nr
    tb=np.arange(np.floor(t.min()),np.ceil(t.max())+1,1.0)
    mid=[];tt=[]
    for ti in tb:
        sel=np.abs(t-ti)<1.0
        if sel.sum()<3: continue
        mid.append(np.median(n[sel])); tt.append(ti)
    tt=np.array(tt); mid=np.array(mid)
    spl=UnivariateSpline(tt,mid,k=3,s=len(tt)*1.0)
    ts=np.arange(tt.min(),tt.max()+0.01,0.5)
    c=mu+np.outer(ts,ax)+np.outer(spl(ts),nr)
    return c, mm, (x0,y0)

def resample_arclen(c, step=0.5):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]
    s=np.arange(0,d[-1]+1e-9,step)
    return np.c_[np.interp(s,d,c[:,0]),np.interp(s,d,c[:,1])], s

def tangents_normals(c, sm=8):
    # smooth tangents
    t=np.gradient(c,axis=0)
    t=np.c_[gaussian_filter1d(t[:,0],sm,mode='nearest'),gaussian_filter1d(t[:,1],sm,mode='nearest')]
    t/=np.linalg.norm(t,axis=1)[:,None]
    n=np.c_[-t[:,1],t[:,0]]   # tangent rotated +90deg (u->v): points to the right of travel direction on screen (clockwise)
    return t,n

def straighten(img, c, n, half=20, dn=0.25, order=3):
    offs=np.arange(-half,half+1e-9,dn)
    X=c[:,0][:,None]+offs[None,:]*n[:,0][:,None]
    Y=c[:,1][:,None]+offs[None,:]*n[:,1][:,None]
    out=map_coordinates(img,[Y,X],order=order,mode='nearest')
    return out, offs

def extend_curve(c, n_before, n_after, step=0.5, fitlen=30):
    """linearly extrapolate both ends of the polyline."""
    a=c[:fitlen]; b=c[-fitlen:]
    da=a[0]-a[-1]; da/=np.linalg.norm(da)
    db=b[-1]-b[0]; db/=np.linalg.norm(db)
    pre=c[0]+np.outer(np.arange(n_before,0,-1)*step,da)
    post=c[-1]+np.outer(np.arange(1,n_after+1)*step,db)
    return np.vstack([pre,c,post])

def robust_spline(x, y, s_factor=1.0, k=3, iters=6, huber=1.0, w0=None, asym=None):
    """IRLS smoothing spline. asym=(w_pos,w_neg): extra weights for positive/negative residuals (quantile-like)."""
    ok=np.isfinite(y); x=x[ok]; y=y[ok]
    w=np.ones(len(x)) if w0 is None else w0[ok].copy()
    base=w.copy()
    for it in range(iters):
        spl=UnivariateSpline(x,y,w=w,k=k,s=s_factor*len(x))
        r=y-spl(x)
        sig=1.4826*np.median(np.abs(r-np.median(r)))+1e-6
        z=np.abs(r)/(huber*max(sig,0.15))
        w=base/np.maximum(1.0,z)      # sqrt-ish Huber weights (UnivariateSpline squares w)
        if asym is not None:
            w=w*np.where(r>0,asym[0],asym[1])
    return spl

def cross(profile, offs, level, i_from, direction):
    """first crossing of 'level' starting at index i_from moving in 'direction' (+1/-1); sub-sample offset or nan."""
    i=i_from
    while 0<=i+direction<len(profile):
        a=profile[i]; b=profile[i+direction]
        if (a-level)*(b-level)<=0 and a!=b:
            f=(level-a)/(b-a)
            return offs[i]+f*direction*(offs[1]-offs[0])
        i+=direction
    return np.nan

def normalise(center, n_out=50):
    """center: Nx2 px ordered free end -> fingers. Returns dict with normalised camber (convex side of dominant camber -> +y)."""
    p0=center[0]; p1=center[-1]
    ch=p1-p0; Lc=np.linalg.norm(ch); ex=ch/Lc; ey=np.array([-ex[1],ex[0]])
    x=(center-p0)@ex/Lc; y=(center-p0)@ey/Lc
    # dominant camber sign = sign of the signed area (mean y)
    flip = 1.0 if np.trapezoid(y,x)>=0 else -1.0
    y=y*flip
    xs=np.linspace(0,1,n_out)
    # monotone in x? interpolate along arclength param instead
    d=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]
    # resample at uniform x (x is monotone for these shallow curves)
    assert np.all(np.diff(x)>0), 'x not monotone'
    ys=np.interp(xs,x,y)
    # smooth derivative analysis with a spline on (x,y)
    spl=UnivariateSpline(x,y,k=5,s=len(x)*(0.15/Lc)**2)   # ~0.15 px noise level
    xx=np.linspace(0,1,401)
    yy=spl(xx); d1=spl.derivative(1)(xx); d2=spl.derivative(2)(xx)
    kappa=d2/(1+d1**2)**1.5
    imax=np.argmax(yy); imin=np.argmin(yy)
    return dict(chord_px=float(Lc), ex=ex, ey=ey*flip, flip=flip, x=x, y=y, xs=xs, ys=ys, xx=xx, yy=yy, d1=d1, d2=d2, kappa=kappa,
                max_camber=float(yy[imax]), x_max_camber=float(xx[imax]), min_camber=float(yy[imin]), x_min_camber=float(xx[imin]),
                arc_len_px=float(d[-1]*Lc))

def dp_ridge(score, max_step=1, smooth_pen=0.0):
    """score: (ns, noffs) larger = better. Returns the offset index path maximising the sum with |step|<=max_step per row."""
    ns,no=score.shape
    acc=np.full((ns,no),-1e18); bk=np.zeros((ns,no),int)
    acc[0]=score[0]
    for i in range(1,ns):
        best=np.full(no,-1e18); arg=np.zeros(no,int)
        for dstep in range(-max_step,max_step+1):
            sh=np.full(no,-1e18)
            if dstep>=0: sh[dstep:]=acc[i-1][:no-dstep]
            else: sh[:dstep]=acc[i-1][-dstep:]
            sh=sh-smooth_pen*abs(dstep)
            m=sh>best; best[m]=sh[m]; arg[m]=(np.arange(no)-dstep)[m]
        acc[i]=best+score[i]; bk[i]=arg
    path=np.zeros(ns,int); path[-1]=np.argmax(acc[-1])
    for i in range(ns-1,0,-1): path[i-1]=bk[i][path[i]]
    return path

from scipy.interpolate import LSQUnivariateSpline
def robust_lsq_spline(x, y, knots, k=3, iters=8, huber=1.5, w0=None):
    """IRLS cubic least-squares spline with fixed interior knots (controls stiffness explicitly)."""
    ok=np.isfinite(y); x=x[ok]; y=y[ok]
    base=np.ones(len(x)) if w0 is None else w0[ok].copy()
    w=base.copy()
    for it in range(iters):
        spl=LSQUnivariateSpline(x,y,knots,w=w,k=k)
        r=y-spl(x)
        sig=max(1.4826*np.median(np.abs(r-np.median(r))),0.1)
        w=base/np.sqrt(np.maximum(1.0,(np.abs(r)/(huber*sig))**2))
    return spl, sig
