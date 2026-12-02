import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
from data import *
z=np.load('rect.npz'); H=z['H']; Hi=np.linalg.inv(H)
L2=load_loose('02'); L5=load_loose('05')
def fit_sim(A,B,mirror=False):
    ca=A.mean(0); cb=B.mean(0); A0=A-ca; B0=B-cb
    U,S,Vt=np.linalg.svd(A0.T@B0); D=np.diag([1,np.sign(np.linalg.det(U@Vt))])
    R=(U@D@Vt).T; s=np.trace(np.diag(S)@D)/(A0**2).sum(); return s,R,cb-s*R@ca
def icp(A,B,mode='rigid',it=40):
    """align A onto B (closest point, both dense polylines). returns transformed A, (M 2x3)"""
    T=np.eye(3); tree=cKDTree(B); P=A.copy()
    for _ in range(it):
        d,i=tree.query(P); Q=B[i]
        if mode=='rigid':
            ca=P.mean(0); cb=Q.mean(0); U,S,Vt=np.linalg.svd((P-ca).T@(Q-cb)); D=np.diag([1,np.sign(np.linalg.det(U@Vt))]); R=(U@D@Vt).T
            M=np.eye(3); M[:2,:2]=R; M[:2,2]=cb-R@ca
        elif mode=='sim':
            s,R,t=fit_sim(P,Q); M=np.eye(3); M[:2,:2]=s*R; M[:2,2]=t
        else:
            X=np.c_[P,np.ones(len(P))]; m,_,_,_=np.linalg.lstsq(X,Q,rcond=None); M=np.eye(3); M[:2]=m.T
        T=M@T; P=hom(T,A)
    return P,T
def sym_dist(P,Q):
    d1,_=cKDTree(Q).query(P); d2,_=cKDTree(P).query(Q); return d1,d2
fig,axs=plt.subplots(1,3,figsize=(21,8))
for ax,(nm,M2) in zip(axs,[('A',z['MA']),('B1 (hub02 normal)',z['MH2']),('B2 (hub05 normal via H)',z['MH5']@H)]):
    from rect import normalise
    M2=normalise(M2); M5=M2@Hi
    a=resample(hom(M2,L2['contour']),0.25,closed=True); b=resample(hom(M5,L5['contour']),0.25,closed=True)
    ma=resample(hom(M2,L2['moulded']),0.25); mb=resample(hom(M5,L5['moulded']),0.25)
    A2,c2=poly_area_centroid(a); A5,c5=poly_area_centroid(b)
    d1,d2=sym_dist(ma,mb)
    print(f'--- {nm}: raw common-frame (no alignment): moulded-edge dist rms {np.sqrt((d1**2).mean()):.2f} max {d1.max():.2f} units(~px02); centroid diff {np.round(c5-c2,2)}, area ratio 05/02 {A5/A2:.4f}')
    res={}
    for mode in ['rigid','sim','aff']:
        P,T=icp(mb,ma,mode); d,_=cKDTree(ma).query(P)
        sv=np.linalg.svd(T[:2,:2],compute_uv=False)
        res[mode]=(np.sqrt((d**2).mean()),d.max(),sv)
        print(f'   {mode:5s}: rms {np.sqrt((d**2).mean()):.3f} max {d.max():.3f}  singular values {np.round(sv,4)}  rot {np.degrees(np.arctan2(T[1,0],T[0,0])):.2f} deg')
    ax.plot(*a.T,'b-',lw=0.8,label='02'); ax.plot(*b.T,'r-',lw=0.8,label='05 (via H)'); ax.set_aspect('equal'); ax.invert_yaxis(); ax.set_title(nm); ax.legend()
plt.tight_layout(); plt.savefig('dbg_loose_cmp.png',dpi=70)
