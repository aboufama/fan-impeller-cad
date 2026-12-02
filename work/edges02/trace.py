"""Guided sub-pixel tracing: seed polyline -> 1 px resampling -> DP (Viterbi) snap to gradient maximum (or valley/ridge) along normals -> sub-pixel refinement."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from lib import *
from scipy import ndimage as ndi
from scipy.ndimage import map_coordinates
from scipy.interpolate import splprep, splev
_img=load(); _L,_a,_b=Lchan(_img)
_Ls={}
def Lsm(s):
    if s not in _Ls: _Ls[s]=ndi.gaussian_filter(_L,s) if s>0 else _L
    return _Ls[s]
def samp(I,p,order=3):
    p=np.asarray(p,float).reshape(-1,2)
    return map_coordinates(I,[p[:,1],p[:,0]],order=order,mode='nearest')
def resample(pts,spacing=1.0,smooth=False):
    pts=np.asarray(pts,float)
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(pts,axis=0).T))]
    n=max(2,int(round(d[-1]/spacing))+1)
    t=np.linspace(0,d[-1],n)
    if smooth and len(pts)>=4:
        tck,_=splprep([pts[:,0],pts[:,1]],u=d,s=0,k=min(3,len(pts)-1))
        x,y=splev(t,tck); return np.stack([x,y],1)
    return np.stack([np.interp(t,d,pts[:,0]),np.interp(t,d,pts[:,1])],1)
def normals(p,k=3):
    p=np.asarray(p,float); n=len(p)
    i0=np.clip(np.arange(n)-k,0,n-1); i1=np.clip(np.arange(n)+k,0,n-1)
    t=p[i1]-p[i0]; t/=np.maximum(np.hypot(t[:,0],t[:,1]),1e-9)[:,None]
    return np.stack([-t[:,1],t[:,0]],1)     # 'right-hand side' of travel direction on screen (v down): rotate tangent by +90 deg (clockwise on screen)
def snap(seed,mode='edge',polarity=0,win=3.0,sigma=1.0,lam=2.0,step=0.25,smooth_seed=True,iters=2,spacing=1.0):
    """mode 'edge': maximise polarity * dL/dn (polarity +1: L increases toward the normal (=right of travel), -1: decreases, 0: |dL/dn|).
       mode 'valley' / 'ridge': dark / bright thin line centre (extremum of smoothed L with strong second derivative).
       returns dict(points, strength, contrast, offset)"""
    I=Lsm(sigma)
    p=resample(seed,spacing,smooth_seed)
    for it in range(iters):
        nrm=normals(p)
        s=np.arange(-win,win+1e-6,step)
        prof=np.stack([samp(I,p+ss*nrm) for ss in s],1)   # n x m
        if mode=='edge':
            g=np.gradient(prof,step,axis=1)
            score=g*polarity if polarity!=0 else np.abs(g)
        elif mode=='valley':
            d2=np.gradient(np.gradient(prof,step,axis=1),step,axis=1); score=d2-0.0*prof
            score=np.where(d2>0,d2,0)- (prof-prof.mean(1,keepdims=True))*0.3
        elif mode=='ridge':
            d2=np.gradient(np.gradient(prof,step,axis=1),step,axis=1)
            score=np.where(d2<0,-d2,0)+ (prof-prof.mean(1,keepdims=True))*0.3
        n,m=score.shape
        # Viterbi with quadratic smoothness
        cost=np.zeros((n,m)); back=np.zeros((n,m),int)
        cost[0]=score[0]
        ds=(s[None,:]-s[:,None])**2
        for i in range(1,n):
            tot=cost[i-1][:,None]-lam*ds
            back[i]=np.argmax(tot,0); cost[i]=tot[back[i],np.arange(m)]+score[i]
        j=np.zeros(n,int); j[-1]=np.argmax(cost[-1])
        for i in range(n-1,0,-1): j[i-1]=back[i,j[i]]
        # sub-sample refinement by parabola
        off=s[j].copy()
        jj=np.clip(j,1,m-2); a=score[np.arange(n),jj-1]; b_=score[np.arange(n),jj]; c=score[np.arange(n),jj+1]
        den=a-2*b_+c; d=np.where(np.abs(den)>1e-9,0.5*(a-c)/den,0); d=np.clip(d,-1,1)*step
        ok=(j>0)&(j<m-1); off=np.where(ok,off+d,off)
        q=p+off[:,None]*nrm
        strength=score[np.arange(n),j]
        hit_edge=(j==0)|(j==m-1)
        p_prev=p; p=q
        win=max(1.5,win*0.5)
    nrm=normals(p)
    Lr=samp(Lsm(0.7),p+2.5*nrm); Ll=samp(Lsm(0.7),p-2.5*nrm); Lc=samp(Lsm(0.7),p)
    if mode=='edge': contrast=Lr-Ll
    else: contrast=Lc-0.5*(Lr+Ll)
    # roughness: deviation from a smoothed version (proxy for localisation noise)
    from scipy.ndimage import uniform_filter1d
    k=min(9,max(3,(len(p)//2)*2-1))
    ps=np.stack([uniform_filter1d(p[:,0],k,mode='nearest'),uniform_filter1d(p[:,1],k,mode='nearest')],1)
    rough=float(np.sqrt(np.mean(np.sum((p-ps)**2,1))))
    return dict(points=p,normals=nrm,strength=strength,contrast=contrast,roughness=rough,hit_window_edge=hit_edge)
def ellipse_pts(e,t0,t1,n=200):
    """points along ellipse e between two screen points t0,t1 (param found by nearest angle), going the short way"""
    th=np.deg2rad(e['theta_deg']); c,s=np.cos(th),np.sin(th)
    def par(pt):
        x=pt[0]-e['cx']; y=pt[1]-e['cy']; xr=x*c+y*s; yr=-x*s+y*c
        return np.arctan2(yr/e['b'],xr/e['a'])
    a0,a1=par(t0),par(t1)
    d=(a1-a0+np.pi)%(2*np.pi)-np.pi
    t=a0+np.linspace(0,1,n)*d
    x=e['a']*np.cos(t); y=e['b']*np.sin(t)
    return np.stack([e['cx']+x*c-y*s,e['cy']+x*s+y*c],1)
