# Independent hub ellipse re-fit: gradient extrema along rays from the centre + robust conic fit.
import json, numpy as np, cv2
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.optimize import least_squares
from verify_lib import *

def conic_to_ellipse(A,B,C,Dq,E,F):
    # A x^2 + B xy + C y^2 + D x + E y + F = 0
    M=np.array([[A,B/2],[B/2,C]]); bv=np.array([Dq,E])
    c0=-0.5*np.linalg.solve(M,bv)
    Fc=F+0.5*bv@c0
    w,V=np.linalg.eigh(M)
    ax=np.sqrt(-Fc/w)
    i=np.argmax(ax)
    a=ax[i]; b=ax[1-i]; v=V[:,i]
    th=np.degrees(np.arctan2(v[1],v[0])); th=(th+90)%180-90
    if th<=-90: th+=180
    return dict(cx=float(c0[0]),cy=float(c0[1]),a=float(a),b=float(b),theta_deg=float(th))
def fit_conic_taubin(p,w=None):
    x=p[:,0]; y=p[:,1]
    mx,my=x.mean(),y.mean(); s=np.sqrt(((x-mx)**2+(y-my)**2).mean())
    X=(x-mx)/s; Y=(y-my)/s
    Dm=np.stack([X*X,X*Y,Y*Y,X,Y,np.ones_like(X)],1)
    Dx=np.stack([2*X,Y,0*X,np.ones_like(X),0*X,0*X],1)
    Dy=np.stack([0*X,X,2*Y,0*X,np.ones_like(X),0*X],1)
    if w is None: w=np.ones(len(X))
    Mm=(Dm*w[:,None]).T@Dm; Nm=(Dx*w[:,None]).T@Dx+(Dy*w[:,None]).T@Dy
    import scipy.linalg as sl
    vals,vecs=sl.eig(Mm,Nm)
    vals=np.real(vals); ok=np.isfinite(vals)&(vals>-1e-12)
    k=np.argmin(np.where(ok,vals,np.inf)); q=np.real(vecs[:,k])
    A,B,C,Dq,E,F=q
    # denormalise
    A2=A/s**2; B2=B/s**2; C2=C/s**2
    D2=Dq/s-2*A*mx/s**2-B*my/s**2
    E2=E/s-2*C*my/s**2-B*mx/s**2
    F2=F+A*mx**2/s**2+B*mx*my/s**2+C*my**2/s**2-Dq*mx/s-E*my/s
    if B2*B2-4*A2*C2>=0: return None
    if A2<0: A2,B2,C2,D2,E2,F2=-A2,-B2,-C2,-D2,-E2,-F2
    return conic_to_ellipse(A2,B2,C2,D2,E2,F2)
def ell_dist(p,e,it=10):
    th=np.deg2rad(e['theta_deg']); c,s=np.cos(th),np.sin(th)
    x=(p[:,0]-e['cx'])*c+(p[:,1]-e['cy'])*s; y=-(p[:,0]-e['cx'])*s+(p[:,1]-e['cy'])*c
    a,b=e['a'],e['b']; t=np.arctan2(y*a,x*b)
    for _ in range(it):
        ex=a*np.cos(t); ey=b*np.sin(t); dx=x-ex; dy=y-ey
        f=dx*(-a*np.sin(t))+dy*(b*np.cos(t))
        df=-(a*np.sin(t))**2-(b*np.cos(t))**2+dx*(-a*np.cos(t))+dy*(-b*np.sin(t))
        t=t-f/np.where(np.abs(df)<1e-9,1e-9,df)
    ex=a*np.cos(t); ey=b*np.sin(t); d=np.hypot(x-ex,y-ey)
    return np.where((x/a)**2+(y/b)**2<1,-d,d), np.degrees(t)%360
def fit_ellipse_robust(p, fscale=0.3, fixed=None):
    """Taubin init, then geometric (orthogonal distance) refinement with soft-L1 loss.
    fixed: dict with optional 'theta_deg' and/or 'ratio' (b/a) to constrain."""
    e0=fit_conic_taubin(p)
    if e0 is None:
        (cx,cy),(d1,d2),ang=cv2.fitEllipse(p.astype(np.float32)); e0=dict(cx=cx,cy=cy,a=max(d1,d2)/2,b=min(d1,d2)/2,theta_deg=ang if d1>d2 else ang+90)
    fixed=fixed or {}
    def unpack(v):
        cx,cy,a=v[:3]; k=3
        if 'ratio' in fixed: b=a*fixed['ratio']
        else: b=v[k]; k+=1
        if 'theta_deg' in fixed: th=fixed['theta_deg']
        else: th=v[k]
        return dict(cx=cx,cy=cy,a=a,b=b,theta_deg=th)
    v0=[e0['cx'],e0['cy'],e0['a']]
    if 'ratio' not in fixed: v0.append(e0['b'])
    if 'theta_deg' not in fixed: v0.append(e0['theta_deg'])
    r=least_squares(lambda v: ell_dist(p,unpack(v))[0],v0,loss='soft_l1',f_scale=fscale)
    e=unpack(r.x)
    if e['b']>e['a']: e['a'],e['b']=e['b'],e['a']; e['theta_deg']+=90
    e['theta_deg']=(e['theta_deg']+90)%180-90
    d,t=ell_dist(p,e)
    inl=np.abs(d)<3*max(fscale,1.4826*np.median(np.abs(d)))
    # parameter covariance (Gauss-Newton, inliers)
    try:
        J=r.jac[inl]; s2=(d[inl]**2).sum()/max(1,inl.sum()-len(r.x)); cov=np.linalg.inv(J.T@J)*s2; sd=np.sqrt(np.diag(cov))
    except Exception: sd=np.full(len(r.x),np.nan)
    e={k:float(v) for k,v in e.items()}
    e.update(n_points=int(len(p)),n_inliers=int(inl.sum()),rms_px=float(np.sqrt((d[inl]**2).mean())),param_sd=[float(x) for x in sd],
             arc_coverage_deg=float((np.histogram(t[inl],bins=np.arange(0,361,5))[0]>0).sum()*5))
    return e,d,inl
def ray_edges(g, seed, polarity, win=5.0, dr=0.2, sig_r=0.8, nphi=720, phi_mask=None, mode='strongest'):
    """g: smoothed gray float image. seed: ellipse dict used only to place the search window.
    polarity: +1 = intensity increases outward (dark inside -> bright outside), -1 = decreases outward.
    Returns points (N,2), strength, phi(deg, screen angle from +u toward +v about the seed centre)."""
    out=[]; cx,cy=seed['cx'],seed['cy']
    phis=np.arange(nphi)*360.0/nphi
    for phi in phis:
        if phi_mask is not None and not phi_mask(phi): continue
        d=np.array([np.cos(np.deg2rad(phi)),np.sin(np.deg2rad(phi))])
        # radius of seed ellipse along this ray
        th=np.deg2rad(seed['theta_deg']); c,s=np.cos(th),np.sin(th)
        dx=d[0]*c+d[1]*s; dy=-d[0]*s+d[1]*c
        r0=1/np.sqrt((dx/seed['a'])**2+(dy/seed['b'])**2)
        rr=np.arange(r0-win-2,r0+win+2+1e-9,dr)
        P=np.array([cx,cy])[None,:]+rr[:,None]*d[None,:]
        prof=sample(g,P,order=3)
        prof=gaussian_filter1d(prof,sig_r/dr,mode='nearest')
        gr=np.gradient(prof,dr)*polarity
        sel=(rr>=r0-win)&(rr<=r0+win)
        idx=np.where(sel)[0]
        k=idx[np.argmax(gr[idx])]
        if k<=idx[0] or k>=idx[-1]: continue          # extremum at the window border: reject
        if gr[k]<=0: continue
        g0,g1,g2=gr[k-1],gr[k],gr[k+1]; den=g0-2*g1+g2
        sub=0.5*(g0-g2)/den if abs(den)>1e-12 else 0.0
        r=rr[k]+np.clip(sub,-1,1)*dr
        out.append((cx+r*d[0],cy+r*d[1],gr[k],phi,r-r0))
    out=np.array(out)
    return out[:,:2],out[:,2],out[:,3],out[:,4]
def gray_smooth(sig=0.7):
    im=photo()
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)
    return gaussian_filter(g,sig)
