#!/usr/bin/env python3
"""Audit step: is the meshed rotor wall (rotorBlades + rotorHub + rotorCap) a CLOSED surface (no holes in the thin blades)?
Every edge of the union of the rotor patch faces must be shared by exactly two faces.  Also exact distance mesh -> STL.
Usage: a08_watertight.py [mesh_h077]"""
import sys, json, numpy as np, trimesh
sys.path.insert(0, "/home/user/fan-impeller-cad/analysis/cfd/audit")
from foamio import Mesh
CFD = "/home/user/fan-impeller-cad/analysis/cfd"
mesh = sys.argv[1] if len(sys.argv) > 1 else "mesh_h077"
edges = {}
pts_all = {}
fc, fn = [], []
nfaces = 0
for ip in range(4):
    m = Mesh(f"{CFD}/{mesh}/processor{ip}")
    for nm in ("rotorBlades", "rotorHub", "rotorCap"):
        s = m.patch(nm)
        for f in range(s.start, s.stop):
            lab = m.lab[m.off[f]:m.off[f + 1]]
            keys = [tuple(np.round(m.pts[l] * 1e9).astype(np.int64)) for l in lab]
            for a, b in zip(keys, keys[1:] + keys[:1]):
                e = (a, b) if a < b else (b, a)
                edges[e] = edges.get(e, 0) + 1
            nfaces += 1
        if nm == "rotorBlades":
            fc.append(m.Cf[s])
cnt = np.array(list(edges.values()))
res = dict(mesh=mesh, rotor_wall_faces=nfaces, edges=int(len(cnt)), edges_used_once=int((cnt == 1).sum()),
           edges_used_twice=int((cnt == 2).sum()), edges_used_more=int((cnt > 2).sum()))
free = np.array([0.5e-9 * (np.array(e[0]) + np.array(e[1])) for e, c in edges.items() if c == 1])
if len(free):
    res["free_edge_midpoints_r_range_mm"] = [float(np.hypot(free[:, 0], free[:, 1]).min() * 1e3), float(np.hypot(free[:, 0], free[:, 1]).max() * 1e3)]
    res["free_edge_midpoints_z_range_mm"] = [float(free[:, 2].min() * 1e3), float(free[:, 2].max() * 1e3)]
fc = np.vstack(fc)
stl = trimesh.load("/home/user/fan-impeller-cad/deliverables/fan.stl", process=False)
rng = np.random.default_rng(1); idx = rng.choice(len(fc), 4000, replace=False)
try:
    cp, dist, tid = trimesh.proximity.closest_point(stl, fc[idx] * 1e3)
    res["exact_distance_blade_face_centres_to_stl_mm"] = dict(median=float(np.median(dist)), p99=float(np.percentile(dist, 99)), max=float(dist.max()))
    mir = trimesh.Trimesh(vertices=stl.vertices * np.array([-1, 1, 1]), faces=stl.faces[:, ::-1], process=False)
    cp, dist2, tid = trimesh.proximity.closest_point(mir, fc[idx] * 1e3)
    res["exact_distance_to_MIRRORED_stl_mm"] = dict(median=float(np.median(dist2)), p99=float(np.percentile(dist2, 99)), max=float(dist2.max()))
except Exception as e:
    res["exact_distance_error"] = repr(e)
print(json.dumps(res, indent=1))
json.dump(res, open(f"{CFD}/audit/a08_{mesh}.json", "w"), indent=1)
