"""Claim 5: the unrolled blade cuts.  The same quantity as in the figure (in-surface speed relative to the blade, hypot(w_theta, w_z))
is computed (a) with the own probe: value of the cell that contains the point, and (b) the way the figure was made: inverse-distance mean of
the 4 nearest stored cell centres of field.npz (re-written here for the comparison).  20 086 stored centres are misplaced (see c01/c02)."""
import numpy as np, vtk, json, mylib as L
from scipy.spatial import cKDTree
vtk.vtkObject.GlobalWarningDisplayOff()
F=np.load('../flowviz/work/field.npz'); Cst=F['C']; U=F['U']; Cm=np.load('Cm.npy')
tree_st=cKDTree(Cst); tree_ok=cKDTree(Cm)
def idw(tree,X,k=4):
    d,i=tree.query(X,k=k); w=1/np.maximum(d,1e-9)**2; w/=w.sum(1,keepdims=True); return (U[i]*w[...,None]).sum(1), d[:,0]
def rel(X,Uv,r):
    t=np.arctan2(X[:,1],X[:,0]); return -Uv[:,0]*np.sin(t)+Uv[:,1]*np.cos(t)-L.OMEGA*r, Uv[:,2], Uv[:,0]*np.cos(t)+Uv[:,1]*np.sin(t)
out={}
for r in (0.055,0.075,0.102):
    span=0.150/r; th=np.linspace(0,span,620); z=np.linspace(-0.062,0.024,230); TH,Z=np.meshgrid(th,z)
    X=np.c_[r*np.cos(TH.ravel()),r*np.sin(TH.ravel()),Z.ravel()]
    s=L.sample(X); v=s['valid']
    wt,wz,wr=rel(X,s['Uc'],r); sp_own=np.hypot(wt,wz); sp3=np.sqrt(wt**2+wz**2+wr**2)
    u1,d1=idw(tree_st,X); wt1,wz1,_=rel(X,u1,r); sp_fig=np.hypot(wt1,wz1)
    u2,d2=idw(tree_ok,X); wt2,wz2,_=rel(X,u2,r); sp_fix=np.hypot(wt2,wz2)
    dd=sp_fig[v]-sp_own[v]
    print(f"\nr = {r*1e3:.0f} mm: points in the fluid {v.mean()*100:.1f} %")
    print(f"  figure method minus own probe: mean {dd.mean():+.2f} m/s, rms {np.sqrt((dd**2).mean()):.2f}, share of the picture off by more than 2 m/s: {100*(np.abs(dd)>2).mean():.1f} %, by more than 4 m/s: {100*(np.abs(dd)>4).mean():.1f} %")
    d3=sp_fix[v]-sp_own[v]
    print(f"  same method with correct cell centres minus own probe: rms {np.sqrt((d3**2).mean()):.2f}, off by more than 2 m/s: {100*(np.abs(d3)>2).mean():.1f} %, by more than 4 m/s: {100*(np.abs(d3)>4).mean():.1f} %")
    print(f"  distance to the nearest stored centre: median {np.median(d1[v])*1e3:.2f} mm, 99 %: {np.percentile(d1[v],99)*1e3:.2f} mm, max {d1[v].max()*1e3:.2f} mm;  with correct centres: median {np.median(d2[v])*1e3:.2f}, 99 %: {np.percentile(d2[v],99)*1e3:.2f}, max {d2[v].max()*1e3:.2f}")
    slow_own=(sp_own<4)&v; slow_fig=(sp_fig<4)&v
    cell=(r*span/619)*(0.086/229)*1e6
    print(f"  area of the picture with speed below 4 m/s: own {slow_own.sum()*cell:.0f} mm2, figure method {slow_fig.sum()*cell:.0f} mm2, correct centres {((sp_fix<4)&v).sum()*cell:.0f} mm2")
    print(f"  radial speed left out of the colour: median |w_r| {np.median(np.abs(wr[v])):.2f} m/s; 3-component speed minus in-surface speed: median {np.median((sp3-sp_own)[v]):.2f}, 95 %: {np.percentile((sp3-sp_own)[v],95):.2f} m/s")
    print(f"  mean w_z in the picture below z=-20 mm: {wz[v&(Z.ravel()<-0.020)].mean():+.2f} m/s; share of that region with w_z>0: {100*(wz[v&(Z.ravel()<-0.020)]>0).mean():.1f} %;  mean w_theta {wt[v].mean():+.2f} m/s (negative = toward the left)")
    np.savez_compressed(f'cut_{r*1e3:.0f}.npz',x=r*th*1e3,z=z*1e3,own=np.where(v,sp_own,np.nan).reshape(TH.shape),fig=sp_fig.reshape(TH.shape),fix=sp_fix.reshape(TH.shape),wt=np.where(v,wt,np.nan).reshape(TH.shape),wz=np.where(v,wz,np.nan).reshape(TH.shape),valid=v.reshape(TH.shape))
    # 102 mm: mean axial velocity by height
    if r==0.102:
        WZ=np.where(v,wz,np.nan).reshape(TH.shape)
        print('  r=102 mm: mean w_z around the unrolled strip by height (mm: m/s):',{int(zz*1e3):round(float(np.nanmean(WZ[np.abs(z-zz).argmin()])),2) for zz in (-0.060,-0.055,-0.050,-0.040,-0.030,-0.020,-0.015,-0.005,0.0,0.01,0.02)})
