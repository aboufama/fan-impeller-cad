"""Radial profiles of the stored CFD solution (ring_ccw_h077, iteration 500) for comparison with strip theory:
circumferential averages of the velocity just above and below the blades, and the blade force per unit radius."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.makedirs(os.path.join(HERE, "work"), exist_ok=True); os.chdir(os.path.join(HERE, "work"))   # bulk files live in work/ (not in git)
import numpy as np, json
from scipy.spatial import cKDTree
RHO=1.20; OMEGA=130.899694
F=np.load('field.npz'); C=F['C']; U=F['U']; p=F['p']; tree=cKDTree(C)
P=np.load('patches.npz'); bp=P['rotorBlades_pts']; bt=P['rotorBlades_tri']; pb=P['rotorBlades_p'].astype(float)
a,b,c=bp[bt[:,0]],bp[bt[:,1]],bp[bt[:,2]]; nA=0.5*np.cross(b-a,c-a); cen=(a+b+c)/3
dF=RHO*pb[:,None]*nA                      # pressure force on the wall by the air (normal = out of the fluid)
Fz=dF[:,2].sum(); Mz=(cen[:,0]*dF[:,1]-cen[:,1]*dF[:,0]).sum()
print('blade pressure force Fz',Fz,'N   moment Mz',Mz,'N m  (summary.json: thrust_pressure 0.4344 N incl. hub+cap, torque_pressure -0.02003)')
rc=np.hypot(cen[:,0],cen[:,1]); edges=np.linspace(0.040,0.106,67); mid=0.5*(edges[1:]+edges[:-1]); dr=np.diff(edges)
dT=np.array([dF[(rc>=lo)&(rc<hi),2].sum() for lo,hi in zip(edges[:-1],edges[1:])])/dr
dM=np.array([(cen[:,0]*dF[:,1]-cen[:,1]*dF[:,0])[(rc>=lo)&(rc<hi)].sum() for lo,hi in zip(edges[:-1],edges[1:])])/dr
def sample(X,k=6):
    d,i=tree.query(X,k=k); w=1/np.maximum(d,1e-9)**2; w/=w.sum(1,keepdims=True); return (U[i]*w[...,None]).sum(1),(p[i]*w).sum(1)
prof={}
for name,zpl in [('above_z+4mm',0.004),('below_z-39mm',-0.039)]:
    rows=[]
    for r in np.linspace(0.042,0.112,36):
        th=np.linspace(0,2*np.pi,720,endpoint=False); X=np.c_[r*np.cos(th),r*np.sin(th),np.full_like(th,zpl)]
        u,pp=sample(X); ur=u[:,0]*np.cos(th)+u[:,1]*np.sin(th); ut=-u[:,0]*np.sin(th)+u[:,1]*np.cos(th)
        rows.append(dict(r_mm=round(r*1e3,2),Uz=round(float(u[:,2].mean()),4),Utheta=round(float(ut.mean()),4),Ur=round(float(ur.mean()),4),p_over_rho=round(float(pp.mean()),4)))
    prof[name]=rows
out=dict(source='analysis/cfd/runs/ring_ccw_h077, iteration 500 (counter-clockwise seen from +Z, 1250 rpm, air toward -Z)',
 conventions='z axis = fan axis, +Z out of the closed hub face; Uz<0 is the through-flow direction; Utheta>0 is in the direction of rotation; Ur>0 outward; kinematic pressure p/rho in m2/s2 relative to the far field; blades span z=-34.4..-1.4 mm, wall ring z=-40..+5 mm, ring bore radius 114.3 mm',
 blade_pressure_force_total_N=dict(Fz=float(Fz),Mz_Nm=float(Mz)),
 blade_force_per_radius=dict(note='pressure force of the air on the six blades together per metre of radius (N/m) and its moment about the axis per metre of radius (N); thrust on the blades is +Z; Mz<0 opposes the rotation',
   r_mm=[round(float(x*1e3),2) for x in mid], dFz_dr=[round(float(x),4) for x in dT], dMz_dr=[round(float(x),5) for x in dM]),
 circumferential_averages=prof)
# how much air crosses a plane just above and just below the blades in each direction (inside the ring bore)
def balance(z, rmax=0.1143, nr=220, nth=360):
    r=(np.arange(nr)+0.5)/nr*rmax; th=np.arange(nth)/nth*2*np.pi; Rg,Tg=np.meshgrid(r,th,indexing='ij')
    X=np.c_[(Rg*np.cos(Tg)).ravel(),(Rg*np.sin(Tg)).ravel(),np.full(Rg.size,z)]
    d,i=tree.query(X,k=4); w=1/np.maximum(d,1e-9)**2; w/=w.sum(1,keepdims=True); uz=(U[i,2]*w).sum(1).reshape(Rg.shape)
    q=uz*(rmax/nr)*(2*np.pi/nth)*Rg; m=uz.mean(1); sign=[float(r[k]*1e3) for k in range(len(r)-1) if m[k]*m[k+1]<0 and r[k]>0.045]
    return dict(z_mm=z*1e3, toward_minus_z_cfm=round(float(-q[q<0].sum()*2118.88),1), back_toward_plus_z_cfm=round(float(q[q>0].sum()*2118.88),1),
                net_cfm=round(float(-q.sum()*2118.88),1), mean_axial_velocity_changes_sign_at_r_mm=[round(x,1) for x in sign])
out['flow_balance_through_planes']=dict(note='volume flow through a disc of the ring bore radius (114.3 mm), split by direction; the flux-based net flow of the run is 176.1 CFM',
    above_blades=balance(0.004), below_blades=balance(-0.039))
print(out['flow_balance_through_planes'])
json.dump(out,open('../cfd_radial_profiles.json','w'),indent=1)
print('check integrals', (dT*dr).sum(), (dM*dr).sum())
print('dFz/dr sample', [(round(m*1e3),round(t,2)) for m,t in zip(mid[::6],dT[::6])])
