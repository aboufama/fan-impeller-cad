"""Graphs: our blade sections against a NACA 4412 of the same chord (XFOIL polars from run_polars.py).

  python3 analysis/airfoil_compare/figures.py        ->  deliverables/airfoil_compare/*.png, results.json
  python3 analysis/airfoil_compare/figures.py --cw   ->  *_real_direction.png, results_real_direction.json: the fan turning
                                                         the way the real one does (counter-clockwise seen from the motor
                                                         side), sections from deliverables/xfoil_dat/clockwise
"""
import glob, json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "deliverables", "airfoil_compare"); os.makedirs(OUT, exist_ok=True)
CW = "--cw" in sys.argv
DAT = os.path.join(ROOT, "deliverables", "xfoil_dat", "clockwise" if CW else "cad_sharp_te")
for f in glob.glob("/usr/share/fonts/opentype/inter/Inter-*.otf"):
    font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Inter", "font.size": 12, "axes.edgecolor": "#c9ced8", "axes.labelcolor": "#444",
                     "xtick.color": "#555", "ytick.color": "#555", "axes.titlelocation": "left", "axes.titlesize": 14,
                     "axes.titleweight": "bold"})
OURS, NACA, GRID, INK = "#1d2330", "#257de0", "#e3e6ec", "#1d2330"
P = json.load(open(os.path.join(HERE, "polars_cw.json" if CW else "polars.json")))
NACA_XY = np.loadtxt(os.path.join(HERE, "dat", "naca4412.dat"), skiprows=1)
THICK = {"6-7": "4.8 % thick, S-shaped camber", "4-5": "3.4 % thick, 7.4 % camber"}
FIG = {"6-7": ("S-shaped blade section vs a normal airfoil", "Cut 6|7 near the hub", "s_cut_vs_naca4412.png"),
       "4-5": ("Mid-blade section vs a normal airfoil", "Cut 4|5, middle of the blade", "midblade_cut_vs_naca4412.png")}
DIR = ""
if CW:
    THICK = {"6-7": "4.8 % thick, S-shaped camber", "4-5": "3.4 % thick, curve reversed"}
    FIG = {k: (t, sub, f.replace(".png", "_real_direction.png")) for k, (t, sub, f) in FIG.items()}
    DIR = "Fan turning the way the real one does (counter-clockwise seen from the motor side).\n"


def polar(key):
    r = P[key]; a, cl, cd = (np.array(r[k]) for k in ("alpha", "cl", "cd"))
    return a, cl, cd


def style(ax):
    ax.grid(color=GRID, lw=0.8); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def figure(cut):
    title, sub, fname = FIG[cut]
    c = dict(P["cuts"][cut], thick=THICK[cut]); chord, re_ = c["chord_mm"], c["re"]
    ours_xy = np.loadtxt(os.path.join(DAT, f"cut_{cut}.dat"), skiprows=1)
    A = {"ours": polar(f"cut_{cut}"), "naca": polar(f"naca4412_{cut}")}
    fig = plt.figure(figsize=(15, 9.4), dpi=130)
    gs = fig.add_gridspec(2, 3, height_ratios=[0.62, 1.0], hspace=0.38, wspace=0.26, left=0.06, right=0.98, top=0.83 if CW else 0.86, bottom=0.08)
    # shapes, true size, one above the other
    ax = fig.add_subplot(gs[0, :])
    dy = 0.30 * chord
    for xy, col, lab, y0 in ((ours_xy, OURS, "Our blade", dy), (NACA_XY, NACA, "NACA 4412", 0.0)):
        ax.fill(xy[:, 0] * chord, xy[:, 1] * chord + y0, color=col, alpha=0.9 if col == OURS else 0.18, lw=0)
        ax.plot(xy[:, 0] * chord, xy[:, 1] * chord + y0, color=col, lw=1.6)
        ax.text(-3, y0, lab, color=col, fontsize=14, fontweight="bold", va="center", ha="right")
    ax.text(chord + 3, dy, c["thick"], color="#555", fontsize=11.5, va="center")
    ax.text(chord + 3, 0, "12 % thick, normal camber", color="#555", fontsize=11.5, va="center")
    ax.set_aspect("equal"); ax.set_xlim(-0.42 * chord, 1.55 * chord); ax.set_ylim(-0.2 * chord, 0.42 * chord)
    ax.axis("off")
    ax.plot([0, chord], [-0.12 * chord] * 2, color="#888", lw=1)
    ax.text(chord / 2, -0.14 * chord, f"same chord, {chord:.1f} mm", ha="center", va="top", fontsize=11, color="#555")
    # polars
    panels = [("Lift", lambda a, cl, cd: cl, "lift coefficient"),
              ("Drag", lambda a, cl, cd: cd, "drag coefficient"),
              ("Lift ÷ drag", lambda a, cl, cd: cl / cd, "lift ÷ drag")]
    for j, (name, fn, ylab) in enumerate(panels):
        ax = fig.add_subplot(gs[1, j]); style(ax)
        for k, col in (("naca", NACA), ("ours", OURS)):
            a, cl, cd = A[k]; ax.plot(a, fn(a, cl, cd), color=col, lw=2.2)
        ax.set_title(name); ax.set_xlabel("angle of attack (°)"); ax.set_ylabel(ylab)
        ax.set_xlim(-4, 16)
        if j == 0:
            ax.set_ylim(-0.6, 1.25)
        if j == 2:
            ax.set_ylim(-1, 25)
        if j == 2:
            ax.axhline(0, color="#999", lw=0.8)
            for k, col in (("naca", NACA), ("ours", OURS)):
                a, cl, cd = A[k]; ld = cl / cd; i = int(np.argmax(ld))
                ax.plot(a[i], ld[i], "o", ms=8, color=col, mec="white", mew=2, zorder=5)
                ax.annotate(f"best {ld[i]:.1f}", (a[i], ld[i]), xytext=(8, 6), textcoords="offset points", fontsize=11.5,
                            color=INK, fontweight="bold")
        if j == 0:
            for k, col, lab in (("ours", OURS, "Our blade"), ("naca", NACA, "NACA 4412")):
                a, cl, cd = A[k]
                ax.plot([], [], color=col, lw=2.2, label=lab)
            ax.legend(frameon=False, loc="upper left", fontsize=11.5)
    fig.text(0.06, 0.975, title, fontsize=19, fontweight="bold", va="top")
    fig.text(0.06, 0.935, f"{DIR}{sub}.  XFOIL at the fan's Reynolds number ({re_:,.0f}), same chord for both.", fontsize=12.5, linespacing=1.5,
             color="#444", va="top")
    fig.savefig(os.path.join(OUT, fname), facecolor="white")
    plt.close(fig)
    res = {}
    for k in ("ours", "naca"):
        a, cl, cd = A[k]; ld = cl / cd; i = int(np.argmax(ld))
        res[k] = dict(best_L_over_D=float(ld[i]), alpha_best_deg=float(a[i]), cl_at_best=float(cl[i]),
                      cl_max=float(cl.max()), alpha_cl_max_deg=float(a[cl.argmax()]), cd_min=float(cd.min()),
                      cl_at_4deg=float(np.interp(4, a, cl)), cd_at_4deg=float(np.interp(4, a, cd)), points=int(len(a)))
    return res


def main():
    out = {"settings": "XFOIL 6.99, Ncrit 5, 160 panel nodes, fixed Re per cut, alpha -6..16 deg step 0.5"}
    for cut in FIG:
        out[cut] = dict(P["cuts"][cut], **figure(cut))
        print(cut, json.dumps(out[cut], indent=None)[:400])
    json.dump(out, open(os.path.join(OUT, "results_real_direction.json" if CW else "results.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
