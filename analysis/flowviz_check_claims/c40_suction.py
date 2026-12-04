"""Claim 3: does the air follow the blades between the hub and r = 95 mm?
The velocity relative to the wheel W = U - omega x r is sampled a small distance off each wall triangle of the blades (own probe:
value of the containing cell).  The chordwise direction t lies in the blade surface on the cylinder r = const and points from the
leading edge (the edge ahead in the sense of rotation) to the trailing edge.  W.t < 0 means the air near the wall runs backward."""
import numpy as np, json, vtk, mylib as L
vtk.vtkObject.GlobalWarningDisplayOff()
B=np.load('blade_tri.npz'); lab=B['lab']; cen=B['cen']; nf=-B['nh']; area=B['area']       # nf: unit normal into the fluid
r=np.hypot(cen[:,0],cen[:,1]); th=np.arctan2(cen[:,1],cen[:,0]); er=np.c_[np.cos(th),np.sin(th),0*th]; et=np.c_[-np.sin(th),np.cos(th),0*th]
t=np.cross(nf,er); t/=np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-12); t*=np.where((t*et).sum(1)>0,-1,1)[:,None]   # toward -theta = toward the trailing edge
face=np.where(nf[:,2]>0.5,'S',np.where(nf[:,2]<-0.5,'P','E'))     # S: looks toward +Z (inlet side, suction face); P: looks toward -Z; E: edges
print('area cm2: suction-side faces %.1f, pressure-side faces %.1f, edges %.1f'%tuple(area[face==c].sum()*1e4 for c in 'SPE'))
# chord position of each triangle: 0 at the leading edge, 1 at the trailing edge (per blade and 1 mm radius bin)
xc=np.full(len(cen),np.nan)
for k in range(6):
    m=lab==k; th0=np.arctan2(np.sin(th[m]).mean(),np.cos(th[m]).mean()); d=(th[m]-th0+np.pi)%(2*np.pi)-np.pi
    rb=np.floor(r[m]*1e3).astype(int); x=np.full(m.sum(),np.nan)
    for b in np.unique(rb):
        j=rb==b; lo,hi=d[j].min(),d[j].max(); x[j]=(hi-d[j])/max(hi-lo,1e-9)
    xc[m]=x
bands=[(40,50),(50,60),(60,70),(70,80),(80,90),(90,95),(95,100),(100,105.4)]
res={}
for dist in (0.3e-3,0.5e-3,1.0e-3,2.0e-3):
    X=cen+dist*nf; s=L.sample(X); v=s['valid']
    out={}
    for key in ('Uc','Up'):
        W=s[key].astype(float).copy(); W[:,0]+=L.OMEGA*X[:,1]; W[:,1]-=L.OMEGA*X[:,0]
        wt=(W*t).sum(1); wr=(W*er).sum(1); wn=(W*nf).sum(1); sp=np.linalg.norm(W,axis=1)
        out[key]=(wt,wr,sp)
    wt,wr,sp=out['Uc']
    print(f"\n=== {dist*1e3:.1f} mm off the wall, value of the containing cell; points in the fluid: {v.mean()*100:.1f} % ===")
    for fc,name in (('S','face looking toward +Z (suction side)'),('P','face looking toward -Z (pressure side)')):
        print(' ',name); print('   radius band   area cm2  backward share  (below -0.5 m/s)  (below -1 m/s) | same with point-interpolated values | median chordwise speed m/s | share with |radial| > |chordwise|')
        rows=[]
        for lo,hi in bands+[(40,95),(40,105.4)]:
            m=(face==fc)&v&(r*1e3>=lo)&(r*1e3<hi); A=area[m].sum()
            f0=area[m&(wt<0)].sum()/A; f1=area[m&(wt<-0.5)].sum()/A; f2=area[m&(wt<-1.0)].sum()/A; fp=area[m&(out['Up'][0]<0)].sum()/A
            fr=area[m&(np.abs(wr)>np.abs(wt))].sum()/A
            print(f"   {lo:5.1f}-{hi:5.1f}   {A*1e4:7.2f}   {100*f0:6.1f} %      {100*f1:6.1f} %       {100*f2:6.1f} %   | {100*fp:6.1f} %  | {np.median(wt[m]):6.2f} | {100*fr:5.1f} %")
            rows.append(dict(r_mm=[lo,hi],area_cm2=round(float(A*1e4),2),backward_pct=round(float(100*f0),1),below_m05_pct=round(float(100*f1),1),below_m1_pct=round(float(100*f2),1),radial_dominant_pct=round(float(100*fr),1)))
        res[f"{fc}_{dist*1e3:.1f}mm"]=rows
        # where along the chord is the backward flow, hub to 95 mm?
        m=(face==fc)&v&(r*1e3>=40)&(r*1e3<95)
        txt=[]
        for a,b in [(0,0.05),(0.05,0.2),(0.2,0.4),(0.4,0.6),(0.6,0.8),(0.8,0.95),(0.95,1.0001)]:
            mm=m&(xc>=a)&(xc<b); txt.append(f"{a:.2f}-{b:.2f}: {100*area[mm&(wt<0)].sum()/max(area[mm].sum(),1e-12):.0f} %")
        print('   backward share by chord position (0 = leading edge), hub to 95 mm:  '+';  '.join(txt))
    if abs(dist-1.0e-3)<1e-9: np.savez('suction_1mm.npz',wt=wt,wr=wr,sp=sp,valid=v,face=face,r=r,xc=xc,area=area,lab=lab,cen=cen)
json.dump(res,open('c40_suction.json','w'),indent=1)
