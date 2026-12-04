#!/usr/bin/env python3
"""Audit step 1: the STL itself (deliverables/fan.stl, mm) and the metre copies used for meshing."""
import numpy as np, trimesh, json, os
ROOT = "/home/user/fan-impeller-cad"
m = trimesh.load(f"{ROOT}/deliverables/fan.stl", process=False)
print("fan.stl bounds mm", m.bounds, "watertight", m.is_watertight, "tris", len(m.faces), "area mm2", m.area, "vol mm3", m.volume)
v = m.vertices; r = np.hypot(v[:, 0], v[:, 1])
print("max r mm", r.max())
for nm in ("rotorBlades", "rotorHub", "rotorCap"):
    g = trimesh.load(f"{ROOT}/analysis/cfd/geometry/{nm}.stl", process=False)
    rr = np.hypot(g.vertices[g.faces.ravel(), 0], g.vertices[g.faces.ravel(), 1])
    zz = g.vertices[g.faces.ravel(), 2]
    print(f"{nm}: tris {len(g.faces)} area m2 {g.area:.6f} r {rr.min():.5f}..{rr.max():.5f} z {zz.min():.5f}..{zz.max():.5f}")
# z extent of blades by radius
c = m.triangles_center; rc = np.hypot(c[:, 0], c[:, 1])
bl = rc > 40.3
used = np.unique(m.faces[bl].ravel())
print("blade z range mm", v[used, 2].min(), v[used, 2].max(), " r range", r[used].min(), r[used].max())
hub = np.unique(m.faces[~bl].ravel())
print("hub z range mm", v[hub, 2].min(), v[hub, 2].max(), " r max", r[hub].max())
# blade count: angular histogram of blade area at r 90..100
sel = bl & (rc > 85) & (rc < 100)
th = np.degrees(np.arctan2(c[sel, 1], c[sel, 0]))
h, e = np.histogram(th, bins=72, range=(-180, 180), weights=m.area_faces[sel])
print("angular area histogram (5 deg bins) r 85..100:", np.round(h).astype(int))
