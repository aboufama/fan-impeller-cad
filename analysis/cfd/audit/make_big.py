#!/usr/bin/env python3
"""Audit: coarse mesh (h0 = 102.4 mm, same lattice and same refinement as mesh_h102) in a box TWICE as wide and TWICE as deep.
Writes audit/mesh_big_h102/system/blockMeshDict, patches refL1 in snappyHexMeshDict and writes a larger baffleWall.stl."""
import numpy as np, trimesh, re
D = "/home/user/fan-impeller-cad/analysis/cfd/audit/mesh_big_h102"
h0 = 0.1024; nxy = 27; nzh = 14; ZMID = -0.0175
L = nxy * h0 / 2; z0, z1 = ZMID - nzh * h0, ZMID + nzh * h0
s = open(f"{D}/system/blockMeshDict").read()
head = s[:s.index("scale 1;")]
open(f"{D}/system/blockMeshDict", "w").write(head + f"""scale 1;
vertices
(
    ({-L} {-L} {z0}) ({L} {-L} {z0}) ({L} {L} {z0}) ({-L} {L} {z0})
    ({-L} {-L} {ZMID}) ({L} {-L} {ZMID}) ({L} {L} {ZMID}) ({-L} {L} {ZMID})
    ({-L} {-L} {z1}) ({L} {-L} {z1}) ({L} {L} {z1}) ({-L} {L} {z1})
);
blocks
(
    hex (0 1 2 3 4 5 6 7) ({nxy} {nxy} {nzh}) simpleGrading (1 1 1)
    hex (4 5 6 7 8 9 10 11) ({nxy} {nxy} {nzh}) simpleGrading (1 1 1)
);
edges ();
boundary
(
    plenumMinus {{ type patch; faces ((0 3 2 1) (0 1 5 4) (1 2 6 5) (2 3 7 6) (3 0 4 7)); }}
    plenumPlus  {{ type patch; faces ((8 9 10 11) (4 5 9 8) (5 6 10 9) (6 7 11 10) (7 4 8 11)); }}
);
mergePatchPairs ();
""")
t = open(f"{D}/system/snappyHexMeshDict").read()
t2 = t.replace("refL1 { type searchableCylinder; point1 (0 0 -0.72); point2 (0 0 0.72); radius 0.35; }",
               f"refL1 {{ type searchableCylinder; point1 (0 0 {z0 - 0.02:.4f}); point2 (0 0 {z1 + 0.02:.4f}); radius 0.35; }}")
assert t2 != t
open(f"{D}/system/snappyHexMeshDict", "w").write(t2)
# larger wall: two flat faces from r = 0.135 out to a square of half-width 1.6 m (beyond the domain)
N = 720; th = np.linspace(0, 2 * np.pi, N, endpoint=False); HALF = 1.6
circ = lambda r, z: np.c_[r * np.cos(th), r * np.sin(th), np.full(N, z)]
sq_r = HALF / np.maximum(np.abs(np.cos(th)), np.abs(np.sin(th)))
square = lambda z: np.c_[sq_r * np.cos(th), sq_r * np.sin(th), np.full(N, z)]
V, F, o = [], [], 0
for z in (0.005, -0.040):
    pa, pb = circ(0.135, z), square(z)
    V += [pa, pb]
    for i in range(N):
        j = (i + 1) % N
        F += [[o + i, o + j, o + N + j], [o + i, o + N + j, o + N + i]]
    o += 2 * N
m = trimesh.Trimesh(vertices=np.vstack(V), faces=np.array(F), process=False)
m.export(f"{D}/constant/triSurface/baffleWall.stl")
print("box half-width", L, "z", z0, z1, " plenum depth -Z", -0.040 - z0, "+Z", z1 - 0.005, " wall stl area", m.area)
