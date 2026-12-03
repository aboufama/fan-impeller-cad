#!/usr/bin/env python3
"""Surfaces for snappyHexMesh, written in METRES to analysis/cfd/geometry/.

rotorBlades.stl / rotorHub.stl : deliverables/fan.stl split by radius (triangle centroid r > 40.3 mm = blade)
rotorCap.stl   : two discs that close the cup (bottom rim plane) and the D-bore (boss top), so the inside of the
                 hub is sealed off and is not meshed
baffleRing.stl : the opening: cylinder r = 114.3 mm, z = -40 ... +5 mm, plus the two flat lips out to r = 135 mm
baffleWall.stl : the two flat faces of the 45 mm thick wall from r = 135 mm outwards (beyond the domain)
ringEdges.eMesh: the two sharp circular edges of the opening (explicit feature edges)
"""
import os, sys, numpy as np, trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(HERE, "..", "geometry")
os.makedirs(OUT, exist_ok=True)

R_RING, Z_HI, Z_LO = 0.1143, 0.005, -0.040
R_LIP, HALF = 0.135, 0.80
R_SPLIT = 40.3          # mm
Z_HUB_BOTTOM = -27.0444  # mm
Z_BOSS_TOP = 0.7185      # mm


def write(name, v, f):
    m = trimesh.Trimesh(vertices=np.asarray(v, float), faces=np.asarray(f, int), process=False)
    m.export(os.path.join(OUT, name))
    print(f"{name:18s} {len(m.faces):7d} triangles, area {m.area:.6f} m2")


def disc(z, r, n=180):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    v = [[0, 0, z]] + [[r * np.cos(t), r * np.sin(t), z] for t in th]
    f = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
    return np.array(v), np.array(f)


def strip(pa, pb):
    """triangles between two closed point loops with the same number of points"""
    n = len(pa)
    v = np.vstack([pa, pb])
    f = []
    for i in range(n):
        j = (i + 1) % n
        f += [[i, j, n + j], [i, n + j, n + i]]
    return v, np.array(f)


def merge(parts):
    V, F, o = [], [], 0
    for v, f in parts:
        V.append(v); F.append(f + o); o += len(v)
    return np.vstack(V), np.vstack(F)


# ---- rotor ----
m = trimesh.load(os.path.join(ROOT, "deliverables", "fan.stl"), process=False)
c = m.triangles_center
is_blade = np.hypot(c[:, 0], c[:, 1]) > R_SPLIT
V = m.vertices * 1e-3
write("rotorBlades.stl", V, m.faces[is_blade])
write("rotorHub.stl", V, m.faces[~is_blade])
write("rotorCap.stl", *merge([disc(Z_HUB_BOTTOM * 1e-3, 0.0390), disc(Z_BOSS_TOP * 1e-3, 0.0045, 60)]))

# ---- baffle ----
N = 720
th = np.linspace(0, 2 * np.pi, N, endpoint=False)
circ = lambda r, z: np.c_[r * np.cos(th), r * np.sin(th), np.full(N, z)]
sq_r = HALF / np.maximum(np.abs(np.cos(th)), np.abs(np.sin(th)))
square = lambda z: np.c_[sq_r * np.cos(th), sq_r * np.sin(th), np.full(N, z)]
write("baffleRing.stl", *merge([strip(circ(R_RING, Z_LO), circ(R_RING, Z_HI)),
                                strip(circ(R_RING, Z_HI), circ(R_LIP, Z_HI)),
                                strip(circ(R_RING, Z_LO), circ(R_LIP, Z_LO))]))
write("baffleWall.stl", *merge([strip(circ(R_LIP, Z_HI), square(Z_HI)), strip(circ(R_LIP, Z_LO), square(Z_LO))]))

with open(os.path.join(OUT, "ringEdges.eMesh"), "w") as fh:
    fh.write("FoamFile\n{\n    version 2.0;\n    format ascii;\n    class featureEdgeMesh;\n"
             "    location \"constant/triSurface\";\n    object ringEdges.eMesh;\n}\n\n")
    pts = np.vstack([circ(R_RING, Z_HI), circ(R_RING, Z_LO)])
    fh.write(f"{len(pts)}\n(\n" + "\n".join(f"({p[0]:.9f} {p[1]:.9f} {p[2]:.9f})" for p in pts) + "\n)\n\n")
    ed = [(i, (i + 1) % N) for i in range(N)] + [(N + i, N + (i + 1) % N) for i in range(N)]
    fh.write(f"{len(ed)}\n(\n" + "\n".join(f"({a} {b})" for a, b in ed) + "\n)\n")
print("ringEdges.eMesh written")

# ---- sampling discs for the "open" case (flux through the rotor plane, normal +Z) ----
def fine_disc(z, r, dr=0.002, n=240):
    rr = np.linspace(0, r, int(round(r / dr)) + 1)[1:]
    th2 = np.linspace(0, 2 * np.pi, n, endpoint=False)
    v = [[0, 0, z]]; f = []
    for k, rk in enumerate(rr):
        v += [[rk * np.cos(t), rk * np.sin(t), z] for t in th2]
        o = 1 + k * n
        for i in range(n):
            j = (i + 1) % n
            if k == 0:
                f.append([0, o + i, o + j])
            else:
                f += [[o - n + i, o + i, o + j], [o - n + i, o + j, o - n + j]]
    return np.array(v), np.array(f)


for nm, rr_ in (("Tip", 0.1054), ("Ring", 0.1143)):
    for side, zz in (("Top", 0.0041), ("Bottom", -0.0391)):
        write(f"disc{nm}{side}.stl", *fine_disc(zz, rr_))
