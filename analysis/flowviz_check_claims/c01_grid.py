import numpy as np, vtk, time
from vtk.util.numpy_support import vtk_to_numpy as v2n
t0=time.time()
rd=vtk.vtkXMLUnstructuredGridReader(); rd.SetFileName('../flowviz/work/grid.vtu'); rd.Update(); g=rd.GetOutput()
print('read',time.time()-t0, g.GetNumberOfCells(), g.GetNumberOfPoints())
pts=v2n(g.GetPoints().GetData()); print('pts bounds', pts.min(0), pts.max(0))
ct=v2n(g.GetCellTypesArray()); u,c=np.unique(ct,return_counts=True); print('cell types', dict(zip(u.tolist(),c.tolist())))
print('cell arrays',[g.GetCellData().GetArrayName(i) for i in range(g.GetCellData().GetNumberOfArrays())])
print('point arrays',[g.GetPointData().GetArrayName(i) for i in range(g.GetPointData().GetNumberOfArrays())])
F=np.load('../flowviz/work/field.npz'); C=F['C']; V=F['V']
# my own cell centres: mean of the cell's points
conn=v2n(g.GetCells().GetConnectivityArray()); off=v2n(g.GetCells().GetOffsetsArray())
n=np.diff(off); cid=np.repeat(np.arange(len(n)),n)
Cm=np.zeros((len(n),3)); 
for k in range(3): Cm[:,k]=np.bincount(cid,weights=pts[conn,k],minlength=len(n))/n
d=np.linalg.norm(Cm-C,axis=1); h=np.cbrt(np.abs(V))
print('centre difference / cell size: percentiles', np.percentile(d/h,[50,90,99,99.9,100]))
bad=d>0.5*h; print('cells with centre off by more than half a cell size', bad.sum(), 'types', np.unique(ct[bad],return_counts=True))
print('bad cells: |C| range', np.linalg.norm(C[bad],axis=1).min() if bad.any() else None, np.linalg.norm(C[bad],axis=1).max() if bad.any() else None)
rm=np.hypot(Cm[:,0],Cm[:,1]); zb=Cm[:,2]
near=(rm<0.16)&(zb>-0.08)&(zb<0.03)
print('bad cells near the wheel (r<160mm, -80<z<30):', (bad&near).sum(), 'of', near.sum())
print('V<=0:', (V<=0).sum(), 'V of bad cells sum', V[bad].sum())
np.save('Cm.npy',Cm)
# polyhedra share near the wheel
print('polyhedron cells near the wheel', ((ct==42)&near).sum())
print('mesh point bounds', pts.min(0), pts.max(0))
