"""Upward (toward +Z) and downward volume flow by radius band on planes z = const, own probe (value of the containing cell) on a fine polar grid."""
import numpy as np, vtk, json, mylib as L
vtk.vtkObject.GlobalWarningDisplayOff()
CFM=L.CFM; nr,nth=572,720; rmax=0.1430
r=(np.arange(nr)+0.5)/nr*rmax; th=(np.arange(nth)+0.5)/nth*2*np.pi; Rg,Tg=np.meshgrid(r,th,indexing='ij'); dA=(rmax/nr)*(2*np.pi/nth)*Rg
bands=[(0,0.040),(0.040,0.0954),(0.0954,0.1054),(0.1054,0.110),(0.110,0.1143)]
print('upward flow / downward flow in CFM by radius band (mm); "mean" columns: flow of the circumferential-mean velocity')
print('  z mm |   0-40      |  40-95.4     | 95.4-105.4   | 105.4-110    | 110-114.3    | total up  down   net | r where mean uz changes sign | mean-flow return outside it')
out=[]
for zmm in [4,2,0,-2,-5,-8,-10,-12,-15,-18,-21,-25,-30,-34,-36,-38,-39,-40,-42,-45,-50,-60]:
    X=np.c_[(Rg*np.cos(Tg)).ravel(),(Rg*np.sin(Tg)).ravel(),np.full(Rg.size,zmm*1e-3+1e-7)]
    s=L.sample(X); uz=np.where(s['valid'],s['Uc'][:,2],0.0).reshape(Rg.shape); q=uz*dA
    row=[]; txt=''
    for lo,hi in bands:
        m=(r>=lo)&(r<hi); up=q[m][q[m]>0].sum()*CFM; dn=-q[m][q[m]<0].sum()*CFM; row.append((up,dn)); txt+=f" {up:5.1f}/{dn:6.1f} |"
    mb=r<L.R_BORE; up=q[mb][q[mb]>0].sum()*CFM; dn=-q[mb][q[mb]<0].sum()*CFM
    qm=q.sum(1)                                   # flow of each ring of radius r (mean around the circle)
    cum=np.cumsum(-qm)*CFM                        # downward flow inside radius r
    k=np.argmax(cum[mb]); ret=cum[mb][k]-cum[mb][-1]
    print(f"{zmm:6.1f} |{txt} {up:5.1f} {dn:6.1f} {dn-up:6.1f} | {r[k]*1e3:6.1f} mm | {ret:5.1f}")
    out.append(dict(z_mm=zmm,bands=[dict(r_mm=[lo*1e3,hi*1e3],up=round(float(a),2),down=round(float(b),2)) for (lo,hi),(a,b) in zip(bands,row)],up=round(float(up),2),down=round(float(dn),2),r_max_cum_mm=round(float(r[k]*1e3),1),mean_return=round(float(ret),2)))
json.dump(out,open('c12_bands.json','w'),indent=1)
