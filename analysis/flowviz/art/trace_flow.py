#!/usr/bin/env python3
"""Air paths for the animation: the same seeds as trace_strokes.py, but each path is kept long (up to 0.55 m either
side of its seed) together with its integration time, so brush strokes can travel along it at the air's own speed.
Writes work/flow_paths.npz (points in mm, time in s)."""
import os, math, time
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy as v2n, numpy_to_vtk as n2v

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, "work"); os.makedirs(WORK, exist_ok=True)
OMEGA = 130.899694
rng = np.random.default_rng(7)
rd = vtk.vtkXMLUnstructuredGridReader(); rd.SetFileName(os.path.join(HERE, "..", "work", "grid.vtu")); rd.Update(); g = rd.GetOutput()
pts = v2n(g.GetPoints().GetData()).astype(np.float64); U = v2n(g.GetPointData().GetArray("U")).astype(np.float64)
W = U.copy(); W[:, 0] += OMEGA * pts[:, 1]; W[:, 1] -= OMEGA * pts[:, 0]
a = n2v(W, deep=1); a.SetName("W"); g.GetPointData().AddArray(a); g.GetPointData().SetActiveVectors("W")
GROUPS = [
    (60, (0.012, 0.075), (0.035, 0.200), "column_top", (0.45, 1.0)),
    (110, (0.100, 0.170), (0.006, 0.110), "inflow", (0.25, 0.6)),
    (40, (0.045, 0.100), (0.004, 0.030), "upper", (0.6, 1.2)),
    (72, (0.035, 0.105), (-0.300, -0.040), "jet", (0.5, 1.2)),
    (85, (0.003, 0.032), (-0.300, 0.185), "core", (0.8, 1.8)),
]
seeds, grp, tr = [], [], []
for n, (r0, r1), (z0, z1), name, (t0_, t1_) in GROUPS:
    r = np.sqrt(rng.uniform(r0 ** 2, r1 ** 2, n)); th = rng.uniform(0, 2 * np.pi, n); z = rng.uniform(z0, z1, n)
    seeds += list(np.c_[r * np.cos(th), r * np.sin(th), z]); grp += [name] * n; tr += list(rng.uniform(t0_, t1_, n))
seeds = np.array(seeds)


def trace(direction):
    sp = vtk.vtkPolyData(); vp = vtk.vtkPoints()
    for s in seeds: vp.InsertNextPoint(*s)
    sp.SetPoints(vp)
    st = vtk.vtkStreamTracer(); st.SetInputData(g); st.SetSourceData(sp)
    st.SetIntegratorTypeToRungeKutta45(); st.SetIntegrationStepUnit(vtk.vtkStreamTracer.CELL_LENGTH_UNIT)
    st.SetInitialIntegrationStep(0.2); st.SetMinimumIntegrationStep(0.02); st.SetMaximumIntegrationStep(0.4)
    st.SetMaximumError(1e-5); st.SetMaximumPropagation(1.2); st.SetMaximumNumberOfSteps(40000); st.SetTerminalSpeed(1e-3)
    (st.SetIntegrationDirectionToForward if direction > 0 else st.SetIntegrationDirectionToBackward)()
    st.Update(); o = st.GetOutput()
    P = v2n(o.GetPoints().GetData()).astype(np.float64); T = v2n(o.GetPointData().GetArray("IntegrationTime")).astype(np.float64)
    sid = v2n(o.GetCellData().GetArray("SeedIds"))
    conn = v2n(o.GetLines().GetConnectivityArray()); off = v2n(o.GetLines().GetOffsetsArray())
    return {int(sid[c]): (P[conn[off[c]:off[c + 1]]], T[conn[off[c]:off[c + 1]]]) for c in range(o.GetNumberOfLines())}


t0 = time.time(); fw = trace(+1); bw = trace(-1); print("traced", round(time.time() - t0, 1), "s")
out = {}; k = 0; meta = []
for i, s in enumerate(seeds):
    parts = []
    if i in bw:
        P, T = bw[i]; parts.append((P[::-1], T[::-1]))
    if i in fw:
        P, T = fw[i]; parts.append((P[1:] if parts else P, T[1:] if parts else T))
    if not parts: continue
    P = np.concatenate([q[0] for q in parts]); T = np.concatenate([q[1] for q in parts])
    i0 = int(np.argmin(np.abs(T)))
    sarc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; sarc -= sarc[i0]
    R = np.hypot(P[:, 0], P[:, 1])
    ok = (P[:, 2] < 0.215) & (P[:, 2] > -0.335) & (R < 0.20) & (np.abs(sarc) < 0.55)
    lo = hi = i0
    while lo > 0 and ok[lo - 1]: lo -= 1
    while hi < len(P) - 1 and ok[hi + 1]: hi += 1
    P, T = P[lo:hi + 1], T[lo:hi + 1]
    if len(P) < 5 or np.linalg.norm(np.diff(P, axis=0), axis=1).sum() < 0.06: continue
    out[f"p{k}"] = P * 1000.0; out[f"t{k}"] = T - T[0]
    meta.append((grp[i], tr[i], float(np.hypot(*s[:2]) * 1000), float(T[-1] - T[0]))); k += 1
np.savez(os.path.join(WORK, "flow_paths.npz"), n=k, groups=np.array([m[0] for m in meta]), turns=np.array([m[1] for m in meta]),
         rseed=np.array([m[2] for m in meta]), tspan=np.array([m[3] for m in meta]), **out)
ts = np.array([m[3] for m in meta]); print(k, "paths; time span s", np.percentile(ts, [5, 50, 95]).round(3))
