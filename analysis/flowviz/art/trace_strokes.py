#!/usr/bin/env python3
"""Air paths for the vortex picture: streamlines of the velocity relative to the impeller (W = U - omega x r) from the
stored simulation (../work/grid.vtu), traced from seeds spread through the flow, then cut into strokes of about one
turn around the axis, centred on each seed.  Writes work/strokes.npz (polylines in mm)."""
import os, sys, math, time
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy as v2n, numpy_to_vtk as n2v

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work"); os.makedirs(WORK, exist_ok=True)
OMEGA = 130.899694
rng = np.random.default_rng(7)

rd = vtk.vtkXMLUnstructuredGridReader(); rd.SetFileName(os.path.join(HERE, "..", "work", "grid.vtu")); rd.Update()
g = rd.GetOutput()
pts = v2n(g.GetPoints().GetData()).astype(np.float64); U = v2n(g.GetPointData().GetArray("U")).astype(np.float64)
W = U.copy(); W[:, 0] += OMEGA * pts[:, 1]; W[:, 1] -= OMEGA * pts[:, 0]
a = n2v(W, deep=1); a.SetName("W"); g.GetPointData().AddArray(a); g.GetPointData().SetActiveVectors("W")

# seeds (m): (count, r range, z range, group, turns per stroke)
GROUPS = [
    (60, (0.012, 0.075), (0.035, 0.200), "column_top", (0.45, 1.0)),   # tight coils above the wheel
    (110, (0.100, 0.170), (0.006, 0.110), "inflow", (0.25, 0.6)),      # outer air sweeping in toward the blades
    (40, (0.045, 0.100), (0.004, 0.030), "upper", (0.6, 1.2)),        # just above the blades
    (72, (0.035, 0.105), (-0.300, -0.040), "jet", (0.5, 1.2)),        # the swirling jet below the wheel
    (85, (0.003, 0.032), (-0.300, 0.185), "core", (0.8, 1.8)),        # near the axis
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
    st.SetMaximumError(1e-5); st.SetMaximumPropagation(2.0); st.SetMaximumNumberOfSteps(40000); st.SetTerminalSpeed(1e-3)
    (st.SetIntegrationDirectionToForward if direction > 0 else st.SetIntegrationDirectionToBackward)()
    st.Update(); o = st.GetOutput()
    P = v2n(o.GetPoints().GetData()).astype(np.float64)
    sid = v2n(o.GetCellData().GetArray("SeedIds"))
    conn = v2n(o.GetLines().GetConnectivityArray()); off = v2n(o.GetLines().GetOffsetsArray())
    return {int(sid[c]): P[conn[off[c]:off[c + 1]]] for c in range(o.GetNumberOfLines())}


t0 = time.time(); fw = trace(+1); bw = trace(-1); print("traced", round(time.time() - t0, 1), "s")


def turn_walk(P, budget):
    """Walk along P (starting at P[0]) until the angle swept about the axis reaches `budget` rad; return the points."""
    th = np.unwrap(np.arctan2(P[:, 1], P[:, 0]))
    sw = np.abs(th - th[0])
    k = np.searchsorted(np.maximum.accumulate(sw), budget)
    # also stop at 0.75 m of path, and when the path leaves the picture
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    out = np.nonzero((s > 0.75) | (P[:, 2] > 0.215) | (P[:, 2] < -0.335) | (np.hypot(P[:, 0], P[:, 1]) > 0.20))[0]
    end = min(k, out[0] if len(out) else len(P))
    return P[:max(end, 2)]


strokes, groups = [], []
for i, s in enumerate(seeds):
    if i not in fw and i not in bw: continue
    turns = tr[i] * 2 * np.pi
    f = rng.uniform(0.3, 0.7)                     # share of the stroke ahead of the seed
    A = turn_walk(fw[i], turns * f) if i in fw else s[None]
    B = turn_walk(bw[i], turns * (1 - f)) if i in bw else s[None]
    P = np.concatenate([B[::-1], A[1:]])
    L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
    if L < 0.04: continue
    strokes.append(P * 1000.0); groups.append(grp[i])
print(len(strokes), "strokes; lengths mm", np.percentile([np.linalg.norm(np.diff(p, axis=0), axis=1).sum() for p in strokes], [5, 50, 95]).round(0))
np.savez(os.path.join(WORK, "strokes.npz"), n=len(strokes), groups=np.array(groups), **{f"s{i}": p for i, p in enumerate(strokes)})
