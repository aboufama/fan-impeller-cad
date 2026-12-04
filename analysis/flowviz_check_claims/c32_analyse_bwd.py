"""Where does the air come from that moves back toward +Z through z = -39 mm?  Analysis of the backward traces."""
import numpy as np, sys, json
name=sys.argv[1] if len(sys.argv)>1 else 'trace_hybrid_Up_bwd.npz'
D=np.load(name); P=D['path'].astype(float); w=D['w']; st=D['status']; n=P.shape[1]
R=np.hypot(P[...,0],P[...,1]); Z=P[...,2]; T=P[...,3]; tot=w.sum(); RT=0.1054; RB=0.1143
last=np.array([np.where(np.isfinite(Z[:,j]))[0][-1] for j in range(n)]); jj=np.arange(n)
rl=R[last,jj]; zl=Z[last,jj]; zmin=np.nanmin(Z,axis=0); zmax=np.nanmax(Z,axis=0); rmaxp=np.nanmax(R,axis=0)
q=lambda m:f"{w[m].sum():6.2f} CFM = {100*w[m].sum()/tot:5.1f} %"
print(name,'parcels',n,'flow %.2f CFM'%tot)
print('followed backward in time until:')
print('  it is above z = +30 mm (it came from the inlet side, down through the wheel)        : '+q(st==2))
print('  it is beyond r = 200 mm (it came from the side)                                    : '+q(st==3), '  of these below the wall (z < -40 mm): '+q((st==3)&(zl<-0.040))+', above the wall: '+q((st==3)&(zl>0.005)))
print('  it is below z = -100 mm (it came from far downstream)                              : '+q(st==1))
print('  lost at a wall                                                                     : '+q(st==4))
print('  still inside after 0.6 s                                                           : '+q(st==5))
m=st==3
if m.any(): print('  from the side: height at r = 200 mm, percentiles 5/25/50/75/95 (mm):',np.round(np.percentile(zl[m]*1e3,[5,25,50,75,95]),1))
m=st==1
if m.any(): print('  from below: radius at z = -100 mm, percentiles (mm):',np.round(np.percentile(rl[m]*1e3,[5,25,50,75,95]),1))
# did the parcel ever (earlier) pass through the wheel?  = was it above z=-1.4 (top of the blades) inside the tip radius, or in the rotating zone at all
was_above=zmax>0.0
print('parcels that were above the blades (z > 0) at an earlier time: '+q(was_above))
inblade=np.zeros(n,bool); ingap_up=np.zeros(n,bool)
for j in range(n):
    k=last[j]; r=R[:k+1,j]; z=Z[:k+1,j]
    inblade[j]=((r<RT)&(z>-0.034)&(z<-0.0014)).any()
print('parcels that were inside the swept volume of the blades (r<105.4, -34<z<-1.4) at an earlier time: '+q(inblade))
# path before entering the bore: where do they cross the cylinder r = 114.3 mm below the wall, or z=-45
rc=np.full(n,np.nan); zc=np.full(n,np.nan)
for j in range(n):
    k=last[j]; r=R[:k+1,j]; z=Z[:k+1,j]; c=np.where((r[:-1]<RB)&(r[1:]>=RB))[0]
    if len(c): zc[j]=z[c[0]]
m=np.isfinite(zc)
print('parcels that entered through the cylinder r = 114.3 mm (extension of the bore) below the wall: '+q(m&(zc<-0.040))+'; height of entry percentiles (mm):',np.round(np.nanpercentile(zc[m]*1e3,[5,25,50,75,95]),1))
print('lowest point before coming up (mm), flow-weighted percentiles 10/50/90:',[round(float(x*1e3),1) for x in np.interp([0.1,0.5,0.9],np.cumsum(w[np.argsort(zmin)])/tot,np.sort(zmin))])
print('largest radius reached (mm) percentiles 10/50/90:',[round(float(x*1e3),1) for x in np.interp([0.1,0.5,0.9],np.cumsum(w[np.argsort(rmaxp)])/tot,np.sort(rmaxp))])
tt=T[last,jj]; print('time before reaching the plane (ms), flow-weighted percentiles 10/50/90:',[round(float(x*1e3)) for x in np.interp([0.1,0.5,0.9],np.cumsum(w[np.argsort(tt)])/tot,np.sort(tt))])
r0=R[0]
for lab,mm in (('seeds inside the tip radius',r0<RT),('seeds in the gap',r0>=RT)):
    print(f"{lab}: from the side below the wall {100*w[mm&(st==3)&(zl<-0.04)].sum()/w[mm].sum():.1f} %, from below z=-100 {100*w[mm&(st==1)].sum()/w[mm].sum():.1f} %, from the inlet side {100*w[mm&(st==2)].sum()/w[mm].sum():.1f} %")
