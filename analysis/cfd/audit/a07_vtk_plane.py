#!/usr/bin/env python3
"""Audit step: third, fully independent flow-rate evaluation with VTK: read the decomposed case with vtkPOpenFOAMReader,
sample Uz (cell data, nearest cell centre) on a dense polar grid on planes z = const inside the opening (r < 0.1143) and integrate.
Usage: a07_vtk_plane.py <run> ; works on a link farm under audit/view_<run> (the stored run is not touched)."""
import sys, os, json, numpy as np, vtk
from vtk.util.numpy_support import vtk_to_numpy
CFD = "/home/user/fan-impeller-cad/analysis/cfd"
run = sys.argv[1]
view = f"{CFD}/audit/view_{run}"
os.makedirs(view, exist_ok=True)
for i in range(4):
    if not os.path.exists(f"{view}/processor{i}"):
        os.symlink(f"{CFD}/runs/{run}/processor{i}", f"{view}/processor{i}")
if not os.path.exists(f"{view}/system"):
    os.makedirs(f"{view}/system")
    for f in ("controlDict", "fvSchemes", "fvSolution", "decomposeParDict"):
        s = open(f"{CFD}/runs/{run}/system/{f}").read()
        if f == "controlDict":
            s = s[:s.index("functions")]          # no function objects needed
        open(f"{view}/system/{f}", "w").write(s)
open(f"{view}/a.foam", "w").close()
rd = vtk.vtkPOpenFOAMReader()
rd.SetFileName(f"{view}/a.foam"); rd.SetCaseType(0); rd.CreateCellToPointOff()
rd.UpdateInformation()
ts = rd.GetTimeValues(); tlast = max(ts.GetValue(i) for i in range(ts.GetNumberOfTuples()))
rd.DisableAllPatchArrays(); rd.SetPatchArrayStatus("internalMesh", 1)
rd.DisableAllCellArrays(); rd.SetCellArrayStatus("U", 1)
rd.UpdateTimeStep(tlast); rd.Update()
app = vtk.vtkAppendFilter()
it = rd.GetOutput().NewIterator(); it.InitTraversal(); n = 0
while not it.IsDoneWithTraversal():
    app.AddInputData(it.GetCurrentDataObject()); n += 1; it.GoToNextItem()
app.Update(); ug = app.GetOutput()
print("time", tlast, "blocks", n, "cells", ug.GetNumberOfCells())
res = dict(run=run, time=float(tlast), cells=int(ug.GetNumberOfCells()), planes={})
# vtkCutter cannot cut the polyhedral cells of this mesh (VTK 9.6 warns "non-manifold triangulation" and drops them),
# so the plane integral is taken by sampling: Uz of the cell whose centre is nearest to each point of a dense polar grid.
from scipy.spatial import cKDTree
cc = vtk.vtkCellCenters(); cc.SetInputData(ug); cc.Update()
ctr = vtk_to_numpy(cc.GetOutput().GetPoints().GetData()).astype(float)
U = vtk_to_numpy(ug.GetCellData().GetArray("U"))
tree = cKDTree(ctr)
nr, nt = 600, 1440
rr = (np.arange(nr) + 0.5) / nr * 0.1143
tt = (np.arange(nt) + 0.5) / nt * 2 * np.pi
R, T = np.meshgrid(rr, tt, indexing="ij")
dA = (0.1143 / nr) * (2 * np.pi / nt) * R
for z in (0.0041, 0.0030, 0.0020, -0.0391, -0.0380, -0.0365):
    pts = np.c_[(R * np.cos(T)).ravel(), (R * np.sin(T)).ravel(), np.full(R.size, z)]
    d, idx = tree.query(pts)
    uz = U[idx, 2].reshape(R.shape)
    q = float((uz * dA).sum())
    res["planes"][f"{z:+.4f}"] = dict(Q_m3s=q, cfm=q * 2118.88, area_m2=float(dA.sum()), max_dist_to_cell_centre_mm=float(d.max() * 1e3),
                                     Uz_min=float(uz.min()), Uz_max=float(uz.max()),
                                     Q_toward_minusZ=float((np.minimum(uz, 0) * dA).sum()), Q_toward_plusZ=float((np.maximum(uz, 0) * dA).sum()))
    print(f"z={z:+.4f} m: Q = {q:+.5f} m3/s = {q*2118.88:+.1f} CFM  (disc r<114.3 mm, area {dA.sum():.5f} m2; -Z part {res['planes'][f'{z:+.4f}']['Q_toward_minusZ']:+.4f}, +Z part {res['planes'][f'{z:+.4f}']['Q_toward_plusZ']:+.4f})")
json.dump(res, open(f"{CFD}/audit/a07_{run}.json", "w"), indent=1)
