import numpy as np, cv2
from lib import *
d=np.load('h0205.npz'); H=d['H']
sc2=jl(W+'/scene02/scale.json')['per_focal_length']
f2s=np.array([sc2[k]['f_px'] for k in ['0.7','1.0','1.4']]); n2s=np.array([np.array(sc2[k]['pose']['R_columns_ex_ey_ez'])[2] for k in ['0.7','1.0','1.4']])
g=jl(W+'/scene05/scale.json')['grid']
f5s=np.array(sorted(set(x['f_px'] for x in g))); n5s=np.array([np.mean([x['plusZ_in_camera'] for x in g if x['f_px']==f],axis=0) for f in f5s])
def interp(fs,ns,f):
    out=np.array([np.interp(np.log(f),np.log(fs),ns[:,i]) for i in range(3)]); return out/np.linalg.norm(out)
def decomp(f2,f5):
    K2=np.array([[f2,0,399.5],[0,f2,561.5],[0,0,1]]); K5=np.array([[f5,0,476.5],[0,f5,679.5],[0,0,1]])
    Hn=np.linalg.inv(K5)@H@K2
    S=np.linalg.svd(Hn,compute_uv=False); Hn/=S[1]
    nsol,Rs,ts,ns=cv2.decomposeHomographyMat(Hn,np.eye(3))
    sols=[]
    for R,t,n in zip(Rs,ts,ns):
        n=n.ravel()
        if n[2]>0: continue
        sols.append((R,t.ravel(),n))
    # choose the solution with the larger |nz| (closest to fronto-parallel)
    sols.sort(key=lambda s:s[2][2])
    return sols
print('f2/H2  f5/H5  ang(Rn2hub,n5hub)  hubtilt_vs_bench02  hubtilt05  n_bench02  n_bench05')
best=None
for a in np.arange(0.6,1.65,0.1):
    for b in np.arange(0.6,1.65,0.1):
        f2=a*1124; f5=b*1360
        sols=decomp(f2,f5)
        for R,t,n in sols[:2]:
            nh2=interp(f2s,n2s,f2); nh5=interp(f5s,n5s,f5)
            ang=np.degrees(np.arccos(np.clip((R@nh2)@nh5,-1,1)))
            t2=np.degrees(np.arccos(np.clip(nh2@n,-1,1))); t5=np.degrees(np.arccos(np.clip(nh5@(R@n),-1,1)))
            if abs(n[2])>0.8:
                print('%.1f %.1f  %.2f   %.2f %.2f '%(a,b,ang,t2,t5), np.round(n,3), np.round(R@n,3))
