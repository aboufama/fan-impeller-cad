#!/usr/bin/env python3
"""Where the seven CAD .dat sections come from: the exact as-built sections (deliverables/xfoil_dat/cad_asbuilt_roundTE)
mapped back into 3D and drawn on renders of deliverables/fan.stl, plus a check that every .dat point lies on the CAD.

Run from the repository root:  python3 analysis/xfoil_dat/cut_locations.py
Writes deliverables/xfoil_dat/cut_locations.png and analysis/xfoil_dat/cut_locations_check.json."""
import json, math, os, sys
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "deliverables"))
sys.path.insert(0, os.path.join(ROOT, "harness"))
sys.path.insert(0, os.path.join(ROOT, "model"))
import render_cad as rc
import fanview as fv

CUTS = json.load(open(os.path.join(HERE, "cad_cuts.json")))["cuts"]
DAT = os.path.join(ROOT, "deliverables", "xfoil_dat", "cad_asbuilt_roundTE")
STL = os.path.join(ROOT, "deliverables", "fan.stl")
OUT = os.path.join(ROOT, "deliverables", "xfoil_dat", "cut_locations.png")
BLUE, DARK, ORANGE = "#257de0", "#0f4a96", "#e76624"


def read_dat(path):
    L = open(path).read().split("\n")
    return L[0], np.array([list(map(float, l.split())) for l in L[1:] if l.strip()])


def seg_dist(P, seg):
    """Distance from each point to the nearest of the plane-section segments (N,2,3)."""
    from scipy.spatial import cKDTree
    A, B = seg[:, 0], seg[:, 1]
    tree = cKDTree((A + B) / 2)
    _, idx = tree.query(P, k=min(40, len(A)))
    a, b = A[idx], B[idx]
    ab = b - a
    t = np.clip(np.einsum("nkj,nkj->nk", P[:, None] - a, ab) / np.maximum(np.einsum("nkj,nkj->nk", ab, ab), 1e-18), 0, 1)
    return np.linalg.norm(P[:, None] - (a + t[..., None] * ab), axis=2).min(1)


def to3d(c, xy):
    """.dat (x, y) -> fan frame (mm): x along the chord LE -> TE, y normal to it in the cut plane toward the +Z face."""
    le, te = np.array(c["leading_edge_3d"]), np.array(c["trailing_edge_3d"])
    n = np.array(c["plane"]["normal"])
    e1 = (te - le) / np.linalg.norm(te - le)
    e2 = np.cross(n, e1); e2 /= np.linalg.norm(e2)
    if e2 @ np.array(c["plane"]["in_plane_axes"]["e2_toward_plusZ"]) < 0:
        e2 = -e2
    return le + c["chord_mm"] * (xy[:, :1] * e1 + xy[:, 1:2] * e2)


mesh_tm = trimesh.load(STL)
loops, check = {}, []
for c in CUTS:
    fn = os.path.basename(c["file"])
    name, xy = read_dat(os.path.join(DAT, fn))
    P = to3d(c, xy)
    n, O = np.array(c["plane"]["normal"]), np.array(c["plane"]["point"])
    seg = trimesh.intersections.mesh_plane(mesh_tm, n, O)          # the CAD (STL) cut by the saw-cut plane
    dist = seg_dist(P, seg)
    off = np.abs((P - O) @ n)
    r = np.hypot(P[:, 0], P[:, 1])
    loops[c["cut"]] = P
    check.append(dict(cut=c["cut"], file=fn, name_line=name, n_points=len(P),
                      max_dist_to_cad_section_mm=float(dist.max()), mean_dist_mm=float(dist.mean()),
                      max_dist_to_cut_plane_mm=float(off.max()), chord_mm=c["chord_mm"],
                      r_range_mm=[float(r.min()), float(r.max())],
                      first_equals_last=bool(np.allclose(xy[0], xy[-1]))))
    print(f"{c['cut']:5s} {fn:14s} max dist to CAD section {dist.max():.3f} mm, to cut plane {off.max():.4f} mm, "
          f"r {r.min():.1f}-{r.max():.1f} mm, closed={check[-1]['first_equals_last']}")
json.dump(check, open(os.path.join(HERE, "cut_locations_check.json"), "w"), indent=1)

# ---------------- renders with the cut loops drawn on ----------------
model = rc.load_mesh(STL)
th = math.radians(31.0)
views = {
    "top": (rc.orbit(-90, 90, 420, target=(72 * math.cos(th), 72 * math.sin(th), -20)), 3.3, (1100, 1000)),
    "iso": (rc.orbit(-35, 30, 330, target=(70 * math.cos(th), 70 * math.sin(th), -20)), 2.6, (1100, 1000)),
}
order = ["1|2", "2|3", "3|4", "4|5", "5|6", "6|7", "root"]          # tip to hub
CUT = {c["cut"]: c for c in CUTS}
fig = plt.figure(figsize=(15, 11.6))
gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.43], hspace=0.10, wspace=0.03,
                      left=0.02, right=0.98, top=0.87, bottom=0.02)
fig.text(0.02, 0.982, "Where the seven CAD sections (.dat files) are cut from the blade", fontsize=19,
         weight="bold", va="top")
fig.text(0.02, 0.942, "Each orange loop is the exact outline of the CAD blade in one saw-cut plane. The .dat files in "
         "cad_asbuilt_roundTE/ are these loops, scaled to chord = 1.\nNumbers 1-7 are the strips between the cuts "
         "(1 = tip cap, 7 = root piece). One blade shown; all six are identical.", fontsize=12, color="#333", va="top")
for i, (key, ((R, t), f, S)) in enumerate(views.items()):
    img = rc.shade(model, R, t, f, S)[:, :, ::-1]
    cam = fv.Camera.for_size(f * S[1], S, R, t)
    ax = fig.add_subplot(gs[0, i])
    ax.imshow(img); ax.set_axis_off()
    mids = {}
    for cut in order:
        uv = cam.project(loops[cut])
        ax.plot(uv[:, 0], uv[:, 1], color=ORANGE, lw=2.4, solid_joinstyle="round")
        mids[cut] = (np.array(CUT[cut]["leading_edge_3d"]) + np.array(CUT[cut]["trailing_edge_3d"])) / 2
    # strip numbers between the cuts (strip 1 = tip cap, outside cut 1|2)
    m12 = mids["1|2"]
    pts = [m12 + np.r_[7 * m12[:2] / np.linalg.norm(m12[:2]), 0]]
    pts += [(mids[order[k]] + mids[order[k + 1]]) / 2 for k in range(6)]
    for k, p in enumerate(pts):
        uv = cam.project(p[None])[0]
        ax.text(uv[0], uv[1], str(k + 1), fontsize=12, weight="bold", color="white", ha="center", va="center",
                bbox=dict(boxstyle="circle,pad=0.22", fc=DARK, ec="white", lw=1.0))
    if key == "top":
        # cut names written along each cut line, just past its trailing-edge end
        for cut in order:
            le = cam.project(np.array(CUT[cut]["leading_edge_3d"])[None])[0]
            te = cam.project(np.array(CUT[cut]["trailing_edge_3d"])[None])[0]
            d = (te - le) / np.linalg.norm(te - le)
            p = te + 14 * d
            ax.text(p[0], p[1], "root cut" if cut == "root" else f"cut {cut}", rotation=-math.degrees(math.atan2(d[1], d[0])),
                    rotation_mode="anchor", ha="left", va="center", fontsize=11.5, weight="bold", color="#111",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=ORANGE, lw=1.1))
    ax.set_title("Looking straight down the axis at the closed-hub (+Z) face" if key == "top"
                 else "Angled view: each cut is a flat plane across the twisted blade",
                 fontsize=13, loc="left", color="#222")

# ---------------- the sections at true size ----------------
ax = fig.add_subplot(gs[1, :])
y0 = 0
for k, cut in enumerate(order):
    c = next(cc for cc in CUTS if cc["cut"] == cut)
    _, xy = read_dat(os.path.join(DAT, os.path.basename(c["file"])))
    col, row = k % 4, k // 4
    X = col * 70 + xy[:, 0] * c["chord_mm"]; Y = -row * 24 + xy[:, 1] * c["chord_mm"]
    ax.fill(X, Y, color=BLUE, alpha=0.18, lw=0); ax.plot(X, Y, color=BLUE, lw=1.6)
    ax.text(col * 70, -row * 24 + 7.5, ("root cut" if cut == "root" else f"cut {cut}") +
            f"   ({os.path.basename(c['file'])}, chord {c['chord_mm']:.1f} mm)", fontsize=11, color="#111")
ax.text(3 * 70, -24 + 6, "All at the same mm scale.\nLeading edge (raised edge) at the left,\n"
        "+Z (suction) face up, as in the .dat files.", fontsize=11, color="#333", va="top")
ax.plot([3 * 70, 3 * 70 + 10], [-24 - 10, -24 - 10], color="#111", lw=2); ax.text(3 * 70 + 12, -24 - 10, "10 mm",
        va="center", fontsize=11)
ax.set_aspect("equal"); ax.set_axis_off(); ax.set_xlim(-3, 4 * 70 - 5); ax.set_ylim(-24 - 14, 11)
ax.set_title("The seven sections as they are in the .dat files (true size)", fontsize=13, loc="left", color="#222")
fig.savefig(OUT, dpi=110, facecolor="white")
print("wrote", OUT)
