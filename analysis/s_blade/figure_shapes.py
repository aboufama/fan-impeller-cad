"""Figure: the three blades (less S / as built / more S), seen edge-on from the tip, and their sections unrolled.

  python3 analysis/s_blade/figure_shapes.py   ->  deliverables/s_blade/blade_shapes.png
"""
import json, math, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "deliverables"))
import render_cad as rc

OUTD = os.path.join(ROOT, "deliverables", "s_blade"); os.makedirs(OUTD, exist_ok=True)
SEC = json.load(open(os.path.join(HERE, "out", "sections.json")))
V = [("0.30", "Way less S (camber × 0.3)", "#257de0"), ("1.00", "As built", "#1d2330"), ("1.70", "Way more S (camber × 1.7)", "#e76624")]
AZ0 = json.load(open(os.path.join(ROOT, "deliverables", "cad_model", "params.json")))["global"]["azimuth_deg"]


def table(k):
    return SEC["base"] if k == "1.00" else SEC["k"][k]


def line(t):
    """camber line of one section, unrolled: (s along the rotation, z) in mm, LE at s = 0"""
    r = t["r"]; le = np.array([t["le"][0] * r, t["le"][1]]); te = np.array([t["te"][0] * r, t["te"][1]])
    c = te - le; L = np.linalg.norm(c); e1 = c / L; e2 = np.array([-e1[1], e1[0]]); e2 = e2 if e2[1] > 0 else -e2
    xi = np.linspace(0, 1, 101)
    p = le + np.outer(xi * L, e1) + np.outer(np.array(t["camber"]), e2)
    return p - le, p


def angles(t):
    """camber-line angle to the rotation plane at the leading and the trailing edge, degrees"""
    q, _ = line(t)
    a = lambda d: math.degrees(math.atan2(-d[1], -d[0]))
    return a(q[10] - q[0]), a(q[-1] - q[-11])          # over the first and the last 10 % of the chord


fig = plt.figure(figsize=(15, 10.2), dpi=130)
gs = fig.add_gridspec(2, 3, height_ratios=[0.78, 1.05], hspace=0.12, wspace=0.06)
# --- edge-on renders: camera just outside the tip of blade 0, looking in along the blade
for j, (k, name, col) in enumerate(V):
    stl = os.path.join(ROOT, "deliverables", "fan.stl") if k == "1.00" else os.path.join(HERE, "out", f"fan_k{k}.stl")
    m = rc.load_mesh(stl)
    a0 = math.radians(AZ0 + 2)              # look in along blade 0 from just outside its tip
    tgt = (64 * math.cos(a0), 64 * math.sin(a0), -15)
    R, t = rc.orbit(AZ0 + 2, 16, 190, target=tgt)
    img = rc.shade(m, R, t, 2.3, (720, 460), ss=2)
    ax = fig.add_subplot(gs[0, j]); ax.imshow(img[..., ::-1]); ax.set_axis_off()
    ax.set_title(name, fontsize=15, color=col, fontweight="bold", loc="left")
# --- unrolled sections at three radii
for j, r0 in enumerate([52.0, 72.5, 95.0]):
    ax = fig.add_subplot(gs[1, j])
    txt = []
    for k, name, col in V:
        t = next(x for x in table(k) if abs(x["r"] - r0) < 0.26)
        q, _ = line(t)
        ax.plot(-q[:, 0], q[:, 1], color=col, lw=3.2 if k == "1.00" else 2.4, solid_capstyle="round")
        a1, a2 = angles(t)
        txt.append((col, f"{a1:4.0f}°  →  {a2:4.0f}°"))
    ax.set_aspect("equal"); ax.set_title(f"Section at r = {r0:g} mm (unrolled)", fontsize=13, loc="left")
    ax.grid(color="#e3e6ec", lw=0.8); ax.tick_params(labelsize=9, colors="#555")
    for s in ax.spines.values():
        s.set_color("#c9ced8")
    ax.set_xlabel("along the rotation, mm", fontsize=10, color="#444"); ax.set_ylabel("z, mm", fontsize=10, color="#444") if j == 0 else None
    ax.annotate("", xy=(-0.0, 6), xytext=(14, 6), arrowprops=dict(arrowstyle="-|>", color="#444", lw=1.4))
    ax.text(15, 6, "blade moves", va="center", fontsize=9.5, color="#444")
    ax.annotate("", xy=(45, -26), xytext=(45, -10), arrowprops=dict(arrowstyle="-|>", color="#444", lw=1.4))
    ax.text(46.5, -18, "air", va="center", fontsize=9.5, color="#444")
    ax.text(0.02, 0.04, "blade angle: front 10 % → back 10 %", transform=ax.transAxes, fontsize=9.5, color="#444")
    for i, (col, s) in enumerate(txt):
        ax.text(0.02, 0.11 + 0.065 * (2 - i), s, transform=ax.transAxes, fontsize=11, color=col, family="monospace", fontweight="bold")
    ax.set_xlim(-8, 62); ax.set_ylim(-36, 12)
fig.text(0.012, 0.985, "Same blade outline, chord and pitch: only the S (camber) changes", fontsize=17, fontweight="bold", va="top")
fig.text(0.012, 0.955, "Top: one blade seen edge-on from its tip.  Bottom: the blade cut by a cylinder at three radii and unrolled; "
         "the leading edge is on the left.", fontsize=11.5, color="#444", va="top")
fig.savefig(os.path.join(OUTD, "blade_shapes.png"), bbox_inches="tight", facecolor="white")
print("wrote", os.path.join(OUTD, "blade_shapes.png"))
