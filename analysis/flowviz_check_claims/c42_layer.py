"""Claim 3, detail: chordwise relative speed above the suction face by chord position (hub to 95 mm), as a fraction of the speed 5 mm off the wall."""
import numpy as np, vtk, mylib as L
vtk.vtkObject.GlobalWarningDisplayOff()
B=np.load('blade_tri.npz'); cen=B['cen']; nf=-B['nh']; area=B['area']
S=np.load('suction_1mm.npz',allow_pickle=True); face=S['face']; r=S['r']*1e3; xc=S['xc']
th=np.arctan2(cen[:,1],cen[:,0]); er=np.c_[np.cos(th),np.sin(th),0*th]; et=np.c_[-np.sin(th),np.cos(th),0*th]
t=np.cross(nf,er); t/=np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-12); t*=np.where((t*et).sum(1)>0,-1,1)[:,None]
idx=np.where((face=='S')&(r>=40)&(r<95))[0]; a=area[idx]; x=xc[idx]
dists=[0.3,0.5,1.0,1.5,2.0,3.0,5.0]; WT=[]
for d in dists:
    X=cen[idx]+d*1e-3*nf[idx]; s=L.sample(X); W=s['Uc'].astype(float).copy(); W[:,0]+=L.OMEGA*X[:,1]; W[:,1]-=L.OMEGA*X[:,0]
    WT.append(np.where(s['valid'],(W*t[idx]).sum(1),np.nan))
WT=np.array(WT)
def wmean(v,w):
    m=np.isfinite(v); return (v[m]*w[m]).sum()/w[m].sum()
print('area-weighted mean chordwise speed (m/s) above the suction face, hub to 95 mm; in brackets: share of the area where it is below 2 m/s')
print('chord pos. | '+' | '.join(f"{d:4.1f} mm      " for d in dists))
for lo,hi in [(0,0.05),(0.05,0.1),(0.1,0.2),(0.2,0.3),(0.3,0.4),(0.4,0.6),(0.6,0.8),(0.8,1.0001)]:
    m=(x>=lo)&(x<hi)
    print(f" {lo:.2f}-{hi:.2f} | "+' | '.join(f"{wmean(WT[k][m],a[m]):5.1f} ({100*a[m&(WT[k]<2)].sum()/a[m].sum():3.0f} %)" for k in range(len(dists))))
for k,d in enumerate(dists): print(f"whole face hub-95 mm at {d} mm: share below 2 m/s {100*a[WT[k]<2].sum()/a.sum():.1f} %, below half of the 5 mm value: {100*a[WT[k]<0.5*WT[-1]].sum()/a.sum():.1f} %")
