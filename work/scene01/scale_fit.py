import numpy as np, json, sys
from scipy import optimize as opt
from scipy.spatial import ConvexHull
from ell import fit_ellipse_direct, dist_to_ellipse
Wimg,Himg=1144,1572
PP=np.array([(Wimg-1)/2,(Himg-1)/2])
Hr=np.load('ruler_H.npy')            # (x_in, frac) -> px
E=dict(np.load('hub_edges.npz'))
T_RULE=0.8                           # assumed rule thickness (mm): rule graduations lie this far above the bench

def bench_pose(f):
    K=np.array([[f,0,PP[0]],[0,f,PP[1]],[0,0,1.0]])
    A=np.linalg.inv(K)@Hr
    if A[2,2]<0: A=-A
    a1,a2,a3=A[:,0],A[:,1],A[:,2]
    lam=np.linalg.norm(a1)/25.4
    r1=a1/np.linalg.norm(a1); r2raw=a2/np.linalg.norm(a2)
    W=np.linalg.norm(a2)/lam
    orth=np.degrees(np.arcsin(r1@r2raw))
    r2=r2raw-(r2raw@r1)*r1; r2/=np.linalg.norm(r2); r3=np.cross(r1,r2)
    R=np.c_[r1,-r2,-r3]            # world (X along rule, Y away from camera, Z up) -> camera
    t=a3/lam
    return K,R,t,W,orth
def f_orth():
    g=lambda f: bench_pose(f)[4]
    fs=np.linspace(600,6000,200); v=[g(f) for f in fs]
    for i in range(len(fs)-1):
        if v[i]*v[i+1]<0: return opt.brentq(g,fs[i],fs[i+1])
    return None
def project(K,R,t,X):
    Xc=X@R.T+t; return (K@Xc.T).T[:,:2]/Xc[:,2:3]*1.0 if False else np.c_[K[0,0]*Xc[:,0]/Xc[:,2]+K[0,2],K[1,1]*Xc[:,1]/Xc[:,2]+K[1,2]]
TH=np.radians(np.arange(0,360,3.0))
def circle_pts(ctr,ax,r,z):
    # circle of radius r at height z along axis 'ax' through ctr (ctr = top-face centre)
    e1=np.cross(ax,[0,1,0]); e1/=np.linalg.norm(e1); e2=np.cross(ax,e1)
    return ctr+z*ax+r*(np.cos(TH)[:,None]*e1+np.sin(TH)[:,None]*e2)
def pt_poly_dist(P,poly):
    A=poly; B=np.roll(poly,-1,axis=0); d=B-A
    w=P[:,None,:]-A[None]; tt=np.clip((w*d[None]).sum(-1)/(d*d).sum(-1)[None],0,1)
    q=A[None]+tt[...,None]*d[None]; return np.hypot(*(P[:,None,:]-q).transpose(2,0,1)).min(1)
def inside(P,poly):
    import matplotlib.path as mp
    return mp.Path(poly).contains_points(P)

CIRC=['recess_top_edge','recess_floor_edge','boss_top_edge','boss_base']
HULL=['wall_silhouette_far','wall_side_left_gap45','wall_bottom_rim_left','wall_bottom_rim_right']
NAMES=['X0','Y0','h_wall','R_out','rho','R_rec','d_step','R_floor','R_bosstop','h_boss','R_bossbase','ax','ay']
def model(q,K,R,t,g):
    X0,Y0,hw,Ro,rho,Rr,ds,Rf,Rbt,hb,Rbb,ax_,ay_=q
    ax=np.array([ax_,ay_,1.0]); ax/=np.linalg.norm(ax)
    ztop=-T_RULE+g+hw
    ctr=np.array([X0,Y0,0.0])+ax*ztop/ax[2]*1.0   # top-face centre (axis passes through (X0,Y0) on the rule-surface plane)
    feats={}
    feats['recess_top_edge']=circle_pts(ctr,ax,Rr,0.0)
    feats['recess_floor_edge']=circle_pts(ctr,ax,Rf,-ds)
    feats['boss_base']=circle_pts(ctr,ax,Rbb,-ds)
    feats['boss_top_edge']=circle_pts(ctr,ax,Rbt,-ds+hb)
    prof=[(Ro-rho+rho*np.sin(a),-rho+rho*np.cos(a)) for a in np.radians(np.arange(0,91,7.5))]+[(Ro,-hw*s) for s in (0.4,0.7,1.0)]
    hullpts=np.vstack([circle_pts(ctr,ax,r,z) for r,z in prof])
    return ctr,ax,feats,hullpts
def residuals(q,K,R,t,g,detail=False):
    ctr,ax,feats,hullpts=model(q,K,R,t,g)
    out={}
    for k in CIRC:
        uv=project(K,R,t,feats[k]); p=fit_ellipse_direct(uv[:,0],uv[:,1])
        out[k]=dist_to_ellipse(p,E[k])[0]
    hp=project(K,R,t,hullpts); hull=hp[ConvexHull(hp).vertices]
    for k in HULL:
        d=pt_poly_dist(E[k],hull); s=np.where(inside(E[k],hull),-1,1); out[k]=d*s
    if detail: return out,hull
    return np.concatenate([out[k] for k in CIRC+HULL])
def fit(f,g,free_axis=False,q0=None):
    K,R,t,W,orth=bench_pose(f)
    if q0 is None:
        # initial guess: back-project recess_top ellipse centre to plane z = g+20
        q0=np.array([0,0,20.0,25.0,2.0,17.5,1.5,17.5,8.0,1.2,10.0,0,0])
        z0=-T_RULE+g+20
        ray=R.T@(np.linalg.inv(K)@np.array([481.0,589.0,1.0])); C=-R.T@t
        s=(z0-C[2])/ray[2]; Pw=C+s*ray; q0[0],q0[1]=Pw[0],Pw[1]
        # scale guess: px per mm at hub
        Pw2=Pw+np.array([10,0,0]); sc=np.hypot(*(project(K,R,t,Pw2[None])[0]-project(K,R,t,Pw[None])[0]))/10
        q0[3]=132.4/sc; q0[5]=91/sc; q0[7]=91.5/sc; q0[8]=42.5/sc; q0[10]=52/sc
    lo=np.array([-1e4,-1e4,5,5,0.05,2,0.0,2,1,-5,1,-0.3,-0.3]); hi=np.array([1e4,1e4,80,100,8,80,10,80,40,10,40,0.3,0.3])
    if not free_axis: lo[11:]=-1e-9; hi[11:]=1e-9; q0[11:]=0
    r=opt.least_squares(residuals,q0,args=(K,R,t,g),bounds=(lo,hi),loss='soft_l1',f_scale=1.0,x_scale=np.maximum(np.abs(q0),1.0),max_nfev=400)
    out,hull=residuals(r.x,K,R,t,g,detail=True)
    rms={k:float(np.sqrt(np.mean(v**2))) for k,v in out.items()}
    allr=np.concatenate(list(out.values()))
    return dict(f=f,g=g,free_axis=free_axis,q=r.x,rms=rms,rms_all=float(np.sqrt(np.mean(allr**2))),W_rule_mm=W,orth_deg=orth,K=K,R=R,t=t,hull=hull)
if __name__=='__main__':
    fo=f_orth(); print('focal length making rule axes orthogonal:',fo)
    for f in (0.7*Himg,1.0*Himg,1.4*Himg)+((fo,) if fo else ()):
        K,R,t,W,orth=bench_pose(f)
        C=-R.T@t
        print(f'f={f:.0f}: rule width W={W:.2f} mm ({W/25.4:.4f} in), non-orthogonality {orth:.2f} deg, camera centre in bench frame (mm) {C.round(1)}, tilt of optical axis from bench normal {np.degrees(np.arccos(-R[2,2])):.2f} deg')
    res=[]
    for f in (0.7*Himg,1.0*Himg,1.4*Himg):
        for g in (0.0,5.0,10.0):
            for fa in (False,True):
                r=fit(f,g,fa); res.append(r); q=r['q']
                tilt_ax=np.degrees(np.arctan(np.hypot(q[11],q[12])))
                print(f"f={f:.0f} g={g:.0f} free_axis={fa}: OD={2*q[3]:.2f} h_wall={q[2]:.2f} rho={q[4]:.2f} recessD={2*q[5]:.2f} step={q[6]:.2f} floorD={2*q[7]:.2f} bossTopD={2*q[8]:.2f} h_boss={q[9]:.2f} bossBaseD={2*q[10]:.2f} axis_tilt={tilt_ax:.2f} rms_all={r['rms_all']:.3f}")
                print('    rms:',{k:round(v,2) for k,v in r['rms'].items()})
    np.save('scale_fits.npy',res,allow_pickle=True)
