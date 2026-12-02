import numpy as np, cv2
from scipy.optimize import least_squares
from lib import cubic
def ell_pts(e,t):
    cx,cy,a,b,th=e; c,s=np.cos(th),np.sin(th)
    x=a*np.cos(t); y=b*np.sin(t)
    return np.c_[cx+c*x-s*y, cy+s*x+c*y]
def ell_normal(e,t):
    cx,cy,a,b,th=e; c,s=np.cos(th),np.sin(th)
    nx=b*np.cos(t); ny=a*np.sin(t)       # outward normal in ellipse frame (unnormalised)
    n=np.c_[c*nx-s*ny, s*nx+c*ny]
    return n/np.hypot(n[:,0],n[:,1])[:,None]
def canon(e):
    cx,cy,a,b,th=e
    a,b=abs(a),abs(b)
    if b>a: a,b=b,a; th+=np.pi/2
    th=(th+np.pi/2)%np.pi-np.pi/2
    if th<=-np.pi/2+1e-12: th+=np.pi
    return np.array([cx,cy,a,b,th])
def ell_dist(e,P,iters=30):
    """signed geometric distance of points P (N,2) to ellipse e (positive outside), and foot parameter t"""
    cx,cy,a,b,th=e; c,s=np.cos(th),np.sin(th)
    d=P-[cx,cy]
    x=c*d[:,0]+s*d[:,1]; y=-s*d[:,0]+c*d[:,1]
    t=np.arctan2(a*y,b*x)
    for _ in range(iters):
        ct,st=np.cos(t),np.sin(t)
        ex,ey=a*ct,b*st
        dx,dy=x-ex,y-ey
        # minimise f = dx^2+dy^2 ; f' = 2*(dx*a*st - dy*b*ct)
        g=dx*a*st-dy*b*ct
        h=(a*st)**2+(b*ct)**2+dx*a*ct+dy*b*st
        t=t-g/np.where(np.abs(h)>1e-9,h,1e-9)
    ct,st=np.cos(t),np.sin(t)
    dx,dy=x-a*ct,y-b*st
    dist=np.hypot(dx,dy)
    inside=(x/a)**2+(y/b)**2<1
    return np.where(inside,-dist,dist),t
def fit_direct(P):
    (cx,cy),(MA,ma),ang=cv2.fitEllipseDirect(P.astype(np.float32).reshape(-1,1,2))
    return canon(np.array([cx,cy,MA/2,ma/2,np.deg2rad(ang)]))
def fit_geom(P,e0=None,fix_ratio_theta=None,w=None,loss='soft_l1',f_scale=0.7):
    """geometric LSQ ellipse fit. fix_ratio_theta=(ratio b/a, theta) -> 3-parameter fit (cx,cy,a)."""
    if e0 is None: e0=fit_direct(P)
    if fix_ratio_theta is None:
        def res(p):
            d,_=ell_dist(p,P); return d if w is None else d*w
        r=least_squares(res,e0,loss=loss,f_scale=f_scale)
        e=canon(r.x)
    else:
        q,th=fix_ratio_theta
        def res(p):
            d,_=ell_dist([p[0],p[1],p[2],p[2]*q,th],P); return d if w is None else d*w
        r=least_squares(res,[e0[0],e0[1],e0[2]],loss=loss,f_scale=f_scale)
        e=canon(np.array([r.x[0],r.x[1],r.x[2],r.x[2]*q,th]))
    d,t=ell_dist(e,P)
    return e,d,t
def ransac_fit(P,e0=None,thr=1.0,iters=300,seed=0,fix_ratio_theta=None):
    rng=np.random.default_rng(seed)
    best=None; bestn=-1
    N=len(P)
    if e0 is not None:
        d,_=ell_dist(e0,P); inl=np.abs(d)<thr*2
        if inl.sum()>=6: best=inl; bestn=inl.sum()
    for _ in range(iters):
        idx=rng.choice(N,8 if fix_ratio_theta is None else 4,replace=False)
        try:
            if fix_ratio_theta is None: e=fit_direct(P[idx])
            else: e,_,_=fit_geom(P[idx],e0,fix_ratio_theta,loss='linear')
        except Exception: continue
        if not np.all(np.isfinite(e)) or e[2]>5000: continue
        d,_=ell_dist(e,P)
        inl=np.abs(d)<thr
        if inl.sum()>bestn: bestn=inl.sum(); best=inl
    e,d,t=fit_geom(P[best],e0,fix_ratio_theta)
    d,t=ell_dist(e,P); inl=np.abs(d)<thr
    e,_,_=fit_geom(P[inl],e,fix_ratio_theta)
    d,t=ell_dist(e,P); inl=np.abs(d)<thr
    return e,inl,d,t
def coverage_deg(t,binw=5):
    """angular coverage: number of occupied bins of the ellipse parameter"""
    b=np.unique(((np.rad2deg(t)%360)//binw).astype(int))
    return len(b)*binw
def to_json(e):
    e=canon(e)
    return dict(cx=round(float(e[0]),2),cy=round(float(e[1]),2),a=round(float(e[2]),2),b=round(float(e[3]),2),theta_deg=round(float(np.rad2deg(e[4])),2))
def trace(G,e0,tdeg,win=(-5,5),polarity=+1,mode='step',step=0.25,min_con=0.5):
    """sample image G along normals of ellipse e0 at parameters tdeg (deg). offsets in px along the outward normal in win.
    mode 'step': locate extremum of dG/dn (polarity +1: brighter outside; -1: darker outside).
    mode 'valley': locate intensity minimum (dark line); 'ridge': maximum.
    returns points (N,2), strength, offsets, valid mask"""
    t=np.deg2rad(np.asarray(tdeg,float))
    P0=ell_pts(e0,t); N=ell_normal(e0,t)
    s=np.arange(win[0],win[1]+1e-9,step)
    U=P0[:,0][:,None]+N[:,0][:,None]*s[None,:]; V=P0[:,1][:,None]+N[:,1][:,None]*s[None,:]
    S=cubic(G,U,V)
    if mode=='step':
        D=np.gradient(S,step,axis=1)*polarity
    elif mode=='valley':
        D=-(S-S.mean(axis=1,keepdims=True))
    else:
        D=(S-S.mean(axis=1,keepdims=True))
    k=np.argmax(D[:,1:-1],axis=1)+1
    i=np.arange(len(t))
    y0,y1,y2=D[i,k-1],D[i,k],D[i,k+1]
    den=y0-2*y1+y2
    off=np.where(np.abs(den)>1e-9,0.5*(y0-y2)/den,0); off=np.clip(off,-1,1)
    o=s[k]+off*step
    valid=(k>1)&(k<len(s)-2)&(y1>min_con)
    return P0+N*o[:,None],y1,o,valid,S
