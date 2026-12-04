"""Read the stored solution (ring_ccw_h077, iteration 500) and save what the flow pictures need as numpy arrays."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.makedirs(os.path.join(HERE, "work"), exist_ok=True); os.chdir(os.path.join(HERE, "work"))   # bulk files live in work/ (not in git)
import vtk, time, numpy as np, sys
from vtk.util.numpy_support import vtk_to_numpy as v2n, numpy_to_vtk as n2v
OMEGA = 130.899694
t0=time.time()
r=vtk.vtkPOpenFOAMReader()
r.SetFileName('case/case.foam'); r.SetCaseType(0); r.UpdateInformation()
r.DisableAllPatchArrays()
PATCHES=['rotorBlades','rotorHub','rotorCap','baffleRing','baffleWall']
r.SetPatchArrayStatus('internalMesh',1)
for n in PATCHES: r.SetPatchArrayStatus('patch/'+n,1)
r.DisableAllCellArrays()
for n in ['U','p','k','nut']: r.SetCellArrayStatus(n,1)
r.CreateCellToPointOn(); r.CacheMeshOn()
r.UpdateTimeStep(500.0); r.Update()
out=r.GetOutput()
grid=out.GetBlock(0)
bnd=out.GetBlock(1)
print('read', round(time.time()-t0,1),'s', grid.GetNumberOfCells(),'cells')
# cell centres
# cell centre = mean of the cell's points (vtkCellCenters misplaces part of the polyhedral cells)
_p=v2n(grid.GetPoints().GetData()).astype(np.float64); _conn=v2n(grid.GetCells().GetConnectivityArray()); _off=v2n(grid.GetCells().GetOffsetsArray())
_n=np.diff(_off); _cid=np.repeat(np.arange(len(_n)),_n)
C=np.stack([np.bincount(_cid,weights=_p[_conn,k],minlength=len(_n))/_n for k in range(3)],axis=1)
assert np.abs(C).max()<1.0, 'cell centre outside the mesh'
cd=grid.GetCellData()
U=v2n(cd.GetArray('U')).astype(np.float64); p=v2n(cd.GetArray('p')).astype(np.float64)
k=v2n(cd.GetArray('k')).astype(np.float64); nut=v2n(cd.GetArray('nut')).astype(np.float64)
# cell volumes -> size
cs=vtk.vtkCellSizeFilter(); cs.SetInputData(grid); cs.ComputeVolumeOn(); cs.ComputeAreaOff(); cs.ComputeLengthOff(); cs.ComputeVertexCountOff(); cs.Update()
V=v2n(cs.GetOutput().GetCellData().GetArray('Volume')).astype(np.float64)
print('volume sum', V.sum(), 'min h', np.cbrt(V.min()), 'max h', np.cbrt(V.max()))
np.savez('field.npz', C=C, U=U, p=p, k=k, nut=nut, V=V)
# patches
P={}
for i in range(bnd.GetNumberOfBlocks()):
    nm=bnd.GetMetaData(i).Get(vtk.vtkCompositeDataSet.NAME()); b=bnd.GetBlock(i)
    tri=vtk.vtkTriangleFilter(); tri.SetInputData(b); tri.Update(); tb=tri.GetOutput()
    pts=v2n(tb.GetPoints().GetData()).astype(np.float64)
    polys=v2n(tb.GetPolys().GetConnectivityArray()).reshape(-1,3)
    pp=v2n(tb.GetCellData().GetArray('p')) if tb.GetCellData().GetArray('p') else None
    P[nm+'_pts']=pts; P[nm+'_tri']=polys
    if pp is not None: P[nm+'_p']=pp
    print(nm, pts.shape, polys.shape, 'bounds', pts.min(0).round(4), pts.max(0).round(4), None if pp is None else (pp.min(), pp.max()))
np.savez('patches.npz', **P)
w=vtk.vtkXMLUnstructuredGridWriter(); w.SetFileName('grid.vtu'); w.SetInputData(grid); w.SetDataModeToAppended(); w.Write()
print('done', round(time.time()-t0,1),'s')
