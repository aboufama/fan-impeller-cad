#!/usr/bin/env python3
"""Data files for the interactive CAD viewer (analysis/cad_viewer/site/):
  fan_pos.bin / fan_nor.bin / fan_idx.bin  deliverables/fan.stl as an indexed mesh, vertices split at creases
  flow_pts.bin + flow.json                 air paths (x, y, z mm, t s) from analysis/flowviz/art/work/flow_paths.npz
  cuts.json                                the seven saw-cut sections (3D loop on the blade + the .dat profile + figures)
Run from the repository root after analysis/flowviz/art/trace_flow.py."""
import json, os, sys
import numpy as np
ROOT = os.getcwd(); OUT = os.path.join(ROOT, "analysis", "cad_viewer", "site")
for p in ("deliverables", "harness", "model"): sys.path.insert(0, os.path.join(ROOT, p))
import render_cad as rc
rng = np.random.default_rng(5)

# ---- impeller: per-corner normals (crease 30 deg) -> unique (vertex, normal) pairs
mesh, cn = rc.load_mesh(os.path.join(ROOT, "deliverables", "fan.stl"))
corner_v = mesh.f.reshape(-1); corner_n = np.round(cn.reshape(-1, 3) * 127).astype(np.int8)
key = np.concatenate([corner_v[:, None].astype(np.int64), corner_n.astype(np.int64) + 128], axis=1)
uniq, inv = np.unique(key, axis=0, return_inverse=True)
pos = mesh.v[uniq[:, 0]].astype(np.float32); nor = (uniq[:, 1:] - 128).astype(np.int8)
idx = inv.reshape(-1).astype(np.uint32)
pos.tofile(os.path.join(OUT, "fan_pos.bin")); nor.tofile(os.path.join(OUT, "fan_nor.bin")); idx.tofile(os.path.join(OUT, "fan_idx.bin"))
r = np.hypot(mesh.v[:, 0], mesh.v[:, 1])
print("fan: %d vertices, %d triangles; tip dia %.1f mm, z %.1f..%.1f mm" % (len(pos), len(idx) // 3, 2 * r.max(), mesh.v[:, 2].min(), mesh.v[:, 2].max()))

# ---- air paths
PAL = {"orange": ["#e9a055", "#f1b46f", "#dc9248", "#eaa865", "#f4bf84"], "brown": ["#a87c63", "#b98a6a"],
       "slate": ["#8b8fa9", "#7c84a4", "#9a95a8", "#6f7896"],
       "blue": ["#2e6fd8", "#3a83e3", "#2459c2", "#4a8fe6", "#1f4fae", "#3f7dd8", "#5b9be7"],
       "cyan": ["#3cc0d6", "#2fb3c9", "#55cfe0", "#2aa2b6", "#4bbfd0", "#66d4e2", "#22a0b8"]}
S = np.load(os.path.join(ROOT, "analysis", "flowviz", "art", "work", "flow_paths.npz"))
pts, paths = [], []
n0 = 0
for i in range(int(S["n"])):
    P, T = S[f"p{i}"], S[f"t{i}"]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    q = np.linspace(0, d[-1], max(int(d[-1] / 3.0), 6))          # 3 mm spacing
    Q = np.c_[[np.interp(q, d, P[:, k]) for k in range(3)]].T; TQ = np.interp(q, d, T)
    rb = float(S["rseed"][i]); u = rng.random()
    if rb < 24: fam = "orange" if u < 0.66 else ("slate" if u < 0.88 else "brown")
    elif rb < 40: fam = "slate" if u < 0.3 else ("blue" if u < 0.62 else ("orange" if u < 0.9 else "brown"))
    elif rb < 92: fam = "blue" if u < 0.8 else ("cyan" if u < 0.93 else "slate")
    else: fam = "cyan" if u < 0.86 else "blue"
    u = rng.random()
    if fam in ("orange", "brown"): rmax, flat = (rng.uniform(1.4, 2.2), rng.uniform(0.3, 0.5)) if u > 0.88 else (rng.uniform(0.45, 1.15), rng.uniform(0.7, 1.0))
    elif u < 0.52: rmax, flat = rng.uniform(0.45, 1.0), 1.0
    elif u < 0.87: rmax, flat = rng.uniform(1.0, 2.1), rng.uniform(0.6, 1.0)
    else: rmax, flat = rng.uniform(2.2, 3.4), rng.uniform(0.28, 0.45)
    th = np.unwrap(np.arctan2(P[:, 1], P[:, 0])); rate = abs(th[-1] - th[0]) / max(T[-1], 1e-6)
    Lw = float(np.clip(float(S["turns"][i]) * 2 * np.pi / max(rate, 1e-6), 0.004, 0.55 * T[-1]))
    period = (TQ[-1] + Lw) * rng.uniform(1.05, 1.5)
    pts.append(np.c_[Q, TQ]); paths.append({"o": n0, "n": len(Q), "c": PAL[fam][rng.integers(len(PAL[fam]))],
        "r": round(rmax, 3), "f": round(flat, 3), "L": round(Lw, 5), "P": round(period, 5), "ph": round(rng.uniform(0, period), 5),
        "b": round(rng.uniform(0.75, 1.35), 3), "k": int(rmax < 1.0 and rng.random() < 0.3)})
    n0 += len(Q)
np.concatenate(pts).astype(np.float32).tofile(os.path.join(OUT, "flow_pts.bin"))
json.dump({"omega": 130.9, "paths": paths}, open(os.path.join(OUT, "flow.json"), "w"), separators=(",", ":"))
print("flow: %d paths, %d points" % (len(paths), n0))

# ---- saw cuts
cuts = json.load(open(os.path.join(ROOT, "analysis", "xfoil_dat", "cad_cuts.json")))["cuts"]
out = []
for c in cuts:
    L = open(os.path.join(ROOT, c["file"])).read().split("\n")
    xy = np.array([list(map(float, l.split())) for l in L[1:] if l.strip()])
    le, te, n = np.array(c["leading_edge_3d"]), np.array(c["trailing_edge_3d"]), np.array(c["plane"]["normal"])
    e1 = (te - le) / np.linalg.norm(te - le); e2 = np.cross(n, e1); e2 /= np.linalg.norm(e2)
    if e2 @ np.array(c["plane"]["in_plane_axes"]["e2_toward_plusZ"]) < 0: e2 = -e2
    P3 = le + c["chord_mm"] * (xy[:, :1] * e1 + xy[:, 1:2] * e2)
    out.append({"cut": c["cut"], "file": os.path.basename(c["file"]), "chord": round(c["chord_mm"], 1),
                "r": [round(v, 1) for v in c["outline_r_range_mm"]], "t": round(c["t_plate_median_25_75_mm"], 2),
                "camber": round(c["camber_max_pct_chord"], 1), "angle": round(c["chord_angle_to_rotation_plane_deg"], 1),
                "re": int(round(c["reynolds"], -2)), "loop": np.round(P3, 2).tolist(), "xy": np.round(xy, 5).tolist()})
json.dump(out, open(os.path.join(OUT, "cuts.json"), "w"), separators=(",", ":"))
import base64   # artifacts serve no .bin files, so the page reads base64 text copies
for n in ("fan_pos", "fan_nor", "fan_idx", "flow_pts"):
    with open(os.path.join(OUT, n + ".bin"), "rb") as f, open(os.path.join(OUT, n + ".b64.txt"), "wb") as g:
        g.write(base64.b64encode(f.read()))
for f in sorted(os.listdir(OUT)):
    print(f"{f:14s} {os.path.getsize(os.path.join(OUT, f)) / 1e6:6.2f} MB")
