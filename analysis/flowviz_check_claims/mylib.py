"""Own sampling of the stored solution (grid.vtu): no code from analysis/flowviz is used.
Sampler: for each query point the cell that contains it is found with a VTK static cell locator (vtkProbeFilter);
returned are the value of that cell (the finite-volume value, piecewise constant) and the value interpolated from the
mesh points (point data written by the OpenFOAM reader)."""
import numpy as np, vtk
from vtk.util.numpy_support import vtk_to_numpy as v2n, numpy_to_vtk as n2v
OMEGA=130.899694; CFM=2118.88
R_TIP=0.1054; R_BORE=0.1143; R_HUB=0.040
MRF_R, MRF_Z0, MRF_Z1 = 0.110, -0.038, 0.003          # rotating zone of the run (mesh_h077 snappyHexMeshDict: mrfCyl)
GRID='../flowviz/work/grid.vtu'
_g=None
def grid():
    global _g
    if _g is None:
        rd=vtk.vtkXMLUnstructuredGridReader(); rd.SetFileName(GRID); rd.Update(); g=rd.GetOutput()
        cd=g.GetCellData(); pd=g.GetPointData()
        for nm in ('U','p'):
            a=cd.GetArray(nm); b=vtk.vtkDoubleArray(); b.DeepCopy(a); b.SetName(nm+'_cell'); cd.AddArray(b)
        ids=n2v(np.arange(g.GetNumberOfCells(),dtype=np.int64),deep=1); ids.SetName('cellid'); cd.AddArray(ids)
        for nm in ('U','p','k','nut'): cd.RemoveArray(nm)
        for nm in ('k','nut'): pd.RemoveArray(nm)
        _g=g
    return _g
_probe=None
def sample(X):
    """X (n,3) in metres -> dict(valid, cell, Uc, pc, Up, pp)"""
    global _probe
    X=np.ascontiguousarray(X,dtype=np.float64)
    pp=vtk.vtkPolyData(); vp=vtk.vtkPoints(); vp.SetData(n2v(X,deep=1)); pp.SetPoints(vp)
    if _probe is None:
        _probe=vtk.vtkProbeFilter(); _probe.SetSourceData(grid()); _probe.SetCellLocatorPrototype(vtk.vtkStaticCellLocator())
        _probe.PassCellArraysOff(); _probe.PassPointArraysOff()
    _probe.SetInputData(pp); _probe.Update(); o=_probe.GetOutput().GetPointData()
    val=v2n(o.GetArray(_probe.GetValidPointMaskArrayName())).astype(bool)
    return dict(valid=val, cell=v2n(o.GetArray('cellid')).copy(), Uc=v2n(o.GetArray('U_cell')).copy(), pc=v2n(o.GetArray('p_cell')).copy(),
                Up=v2n(o.GetArray('U')).copy(), pp=v2n(o.GetArray('p')).copy())
def cell_centres():
    g=grid(); pts=v2n(g.GetPoints().GetData()).astype(np.float64)
    conn=v2n(g.GetCells().GetConnectivityArray()); off=v2n(g.GetCells().GetOffsetsArray())
    n=np.diff(off); cid=np.repeat(np.arange(len(n)),n)
    return np.stack([np.bincount(cid,weights=pts[conn,k],minlength=len(n))/n for k in range(3)],axis=1)
def in_mrf(X):
    r=np.hypot(X[:,0],X[:,1]); return (r<MRF_R)&(X[:,2]>MRF_Z0)&(X[:,2]<MRF_Z1)
def cyl(X,Uv):
    th=np.arctan2(X[:,1],X[:,0]); c,s=np.cos(th),np.sin(th)
    return Uv[:,0]*c+Uv[:,1]*s, -Uv[:,0]*s+Uv[:,1]*c, Uv[:,2]
