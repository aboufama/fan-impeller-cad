"""Claim 3, detail: map of the backward near-wall flow on the suction face and how far from the wall it reaches."""
import numpy as np, vtk, mylib as L
vtk.vtkObject.GlobalWarningDisplayOff()
B=np.load('blade_tri.npz'); cen=B['cen']; nf=-B['nh']; area=B['area']
P=np.load('../flowviz/work/patches.npz'); pb=P['rotorBlades_p'].astype(float)*1.2
S=np.load('suction_1mm.npz',allow_pickle=True); face=S['face']; r=S['r']*1e3; xc=S['xc']
print('mean surface pressure (Pa): face toward +Z %.1f, face toward -Z %.1f'%(np.average(pb[face=='S'],weights=area[face=='S']),np.average(pb[face=='P'],weights=area[face=='P'])))
th=np.arctan2(cen[:,1],cen[:,0]); er=np.c_[np.cos(th),np.sin(th),0*th]; et=np.c_[-np.sin(th),np.cos(th),0*th]
t=np.cross(nf,er); t/=np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-12); t*=np.where((t*et).sum(1)>0,-1,1)[:,None]
m=(face=='S'); idx=np.where(m)[0]
dists=np.array([0.2,0.3,0.4,0.5,0.75,1.0,1.5,2.0,3.0])*1e-3; WT=np.zeros((len(dists),len(idx)))
for k,d in enumerate(dists):
    X=cen[idx]+d*nf[idx]; s=L.sample(X); W=s['Uc'].astype(float).copy(); W[:,0]+=L.OMEGA*X[:,1]; W[:,1]-=L.OMEGA*X[:,0]
    WT[k]=np.where(s['valid'],(W*t[idx]).sum(1),np.nan)
a=area[idx]; rr=r[idx]; x=xc[idx]
inner=(rr>=40)&(rr<95)
print('\nsuction face, hub to 95 mm: share of the area with backward chordwise flow at each distance from the wall')
for k,d in enumerate(dists): print(f"  {d*1e3:4.2f} mm: {100*a[inner&(WT[k]<0)].sum()/a[inner].sum():5.1f} %   ({a[inner&(WT[k]<0)].sum()*1e4/6:5.2f} cm2 per blade of {a[inner].sum()*1e4/6:.1f} cm2)")
print('\nmap at 0.3 mm (rows: radius band mm, columns: chord position from the leading edge), backward share in %')
xb=[0,0.05,0.1,0.2,0.3,0.4,0.6,0.8,1.0001]; print('            '+' '.join(f"{xb[i]:.2f}-{xb[i+1]:.2f}" for i in range(len(xb)-1)))
k=1
for lo,hi in [(40,45),(45,50),(50,60),(60,70),(70,80),(80,90),(90,95),(95,105.4)]:
    row=[]
    for i in range(len(xb)-1):
        mm=(rr>=lo)&(rr<hi)&(x>=xb[i])&(x<xb[i+1]); row.append(100*a[mm&(WT[k]<0)].sum()/max(a[mm].sum(),1e-12))
    print(f"  {lo:5.1f}-{hi:5.1f} "+' '.join(f"{v:9.0f}" for v in row))
print('\nsame map at 1.0 mm'); k=5
for lo,hi in [(40,45),(45,50),(50,60),(60,70),(70,80),(80,90),(90,95),(95,105.4)]:
    row=[]
    for i in range(len(xb)-1):
        mm=(rr>=lo)&(rr<hi)&(x>=xb[i])&(x<xb[i+1]); row.append(100*a[mm&(WT[k]<0)].sum()/max(a[mm].sum(),1e-12))
    print(f"  {lo:5.1f}-{hi:5.1f} "+' '.join(f"{v:9.0f}" for v in row))
# the six blades separately (0.3 mm, hub to 95 mm)
lab=B['lab'][idx]
print('\nper blade, backward share at 0.3 / 0.5 / 1.0 mm, hub to 95 mm:',[ (round(100*a[inner&(lab==b)&(WT[1]<0)].sum()/a[inner&(lab==b)].sum(),1), round(100*a[inner&(lab==b)&(WT[3]<0)].sum()/a[inner&(lab==b)].sum(),1), round(100*a[inner&(lab==b)&(WT[5]<0)].sum()/a[inner&(lab==b)].sum(),1)) for b in range(6)])
# thickness of the backward layer where it exists
h=np.zeros(len(idx))
for k,d in enumerate(dists): h=np.where(WT[k]<0,d,h)
print('area (hub to 95 mm) where the backward layer reaches at least 0.5 mm: %.1f %%, 1 mm: %.1f %%, 2 mm: %.2f %%'%tuple(100*a[inner&(h>=d)].sum()/a[inner].sum() for d in (0.5e-3,1e-3,2e-3)))
