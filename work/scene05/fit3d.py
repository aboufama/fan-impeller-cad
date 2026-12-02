import numpy as np, cv2, json, sys
from scipy.optimize import least_squares
from ell import *
W,H_img=954,1360
PP=np.array([(W-1)/2,(H_img-1)/2])
def rot(ax,ay):
    cx,sx=np.cos(ax),np.sin(ax); cy,sy=np.cos(ay),np.sin(ay)
    Rx=np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]]); Ry=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])
    # base orientation: fan +Z points toward the camera (-Z_cam); fan X -> image +u, fan Y -> image -v (right-handed)
    R0=np.array([[1,0,0],[0,-1,0],[0,0,-1]],float)
    return Rx@Ry@R0
def project(X,R,t,f):
    Xc=X@R.T+t
    return np.c_[f*Xc[:,0]/Xc[:,2]+PP[0], f*Xc[:,1]/Xc[:,2]+PP[1]]
def circle_ellipse(Rr,z,R,t,f,n=72):
    a=np.linspace(0,2*np.pi,n,endpoint=False)
    X=np.c_[Rr*np.cos(a),Rr*np.sin(a),np.full(n,z)]
    return conic_ellipse(project(X,R,t,f))
def conic_ellipse(P):
    """exact float64 ellipse through points lying on a conic (SVD null vector), returns (cx,cy,a,b,theta)"""
    m=P.mean(0); s=np.abs(P-m).max()
    x=(P[:,0]-m[0])/s; y=(P[:,1]-m[1])/s
    D=np.c_[x*x,x*y,y*y,x,y,np.ones_like(x)]
    _,_,Vt=np.linalg.svd(D,full_matrices=False)
    A,B,C,Dd,E,F=Vt[-1]
    M=np.array([[A,B/2],[B/2,C]]); bvec=np.array([Dd,E])
    c=-0.5*np.linalg.solve(M,bvec)
    k=c@M@c+bvec@c+F          # conic value at centre; (X-c)^T M (X-c) = -k
    w,V=np.linalg.eigh(M/(-k))
    ax=1/np.sqrt(w)           # semi-axes along eigenvectors
    i=np.argmax(ax)
    a,b=ax[i],ax[1-i]; th=np.arctan2(V[1,i],V[0,i])
    return canon(np.array([c[0]*s+m[0],c[1]*s+m[1],a*s,b*s,th]))
pts=dict(np.load('tmp_pts2.npz'))
def sub(P,step):
    return P[::step]
DATA={ # name: (points, weight)
 'floor_far':(sub(pts['recess_band_inner'],2),1.0),
 'floor_near_line':(sub(pts['recess_line_near'],2),0.6),
 'boss_base_near':(sub(pts['boss_band_outer_near'],2),0.7),
 'boss_top':(sub(pts['boss_top_edge'],4),1.0),
 'bore':(np.load('bore_round_pts.npy'),0.7),
 'sil':(np.vstack([sub(pts['sil_gap01'],1),sub(pts['sil_gap45'],1),sub(pts['sil_gap50'],1),sub(pts['sil_vs_blades'],2)]),1.0),
 'rim':(np.vstack([pts['rim_right_upper'],pts['rim_right_lower'],pts['rim_bottom']]),0.7),
 'recess_top_soft':(sub(pts['recess_band_outer_soft'],2),0.25),
}
R_FLOOR=26.0   # gauge: recess floor edge radius in model units ("mm_gauge"); rescaled later with the strip scale
NAMES=['ax','ay','tx','ty','tz','z_floor','R_bossbase','R_bosstop','z_bosstop','R_bore','R_out','z_sil','H_wall','R_recesstop','R_rim']
def circles(p,free_rim):
    d=dict(zip(NAMES,p))
    Rrim=d['R_rim'] if free_rim else d['R_out']
    return {'floor_far':(R_FLOOR,d['z_floor']),'floor_near_line':(R_FLOOR,d['z_floor']),'boss_base_near':(d['R_bossbase'],d['z_floor']),
            'boss_top':(d['R_bosstop'],d['z_bosstop']),'bore':(d['R_bore'],d['z_bosstop']),'sil':(d['R_out'],d['z_sil']),'rim':(Rrim,-d['H_wall']),
            'recess_top_soft':(d['R_recesstop'],0.0)}
def residuals(p,f,free_rim,ret=False):
    R=rot(p[0],p[1]); t=p[2:5]
    cs=circles(p,free_rim); out=[]; per={}
    for k,(P,w) in DATA.items():
        e=circle_ellipse(cs[k][0],cs[k][1],R,t,f)
        d,_=ell_dist(e,P)
        out.append(d*w); per[k]=(e,d)
    # weak priors: shoulder tangency height within the wall, keep z_sil in [-8,0] softly
    r=np.concatenate(out)
    return (r,per) if ret else r
def fit(f,free_rim=False,p0=None,verbose=True):
    if p0 is None:
        tz=f*R_FLOOR/97.3
        p0=np.array([0.1,0.0,(499.5-PP[0])/f*tz,(468.5-PP[1])/f*tz,tz,-3,14.5,12.3,0.5,3.0,39.0,-3,22,27.7,39.0])
    lo=np.array([-1,-1,-1e4,-1e4,10,-15,5,5,-10,1,30,-12,5,26.0,30]); hi=np.array([1,1,1e4,1e4,1e5,0,25,20,10,6,50,0,45,32,50])
    r=least_squares(residuals,p0,args=(f,free_rim),bounds=(lo,hi),loss='soft_l1',f_scale=1.0,x_scale=np.r_[0.05,0.05,5,5,20,np.ones(10)])
    res,per=residuals(r.x,f,free_rim,ret=True)
    if verbose:
        print(f'f={f:.0f} free_rim={free_rim} cost={r.cost:.2f}')
        print('  '+', '.join(f'{n}={v:.3f}' for n,v in zip(NAMES,r.x)))
        for k,(e,d) in per.items(): print(f'   {k:18s} n={len(d):4d} mean={d.mean():+.2f} rms={np.sqrt(np.mean(d**2)):.2f}')
    return r,per
if __name__=='__main__':
    np.set_printoptions(linewidth=200,precision=3,suppress=True)
    out={}
    for fm in (0.7,1.0,1.4):
        f=fm*H_img
        for fr in (False,True):
            r,per=fit(f,fr)
            R=rot(r.x[0],r.x[1]); n=R[:,2]   # fan +Z in camera coords
            tilt=np.rad2deg(np.arccos(-n[2]))
            # projected +Z direction on screen at the hub origin
            o=project(np.zeros((1,3)),R,r.x[2:5],f)[0]; o1=project(np.array([[0,0,1.0]]),R,r.x[2:5],f)[0]
            dz=o1-o
            ray=np.r_[(o-PP)/f,1]; ray/=np.linalg.norm(ray)
            view_ang=np.rad2deg(np.arccos(abs(ray@n)))
            print(f'   plane tilt vs image plane {tilt:.2f} deg; +Z in cam {n}; origin px {o}; px per unit height {np.hypot(*dz):.3f} toward {np.rad2deg(np.arctan2(dz[1],dz[0])):.1f} deg; angle ray-axis {view_ang:.2f} deg; px/unit at top face ~{f/np.linalg.norm(r.x[2:5]):.3f}')
            out[(fm,fr)]=r.x
    np.save('fit3d_results.npy',out,allow_pickle=True)
