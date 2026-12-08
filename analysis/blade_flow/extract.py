"""Read one stored OpenFOAM run (decomposed, 4 processors) and write its internal mesh with cell AND point data
(U, p, k, nut) as a .vtu, for slicing.

  python3 analysis/blade_flow/extract.py ring_cw_h077 800   ->  analysis/blade_flow/work/ring_cw_h077/grid.vtu
"""
import os, sys, time
import vtk

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
run, t = sys.argv[1], float(sys.argv[2])
src = os.path.join(ROOT, "analysis", "cfd", "runs", run)
out = os.path.join(HERE, "work", run); case = os.path.join(out, "case"); os.makedirs(case, exist_ok=True)
for d in ["system", "constant"] + [f"processor{i}" for i in range(4)]:
    link = os.path.join(case, d)
    if not os.path.islink(link):
        os.symlink(os.path.join(src, d), link)
open(os.path.join(case, "case.foam"), "w").close()
t0 = time.time()
r = vtk.vtkPOpenFOAMReader(); r.SetFileName(os.path.join(case, "case.foam")); r.SetCaseType(0); r.UpdateInformation()
r.DisableAllPatchArrays(); r.SetPatchArrayStatus("internalMesh", 1)
r.DisableAllCellArrays()
for n in ["U", "p", "k", "nut"]:
    r.SetCellArrayStatus(n, 1)
r.CreateCellToPointOn(); r.UpdateTimeStep(t); r.Update()
g = r.GetOutput().GetBlock(0)
print("read", round(time.time() - t0, 1), "s,", g.GetNumberOfCells(), "cells")
w = vtk.vtkXMLUnstructuredGridWriter(); w.SetFileName(os.path.join(out, "grid.vtu")); w.SetInputData(g)
w.SetDataModeToAppended(); w.Write()
print("wrote", os.path.join(out, "grid.vtu"), round(time.time() - t0, 1), "s")
