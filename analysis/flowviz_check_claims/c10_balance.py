"""Claim 1: volume flow through a disc of the bore radius, split by direction. Own methods:
 A  plane cut through the mesh cells (vtkCutter), each cut polygon carries the value of its cell: exact integral of the cell values
 B  fine polar grid, value of the containing cell (probe)
 C  fine polar grid, value interpolated from the mesh points (probe)"""
import numpy as np, vtk, json, mylib as L
vtk.vtkObject.GlobalWarningDisplayOff()
from vtk.util.numpy_support import vtk_to_numpy as v2n
g=L.grid(); CFM=L.CFM
def cut(z):
    pl=vtk.vtkPlane(); pl.SetOrigin(0,0,z); pl.SetNormal(0,0,1)
    c=vtk.vtkCutter(); c.SetInputData(g); c.SetCutFunction(pl); c.GenerateTrianglesOff(); c.Update()
    tri=vtk.vtkTriangleFilter(); tri.SetInputConnection(c.GetOutputPort()); tri.Update(); o=tri.GetOutput()
    P=v2n(o.GetPoints().GetData()).astype(float); T=v2n(o.GetPolys().GetConnectivityArray()).reshape(-1,3)
    Uc=v2n(o.GetCellData().GetArray('U_cell')); a,b,c_=P[T[:,0]],P[T[:,1]],P[T[:,2]]
    A=0.5*np.abs(np.cross(b-a,c_-a)[:,2]); cen=(a+b+c_)/3
    return cen,A,Uc
def splitA(z,rmax=L.R_BORE):
    cen,A,Uc=cut(z); r=np.hypot(cen[:,0],cen[:,1]); m=r<rmax; q=Uc[m,2]*A[m]
    return dict(down=-q[q<0].sum()*CFM, back=q[q>0].sum()*CFM, net=-q.sum()*CFM, area=A[m].sum(), r=r[m], q=q)
def polar(z,rmax=L.R_BORE,nr=400,nth=720):
    r=(np.arange(nr)+0.5)/nr*rmax; th=(np.arange(nth)+0.5)/nth*2*np.pi; Rg,Tg=np.meshgrid(r,th,indexing='ij')
    X=np.c_[(Rg*np.cos(Tg)).ravel(),(Rg*np.sin(Tg)).ravel(),np.full(Rg.size,z)]
    s=L.sample(X); dA=(rmax/nr)*(2*np.pi/nth)*Rg.ravel(); v=s['valid']
    out={}
    for key,nm in (('Uc','B'),('Up','C')):
        q=np.where(v,s[key][:,2],0)*dA; out[nm]=dict(down=-q[q<0].sum()*CFM, back=q[q>0].sum()*CFM, net=-q.sum()*CFM)
    out['uz']=np.where(v,s['Uc'][:,2],np.nan).reshape(Rg.shape); out['r']=r; out['dA']=dA.reshape(Rg.shape); out['valid_area']=float(dA[v].sum())
    return out
res=[]
print('  z mm | A: down  back   net | B: down  back   net | C: down  back   net | fluid area cm2 (A)')
for zmm in [4.0,-35,-36,-37,-38,-39,-39.1,-40,-41,-42,-43,-44,-45,-50,-60]:
    z=zmm*1e-3+1e-7; a=splitA(z); p=polar(z)
    print(f"{zmm:6.1f} | {a['down']:7.1f} {a['back']:5.1f} {a['net']:6.1f} | {p['B']['down']:7.1f} {p['B']['back']:5.1f} {p['B']['net']:6.1f} | {p['C']['down']:7.1f} {p['C']['back']:5.1f} {p['C']['net']:6.1f} | {a['area']*1e4:7.1f}")
    res.append(dict(z_mm=zmm, A={k:round(float(a[k]),2) for k in ('down','back','net')}, B={k:round(float(v),2) for k,v in p['B'].items()}, C={k:round(float(v),2) for k,v in p['C'].items()}))
# z = -39: where is the back flow in radius?
a=splitA(-0.039); r=a['r']; q=a['q']
print('\nz=-39 mm, method A: back flow (toward +Z) and down flow by radius band, CFM')
for lo,hi in [(0,0.040),(0.040,0.090),(0.090,0.0954),(0.0954,0.1054),(0.1054,0.1143)]:
    m=(r>=lo)&(r<hi); print(f"  r {lo*1e3:5.1f}-{hi*1e3:5.1f} mm: back {q[m&(q>0)].sum()*CFM:6.2f}  down {-q[m&(q<0)].sum()*CFM:7.2f}  net down {-q[m].sum()*CFM:7.2f}")
bk=q>0; o=np.argsort(r[bk]); cs=np.cumsum(q[bk][o])/q[bk].sum()
print('  back flow: radius below which 5/25/50/75/95 % of it passes (mm):',[round(float(np.interp(f,cs,r[bk][o])*1e3),1) for f in (0.05,0.25,0.5,0.75,0.95)])
print('  share of the back flow inside the tip radius 105.4 mm: %.3f, in the gap 105.4-114.3: %.3f'%(q[bk&(r<L.R_TIP)].sum()/q[bk].sum(), q[bk&(r>=L.R_TIP)].sum()/q[bk].sum()))
# circumferential mean of uz vs r at z=-39 (probe, containing cell)
p=polar(-0.039); m=np.nanmean(p['uz'],axis=1); rr=p['r']; i=np.where((m[:-1]*m[1:]<0)&(rr[:-1]>0.045))[0]
print('  mean axial velocity changes sign at r =',[round(float(rr[k]*1e3),1) for k in i],'mm')
json.dump(res,open('c10_balance.json','w'),indent=1)
