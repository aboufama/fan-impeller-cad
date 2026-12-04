"""Claim 4: the table rows. Own values: pitch (c20), blade speed, axial speed averaged around the circle at z=-39 mm (own probe), thrust per mm
of radius from the wall pressure on the blade triangles (own binning)."""
import numpy as np, json, vtk, mylib as L
vtk.vtkObject.GlobalWarningDisplayOff()
ROWS=[[45, 33.6, 5.89, 3.04, 1.11], [55, 31.5, 7.2, 4.97, 2.96], [65, 30.1, 8.51, 5.73, 5.55], [75, 28.1, 9.82, 6.12, 7.95], [85, 24.6, 11.13, 4.21, 10.25], [95, 16.7, 12.44, 0.03, 14.55], [102, 7.5, 13.35, -1.62, 9.89]]
geom=json.load(open('c20_blade_geom.json'))
P=np.load('../flowviz/work/patches.npz'); bp=P['rotorBlades_pts']; bt=P['rotorBlades_tri']; pb=P['rotorBlades_p'].astype(float)
a,b,c=bp[bt[:,0]],bp[bt[:,1]],bp[bt[:,2]]; nA=0.5*np.cross(b-a,c-a); cen=(a+b+c)/3; rc=np.hypot(cen[:,0],cen[:,1])
dFz=1.2*pb*nA[:,2]                     # normal points out of the fluid (checked in c20): force of the air on the blade
print('pressure force on the six blades along +Z: %.4f N (run: forces of the blades, pressure part 0.4675 N; all rotor walls 0.4344 N)'%dFz.sum())
Mz=(1.2*pb*(cen[:,0]*nA[:,1]-cen[:,1]*nA[:,0])).sum(); print('moment about the axis from pressure on the blades %.5f N m (run: torque_pressure -0.02003 for the whole rotor)'%Mz)
nth=1440; th=(np.arange(nth)+0.5)/nth*2*np.pi
def ring(r,z):
    X=np.c_[r*np.cos(th),r*np.sin(th),np.full(nth,z)]; s=L.sample(X); v=s['valid']
    return -s['Uc'][v,2].mean(), -s['Up'][v,2].mean(), v.mean(), (s['Uc'][v,2]>0).mean()
print('\n r mm | pitch: page / own | blade speed: page / own | axial speed z=-39 (+ = through): page / own cell value / own point-interp. | share of circle moving back | thrust mN per mm: page / own +-0.5 mm / +-1.5 mm / +-2.5 mm')
out=[]
for r,pitch,vb,uz,thr in ROWS:
    uc,up,val,bk=ring(r*1e-3,-0.039)
    T=[dFz[np.abs(rc-r*1e-3)<h].sum()/(2*h) for h in (0.5e-3,1.5e-3,2.5e-3)]
    g=geom[str(r)]
    print(f" {r:4d} | {pitch:5.1f} / {g['pitch_deg']:5.2f} | {vb:5.2f} / {L.OMEGA*r*1e-3:5.2f} | {uz:6.2f} / {uc:6.2f} / {up:6.2f} | {100*bk:5.1f} % | {thr:6.2f} / {T[0]:6.2f} / {T[1]:6.2f} / {T[2]:6.2f}")
    out.append(dict(r=r,pitch_own=round(g['pitch_deg'],2),uz_page=uz,uz_own_cell=round(float(uc),3),uz_own_point=round(float(up),3),thrust_page=thr,thrust_own=[round(float(x),3) for x in T],z_te=g['z_te'],chord=g['chord_mm']))
print('\n"5 mm behind the blades": the plane is z = -39 mm; distance from the trailing edge at each radius, and the axial speed 5 mm below the local trailing edge instead')
for o in out:
    r=o['r']; zt=o['z_te']*1e-3; uc,up,val,bk=ring(r*1e-3,zt-0.005)
    print(f"  r {r:4d} mm: trailing edge at z = {zt*1e3:6.1f} mm -> the plane is {zt*1e3+39:5.1f} mm behind it;  axial speed 5 mm behind the trailing edge (z = {zt*1e3-5:6.1f}): {uc:6.2f} m/s (share of the circle in the fluid {val:.2f})")
    o['dist_plane_to_te_mm']=round(zt*1e3+39,1); o['uz_5mm_below_te']=round(float(uc),3)
print('\nloading: thrust per mm divided by 6 * 0.5*rho*(omega r)^2 * chord')
for o in out:
    r=o['r']*1e-3; q=0.6*(L.OMEGA*r)**2; print(f"  r {o['r']:4d}: q = {q:6.1f} Pa, chord {o['chord']:5.1f} mm, 6 q c = {6*q*o['chord']*1e-3:6.2f} N/m, thrust {o['thrust_own'][2]:6.2f} N/m -> coefficient {o['thrust_own'][2]/(6*q*o['chord']*1e-3):.2f}")
# where is the maximum of the thrust per radius?
edges=np.arange(0.040,0.1061,0.002); mid=0.5*(edges[1:]+edges[:-1]); dT=np.array([dFz[(rc>=lo)&(rc<hi)].sum() for lo,hi in zip(edges[:-1],edges[1:])])/0.002
print('\nthrust per mm in 2 mm bins:',[(round(float(m*1e3),0),round(float(t),2)) for m,t in zip(mid,dT)])
print('maximum at r = %.0f mm: %.2f mN/mm; share of the blade thrust carried outside r=95.4 mm: %.1f %%, outside 90 mm: %.1f %%'%(mid[dT.argmax()]*1e3,dT.max(),100*dFz[rc>=0.0954].sum()/dFz.sum(),100*dFz[rc>=0.090].sum()/dFz.sum()))
json.dump(out,open('c50_table.json','w'),indent=1)
