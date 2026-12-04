"""Where does the air go that moves back toward +Z through z = -39 mm?  Analysis of the forward traces."""
import numpy as np, sys, json
name=sys.argv[1] if len(sys.argv)>1 else 'trace_hybrid_Up_fwd.npz'
D=np.load(name); P=D['path'].astype(float); w=D['w']; st=D['status']; n=P.shape[1]
R=np.hypot(P[...,0],P[...,1]); Z=P[...,2]; T=P[...,3]; RT=0.1054; tot=w.sum()
def first_cross(z0,up=True,start=None):
    """radius and step index at the first crossing of z0 (upward or downward) after step 'start' per parcel"""
    rr=np.full(n,np.nan); ii=np.full(n,-1)
    for j in range(n):
        z=Z[:,j]; k=np.where(np.isfinite(z))[0]; s0=0 if start is None else max(start[j],0)
        a=z[s0:k[-1]]; b=z[s0+1:k[-1]+1]
        c=np.where((a<z0)&(b>=z0))[0] if up else np.where((a>z0)&(b<=z0))[0]
        if len(c): i=c[0]+s0; f=(z0-z[i])/(z[i+1]-z[i]); rr[j]=R[i,j]+f*(R[i+1,j]-R[i,j]); ii[j]=i
    return rr,ii
zmax=np.nanmax(Z,axis=0); imax=np.nanargmax(np.where(np.isfinite(Z),Z,-9),axis=0); rmax=R[imax,np.arange(n)]
r0=R[0]
print(name,'parcels',n,'flow %.2f CFM'%tot)
print('seed radius: inside the tip radius (r<105.4) %.1f %%, in the gap %.1f %%'%(100*w[r0<RT].sum()/tot,100*w[r0>=RT].sum()/tot))
q=lambda m:f"{w[m].sum():6.2f} CFM = {100*w[m].sum()/tot:5.1f} %"
print('\nhighest point reached:')
for lo,hi,txt in [(-1,-0.030,'stays below z = -30 mm (turns back at once)'),(-0.030,-0.020,'-30 .. -20 mm'),(-0.020,-0.009,'-20 .. -9 mm (reaches the height of the outer blade, not above the tip)'),(-0.009,0.0,'-9 .. 0 mm (above the blade tips, below the top of the blades)'),(0.0,0.005,'0 .. +5 mm (above the blades, inside the ring)'),(0.005,1,'above +5 mm (out of the opening on the inlet side)')]:
    print(f"  {txt:75s}: {q((zmax>=lo)&(zmax<hi))}")
print('  flow-weighted distribution of the highest point (mm): share above z0 ->',{z0:round(float(100*w[zmax>=z0*1e-3].sum()/tot),1) for z0 in (-30,-20,-17,-15,-13,-12,-11,-10,-9,-8,-7,-6,-5,-3,0,3)})
over=zmax>=-0.009
r12,i12=first_cross(-0.012,True)
print('\nparcels that rise above the blade tips (z > -9 mm): '+q(over))
print('   of these, radius where they pass the tip height z = -12 mm on the way up: in the gap r>=105.4: '+q(over&(r12>=RT))+' ; inside the tip radius: '+q(over&(r12<RT)))
print('   percentiles of that radius (mm):',np.round(np.nanpercentile(r12[over]*1e3,[5,25,50,75,95]),1))
# after the top: where do they come down through z=-20 and z=-39 ?
rd20,_=first_cross(-0.020,False,start=imax); rd39,_=first_cross(-0.039,False,start=imax)
print('   they come down through z = -20 mm at radius (mm, percentiles 5/25/50/75/95):',np.round(np.nanpercentile(rd20[over]*1e3,[5,25,50,75,95]),1),' inside the tip radius: '+q(over&(rd20<RT)))
m=np.isfinite(rd39)
print('all parcels: leave downward through z = -39 mm (after their highest point): '+q(m)+'; radius percentiles (mm):',np.round(np.nanpercentile(rd39[m]*1e3,[5,25,50,75,95]),1))
print('   below r = 95.4 mm: '+q(m&(rd39<0.0954))+'; 95.4-105.4: '+q(m&(rd39>=0.0954)&(rd39<RT))+'; in the gap: '+q(m&(rd39>=RT)))
# how often do they come up again through z=-39 after leaving?
nup=np.zeros(n,int)
for j in range(n):
    z=Z[:,j]; k=np.where(np.isfinite(z))[0][-1]; s0=max(imax[j],1); nup[j]=((z[s0:k]<-0.0392)&(z[s0+1:k+1]>=-0.0392)).sum()
print('parcels that come back up through z = -39 mm once more or oftener: '+q(nup>=1))
print('status: left below z=-100 mm '+q(st==1)+'; lost at a wall '+q(st==4)+'; still inside after 0.6 s '+q(st==5))
lost=st==4; 
if lost.any():
    k=np.array([np.where(np.isfinite(Z[:,j]))[0][-1] for j in np.where(lost)[0]]); jj=np.where(lost)[0]
    print('   lost parcels end at r (mm) percentiles',np.round(np.percentile(R[k,jj]*1e3,[5,50,95]),1),' z (mm)',np.round(np.percentile(Z[k,jj]*1e3,[5,50,95]),1))
tt=np.array([np.nanmax(T[:,j]) for j in range(n)]); m=st==1
print('time from the plane until z=-100 mm (ms), flow-weighted percentiles 10/50/90:',[round(float(x*1e3)) for x in np.interp([0.1,0.5,0.9],np.cumsum(w[m][np.argsort(tt[m])])/w[m].sum(),np.sort(tt[m]))])
# by seed region
for lab,mm in (('seeds inside the tip radius',r0<RT),('seeds in the gap',r0>=RT)):
    print(f"{lab}: rise above the tips {100*w[mm&over].sum()/w[mm].sum():.1f} %, highest point median {np.median(zmax[mm])*1e3:.1f} mm, turn back below z=-20: {100*w[mm&(zmax<-0.020)].sum()/w[mm].sum():.1f} %")
json.dump(dict(total=float(tot),over_tip_pct=float(100*w[over].sum()/tot),over_tip_via_gap_pct=float(100*w[over&(r12>=RT)].sum()/tot),over_tip_inside_pct=float(100*w[over&(r12<RT)].sum()/tot),
   below20_pct=float(100*w[zmax<-0.020].sum()/tot),left_down_pct=float(100*w[st==1].sum()/tot)),open(name.replace('.npz','_summary.json'),'w'),indent=1)
