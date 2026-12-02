import numpy as np, cv2
from scipy import ndimage as ndi, optimize as opt

def fit_ellipse_direct(x,y):
    # Halir-Flusser numerically stable direct least squares ellipse fit
    mx,my=x.mean(),y.mean(); s=max(x.std(),y.std())
    xn=(x-mx)/s; yn=(y-my)/s
    D1=np.c_[xn**2,xn*yn,yn**2]; D2=np.c_[xn,yn,np.ones_like(xn)]
    S1=D1.T@D1; S2=D1.T@D2; S3=D2.T@D2
    T=-np.linalg.solve(S3,S2.T)
    M=S1+S2@T
    M=np.array([M[2]/2,-M[1],M[0]/2])
    w,v=np.linalg.eig(M)
    v=np.real(v)
    cond=4*v[0]*v[2]-v[1]**2
    a1=v[:,cond>0][:,0]
    A=np.concatenate([a1,T@a1])
    return conic_to_params(A,mx,my,s)

def conic_to_params(A,mx,my,s):
    a,b,c,d,e,f=A
    # conic in normalised coords: a x^2 + b xy + c y^2 + d x + e y + f = 0
    M0=np.array([[a,b/2],[b/2,c]])
    ctr=np.linalg.solve(2*M0,-np.array([d,e]))
    val=f+0.5*(d*ctr[0]+e*ctr[1])
    w,v=np.linalg.eigh(M0/(-val))
    ax=1/np.sqrt(w)   # semi-axes; w ascending -> ax descending
    amaj,bmin=ax[0],ax[1]
    vec=v[:,0]
    th=np.degrees(np.arctan2(vec[1],vec[0]))
    th=(th+90)%180-90
    if th<=-90: th+=180
    return np.array([ctr[0]*s+mx,ctr[1]*s+my,amaj*s,bmin*s,th])

def ellipse_points(p,t):
    cx,cy,a,b,th=p; th=np.radians(th)
    ct,st=np.cos(th),np.sin(th)
    x=a*np.cos(t); y=b*np.sin(t)
    return np.c_[cx+x*ct-y*st, cy+x*st+y*ct]

def ellipse_normals(p,t):
    cx,cy,a,b,th=p; th=np.radians(th)
    ct,st=np.cos(th),np.sin(th)
    nx=b*np.cos(t); ny=a*np.sin(t)
    n=np.c_[nx*ct-ny*st, nx*st+ny*ct]
    return n/np.linalg.norm(n,axis=1,keepdims=True)

def dist_to_ellipse(p,pts):
    # signed geometric distance (positive outside) via numeric closest point
    cx,cy,a,b,th=p; th=np.radians(th)
    ct,st=np.cos(th),np.sin(th)
    X=(pts[:,0]-cx)*ct+(pts[:,1]-cy)*st
    Y=-(pts[:,0]-cx)*st+(pts[:,1]-cy)*ct
    t=np.arctan2(Y*a,X*b)
    for _ in range(30):
        ex=a*np.cos(t); ey=b*np.sin(t)
        dx=-a*np.sin(t); dy=b*np.cos(t)
        ddx=-ex; ddy=-ey
        g=(ex-X)*dx+(ey-Y)*dy
        h=dx*dx+dy*dy+(ex-X)*ddx+(ey-Y)*ddy
        t=t-g/np.where(np.abs(h)<1e-9,1e-9,h)
    ex=a*np.cos(t); ey=b*np.sin(t)
    d=np.hypot(X-ex,Y-ey)
    sgn=np.sign((X/a)**2+(Y/b)**2-1)
    return d*sgn, t

def fit_ellipse_geometric(pts,p0=None,w=None):
    if p0 is None: p0=fit_ellipse_direct(pts[:,0],pts[:,1])
    if w is None: w=np.ones(len(pts))
    def res(q): 
        d,_=dist_to_ellipse(q,pts); return d*np.sqrt(w)
    r=opt.least_squares(res,p0,method='lm')
    p=r.x.copy()
    if p[3]>p[2]: p[2],p[3]=p[3],p[2]; p[4]+=90
    p[4]=(p[4]+90)%180-90
    if p[4]<=-90: p[4]+=180
    return p

def robust_fit(pts,p0=None,thr=1.5,iters=4):
    sel=np.ones(len(pts),bool); p=p0
    for i in range(iters):
        try:
            p=fit_ellipse_geometric(pts[sel],p0=None if p is None else p)
        except Exception as ex:
            p=fit_ellipse_geometric(pts[sel],p0=p0)
        d,_=dist_to_ellipse(p,pts)
        s=max(1.4826*np.median(np.abs(d[sel])),0.15)
        sel=np.abs(d)<max(min(thr,3*s),0.4)
    d,t=dist_to_ellipse(p,pts)
    return p,sel,d,t

def arc_coverage(t,sel,binw=5):
    tt=np.degrees(t[sel])%360
    h=np.histogram(tt,bins=np.arange(0,360+binw,binw))[0]
    return float((h>0).sum()*binw)
