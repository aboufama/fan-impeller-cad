# Independent hub ellipse re-fit: polar unwrap about a common centre, dynamic-programming edge paths,
# sub-pixel refinement, direct (Halir-Flusser) + robust geometric ellipse fit.
from verify_common import *
from scipy import ndimage as ndi
from scipy.optimize import least_squares
C0=np.array([481.0,589.0]); K=0.90
DPHI=0.5; DR=0.25
phis_deg=np.arange(0,360,DPHI); phis=np.radians(phis_deg); rs=np.arange(0,150,DR)
gray=cv2.cvtColor(IM,cv2.COLOR_BGR2GRAY).astype(np.float64)
srgb=IM[...,::-1].astype(np.float64)/255.0
lin=np.where(srgb<=0.04045,srgb/12.92,((srgb+0.055)/1.055)**2.4)
lum=(0.2126*lin[...,0]+0.7152*lin[...,1]+0.0722*lin[...,2])
def polar(img):
    U=C0[0]+rs[None,:]*np.cos(phis)[:,None]; V=C0[1]+K*rs[None,:]*np.sin(phis)[:,None]
    return ndi.map_coordinates(img,[V,U],order=3,mode='nearest')
POL=polar(gray)
def response(mode,sig_r=1.0,sig_phi=1.0):
    p=ndi.gaussian_filter1d(POL,sig_phi/DPHI,axis=0,mode='wrap')
    if mode in('grad+','grad-'):
        g=ndi.gaussian_filter1d(p,sig_r/DR,axis=1,order=1)/DR
        return g if mode=='grad+' else -g
    if mode=='dark':
        return ndi.gaussian_filter1d(p,2.5/DR,axis=1)-ndi.gaussian_filter1d(p,0.6/DR,axis=1)
    if mode=='bright':
        return ndi.gaussian_filter1d(p,0.6/DR,axis=1)-ndi.gaussian_filter1d(p,2.5/DR,axis=1)
def dp_path(resp,phi_range,r_lo,r_hi,lam=1.5,maxjump=3):
    """resp (n_phi,n_r); phi_range (deg0,deg1) possibly wrapping; returns phi_deg, r (sub-sample), strength"""
    a,b=phi_range
    cols=np.arange(int(a/DPHI),int(b/DPHI)+1)%len(phis)
    j0=int(r_lo/DR); j1=int(r_hi/DR)
    R=resp[cols][:,j0:j1+1]; n,m=R.shape
    cost=np.full((n,m),-1e18); back=np.zeros((n,m),int); cost[0]=R[0]
    for i in range(1,n):
        best=np.full(m,-1e18); arg=np.zeros(m,int)
        for dj in range(-maxjump,maxjump+1):
            sh=np.full(m,-1e18)
            if dj>=0: sh[dj:]=cost[i-1][:m-dj] if dj>0 else cost[i-1]
            else: sh[:m+dj]=cost[i-1][-dj:]
            sh=sh-lam*abs(dj)
            upd=sh>best; best[upd]=sh[upd]; arg[upd]=dj
        cost[i]=best+R[i]; back[i]=arg
    j=int(np.argmax(cost[-1])); path=np.zeros(n,int)
    for i in range(n-1,-1,-1):
        path[i]=j; j=j-back[i][j] if i>0 else j
    # sub-sample refinement
    rr=np.zeros(n); st=np.zeros(n); edge=np.zeros(n,bool)
    for i in range(n):
        k=path[i]
        if 0<k<m-1:
            y0,y1,y2=R[i,k-1],R[i,k],R[i,k+1]; den=y0-2*y1+y2
            sub=0.5*(y0-y2)/den if den<0 else 0.0
            sub=np.clip(sub,-1,1)
        else: sub=0.0; edge[i]=True
        rr[i]=(j0+k+sub)*DR; st[i]=R[i,k]
    return phis_deg[cols],rr,st,edge
def to_uv(phi_deg,r):
    p=np.radians(phi_deg); return np.c_[C0[0]+r*np.cos(p),C0[1]+K*r*np.sin(p)]
# ---------- ellipse fitting
def fit_direct(P):
    x=P[:,0]-P[:,0].mean(); y=P[:,1]-P[:,1].mean()
    D1=np.c_[x*x,x*y,y*y]; D2=np.c_[x,y,np.ones_like(x)]
    S1=D1.T@D1; S2=D1.T@D2; S3=D2.T@D2
    T=-np.linalg.solve(S3,S2.T); M=S1+S2@T
    M=np.array([M[2]/2,-M[1],M[0]/2])
    w,v=np.linalg.eig(M); v=np.real(v)
    cond=4*v[0]*v[2]-v[1]**2
    a1=v[:,cond>0][:,0]; A=np.r_[a1,T@a1]
    return conic_to_params(A,P[:,0].mean(),P[:,1].mean())
def conic_to_params(A,mx,my):
    a,b,c,d,e,f=A
    M=np.array([[a,b/2],[b/2,c]]); ctr=np.linalg.solve(-2*M,[d,e])
    f0=f+0.5*(d*ctr[0]+e*ctr[1])
    w,v=np.linalg.eigh(M/(-f0))
    ax=1/np.sqrt(w)           # w ascending -> ax descending
    th=np.degrees(np.arctan2(v[1,0],v[0,0]))
    th=(th+90)%180-90
    if th<=-90: th+=180
    return np.array([ctr[0]+mx,ctr[1]+my,ax[0],ax[1],th])
def ell_dist(p,P,nit=8):
    """approx signed geometric distance of points to ellipse (positive outside)"""
    cx,cy,a,b,th=p; t=np.radians(th); c,s=np.cos(t),np.sin(t)
    x=(P[:,0]-cx)*c+(P[:,1]-cy)*s; y=-(P[:,0]-cx)*s+(P[:,1]-cy)*c
    ang=np.arctan2(y/b,x/a)
    for _ in range(nit):      # Newton on closest-point parameter
        ex=a*np.cos(ang); ey=b*np.sin(ang)
        dx=x-ex; dy=y-ey
        f=-a*np.sin(ang)*dx+b*np.cos(ang)*dy
        fp=-a*np.cos(ang)*dx-b*np.sin(ang)*dy-(a*np.sin(ang))**2-(b*np.cos(ang))**2
        ang=ang-f/fp
    ex=a*np.cos(ang); ey=b*np.sin(ang)
    d=np.hypot(x-ex,y-ey); sign=np.sign((x/a)**2+(y/b)**2-1)
    return d*sign,np.degrees(ang)%360
def fit_robust(P,p0=None,fscale=0.6,fix_shape=None):
    if p0 is None: p0=fit_direct(P)
    if fix_shape is None:
        f=lambda p:ell_dist(p,P)[0]
        r=least_squares(f,p0,loss='soft_l1',f_scale=fscale)
        p=r.x
    else:
        ratio,th=fix_shape
        f=lambda q:ell_dist([q[0],q[1],q[2],q[2]*ratio,th],P)[0]
        r=least_squares(f,[p0[0],p0[1],p0[2]],loss='soft_l1',f_scale=fscale); q=r.x; p=np.array([q[0],q[1],q[2],q[2]*ratio,th])
    if p[3]>p[2]: p=np.array([p[0],p[1],p[3],p[2],p[4]+90])
    p[4]=(p[4]+90)%180-90
    d,_=ell_dist(p,P); inl=np.abs(d)<2.5*max(fscale,1.4826*np.median(np.abs(d)))
    # covariance (inliers)
    try:
        J=r.jac; s2=np.sum(d[inl]**2)/max(inl.sum()-len(r.x),1); cov=np.linalg.inv(J.T@J)*s2; sd=np.sqrt(np.diag(cov))
    except Exception: sd=np.full(len(r.x),np.nan)
    return p,d,inl,sd
if __name__=='__main__':
    out={}
    def run(name,specs,fix_shape=None,min_st=None):
        Ps=[];info=[]
        for mode,prange,rlo,rhi,kw in specs:
            resp=response(mode,**kw.get('resp',{}))
            ph,r,st,edge=dp_path(resp,prange,rlo,rhi,lam=kw.get('lam',1.5))
            thr=kw.get('min_st',0.0)
            keep=(~edge)&(st>thr)
            Ps.append(to_uv(ph[keep],r[keep])); info.append((mode,prange,int(keep.sum()),len(ph)))
        P=np.vstack(Ps)
        p,d,inl,sd=fit_robust(P,fix_shape=fix_shape)
        rms=np.sqrt(np.mean(d[inl]**2))
        print('%-22s c=(%.2f,%.2f) a=%.2f b=%.2f th=%.2f b/a=%.4f n=%d/%d rms=%.2f  sd=%s  %s'%(name,*p,p[3]/p[2],inl.sum(),len(P),rms,np.round(sd,2),info))
        out[name]=dict(p=p.tolist(),P=P,d=d,inl=inl,sd=sd.tolist(),rms=float(rms))
        return p
    S=dict(resp=dict(sig_r=1.0,sig_phi=1.0))
    run('boss_top_edge',[('grad-',(0,359.5),33,50,dict(S,min_st=1.0))])
    run('recess_top near dark',[('dark',(15,165),84,97,dict(min_st=1.0))])
    run('recess_top near outergrad',[('grad+',(15,165),84,97,dict(S,min_st=1.0))])
    run('recess_top far grad+',[('grad+',(195,345),89,100,dict(S,min_st=1.0))])
    pt=run('recess_top (dark+far)',[('dark',(15,165),84,97,dict(min_st=1.0)),('grad+',(195,345),89,100,dict(S,min_st=1.0))])
    pt2=run('recess_top (outergrad+far)',[('grad+',(15,165),84,97,dict(S,min_st=1.0)),('grad+',(195,345),89,100,dict(S,min_st=1.0))])
    run('recess_floor far dark',[('dark',(195,345),80,91,dict(min_st=1.0))])
    run('recess_floor far grad-',[('grad-',(195,345),78,90,dict(S,min_st=1.0))])
    run('recess_floor far dark [shape]',[('dark',(195,345),80,91,dict(min_st=1.0))],fix_shape=(pt[3]/pt[2],pt[4]))
    run('boss_base near grad+',[('grad+',(0,180),47,64,dict(resp=dict(sig_r=1.5,sig_phi=2.0),min_st=0.3,lam=3.0))])
    run('boss_base near [shape]',[('grad+',(0,180),47,64,dict(resp=dict(sig_r=1.5,sig_phi=2.0),min_st=0.3,lam=3.0))],fix_shape=(pt[3]/pt[2],pt[4]))
    np.save(D+'verify_ell_fits.npy',out,allow_pickle=True)
