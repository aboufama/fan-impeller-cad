from lib import *
from scipy import ndimage as ndi
_cache={}
def Ls(sig):
    if sig not in _cache:
        img,lab=load(); _cache[sig]=ndi.gaussian_filter(lab[...,0].astype(np.float64),sig)
    return _cache[sig]
def resample(P,step=1.0):
    P=np.asarray(P,float)
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
    keep=np.r_[True,np.diff(d)>1e-6]; P=P[keep]; d=d[keep]
    n=max(2,int(round(d[-1]/step))+1)
    s=np.linspace(0,d[-1],n)
    return np.stack([np.interp(s,d,P[:,0]),np.interp(s,d,P[:,1])],1)
def normals(P,k=3):
    n=len(P); i0=np.clip(np.arange(n)-k,0,n-1); i1=np.clip(np.arange(n)+k,0,n-1)
    T=P[i1]-P[i0]; T/=np.hypot(T[:,0],T[:,1])[:,None]+1e-12
    return np.stack([-T[:,1],T[:,0]],1)     # left-hand normal on screen?  n = rot(t, +90deg) in (u,v): points to the RIGHT of travel when v is down
def smooth_along(x,sig):
    return ndi.gaussian_filter1d(ndi.median_filter(x,size=min(7,len(x)|1),mode='nearest'),sig,mode='nearest')
def snap(seed,mode='step',sig=1.0,w=2.5,pol=None,smooth=3.0,iters=2,step=1.0):
    """mode: step (pol=+1: L increases along +n (right of travel), -1 decreases, None abs), valley, ridge.
    returns dict(P, off_raw_sigma, contrast, strength)"""
    I=Ls(sig); P=resample(seed,step)
    ds=np.arange(-w-1.0,w+1.0001,0.1)
    for it in range(iters):
        N=normals(P)
        X=P[:,None,0]+ds[None,:]*N[:,None,0]; Y=P[:,None,1]+ds[None,:]*N[:,None,1]
        prof=ndi.map_coordinates(I,[Y,X],order=3,mode='nearest')
        prof=ndi.uniform_filter1d(prof,3,axis=0,mode='nearest')
        if mode=='step':
            g=np.gradient(prof,ds,axis=1)
            sc=g if pol==1 else (-g if pol==-1 else np.abs(g))
        elif mode=='valley':
            sc=np.gradient(np.gradient(prof,ds,axis=1),ds,axis=1)   # second derivative >0 at valley
        else:
            sc=-np.gradient(np.gradient(prof,ds,axis=1),ds,axis=1)
        sel=np.abs(ds)<=w+1e-9
        scs=sc[:,sel]; dss=ds[sel]
        k=np.argmax(scs,axis=1); k=np.clip(k,1,scs.shape[1]-2)
        a=scs[np.arange(len(P)),k-1]; b=scs[np.arange(len(P)),k]; c=scs[np.arange(len(P)),k+1]
        den=a+c-2*b; sub=np.where(np.abs(den)>1e-12,0.5*(a-c)/den,0); sub=np.clip(sub,-1,1)
        off=dss[k]+sub*0.1
        offs=smooth_along(off,smooth) if len(off)>5 else off
        res=off-offs
        P_new=P+offs[:,None]*N
        strength=b
        Praw=P+off[:,None]*N
        P=resample(P_new,step) if it<iters-1 else P_new
    sigma=float(1.4826*np.median(np.abs(res-np.median(res)))) if len(res)>3 else 0.5
    # contrast across the final line
    N=normals(P)
    def samp(d):
        return ndi.map_coordinates(Ls(0.7),[P[:,1]+d*N[:,1],P[:,0]+d*N[:,0]],order=1,mode='nearest')
    if mode=='step':
        contrast=samp(2.0)-samp(-2.0)
    else:
        contrast=0.5*(samp(2.5)+samp(-2.5))-samp(0)
    return dict(P=P,Praw=Praw,sigma=sigma,contrast=contrast,strength=strength,res=res,side_right_minus_left=(samp(2.5)-samp(-2.5)))
def ellipse_pts(e,t):
    th=np.deg2rad(e['theta_deg']); ct,st=np.cos(th),np.sin(th)
    x=e['a']*np.cos(t); y=e['b']*np.sin(t)
    return np.stack([e['cx']+x*ct-y*st, e['cy']+x*st+y*ct],1)
def ellipse_arc(e,p0,p1,short=True,n=2000):
    t=np.linspace(0,2*np.pi,n,endpoint=False); E=ellipse_pts(e,t)
    i0=np.argmin(np.hypot(*(E-np.array(p0)).T)); i1=np.argmin(np.hypot(*(E-np.array(p1)).T))
    a=np.arange(i0,i1+1) if i1>=i0 else np.r_[np.arange(i0,n),np.arange(0,i1+1)]
    b=(np.arange(i1,i0+1) if i0>=i1 else np.r_[np.arange(i1,n),np.arange(0,i0+1)])[::-1]
    idx=a if (len(a)<=len(b))==short else b
    return E[idx]
