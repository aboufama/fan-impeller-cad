"""Airflow of the fan with normal-airfoil blades (NACA 4412, NACA 8412) against the as-built blades, same flow simulation.

  python3 analysis/naca_blade/compare.py        ->  deliverables/airfoil_compare/airflow_vs_naca.png, airflow_results.json
  python3 analysis/naca_blade/compare.py --cw   ->  airflow_vs_naca_real_direction.png, airflow_results_real_direction.json:
                                                    clockwise seen from the closed hub face (counter-clockwise from the
                                                    motor side, the way the real fan turns); NACA fans with the noses
                                                    flipped to lead that way (make_naca_fan.py --cw), runs ring_cw_h102

Runs: as built = analysis/cfd/runs/ring_ccw_h102, NACA fans = analysis/naca_blade/cfd_naca*/runs/ring_ccw_h102,
all with the same settings (sharp 9 in ring, CCW 1250 rpm, h0 = 0.1024 m, 500 iterations).
"""
import glob, json, os, sys
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "analysis", "s_blade"))
from make_variants import cyl_section
OUTD = os.path.join(ROOT, "deliverables", "airfoil_compare")
for f in glob.glob("/usr/share/fonts/opentype/inter/Inter-*.otf"):
    font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Inter", "font.size": 12, "axes.edgecolor": "#c9ced8", "axes.labelcolor": "#444",
                     "xtick.color": "#555", "ytick.color": "#555"})
CFM = 2118.88
CW = "--cw" in sys.argv
RUNS = [("asbuilt", "Our blade", "#1d2330", os.path.join(ROOT, "deliverables", "fan.stl"),
         os.path.join(ROOT, "analysis", "cfd", "runs", "ring_ccw_h102")),
        ("naca4412", "NACA 4412", "#257de0", os.path.join(HERE, "out", "fan_naca4412.stl"),
         os.path.join(HERE, "cfd_naca4412", "runs", "ring_ccw_h102")),
        ("naca8412", "NACA 8412", "#e76624", os.path.join(HERE, "out", "fan_naca8412.stl"),
         os.path.join(HERE, "cfd_naca8412", "runs", "ring_ccw_h102"))]
if CW:
    RUNS = [(k, n, c, stl.replace(".stl", "cw.stl") if k != "asbuilt" else stl,
             run.replace("cfd_" + k, "cfd_" + k + "cw").replace("ring_ccw", "ring_cw")) for k, n, c, stl, run in RUNS]
SUB = {"asbuilt": "thin, curved (2 mm)", "naca4412": "normal airfoil, 4 % camber", "naca8412": "normal airfoil, 8 % camber"}
R_SHOW = 72.5


def section(stl, r):
    """section on the cylinder r, in its own chord frame (LE at 0, chord along +x), as upper and lower surface"""
    p = cyl_section(trimesh.load(stl, process=False), r)
    s = np.column_stack((p[:, 0] * r, p[:, 1]))
    le, te = s[np.argmax(s[:, 0])], s[np.argmin(s[:, 0])]
    if CW:                                       # the low edge leads and the -Z face lifts: shown turned 180 deg
        le, te = te, le
    c = te - le; L = np.linalg.norm(c); e1 = c / L; e2 = np.array([-e1[1], e1[0]]); e2 = e2 if (e2[1] > 0) != CW else -e2
    x = (s - le) @ e1; y = (s - le) @ e2
    X = np.linspace(0, L, 200)
    mid = np.polyval(np.polyfit(x, y, 4), X)
    for _ in range(3):
        up = y >= np.interp(x, X, mid); surf = []
        for m in (up, ~up):
            o = np.argsort(x[m]); surf.append(np.interp(X, x[m][o], y[m][o]))
        mid = 0.5 * (surf[0] + surf[1])
    up = y >= np.interp(x, X, mid)
    o1, o2 = np.argsort(x[up]), np.argsort(x[~up])[::-1]
    poly = np.vstack([np.column_stack((x[up][o1], y[up][o1])), np.column_stack((x[~up][o2], y[~up][o2]))])
    return poly, L


def main():
    res = {}
    for key, name, col, stl, run in RUNS:
        f = os.path.join(run, "summary.json")
        if not os.path.exists(f):
            print("missing", run); continue
        S = json.load(open(f))
        res[key] = dict(name=name, cfm=S["Q_m3s"] * CFM, thrust_N=S["thrust_N"], shaft_power_W=S["shaft_power_W"],
                        cfm_per_W=S["Q_m3s"] * CFM / S["shaft_power_W"], converged=S.get("converged"),
                        Q_variation_last_iters_percent=S.get("Q_variation_last_iters_percent"))
        print(f"{name:10s} {res[key]['cfm']:6.1f} CFM  {S['thrust_N']:.3f} N  {S['shaft_power_W']:.2f} W  "
              f"var {S.get('Q_variation_last_iters_percent', 0):.2f} %")
    TAG = "_real_direction" if CW else ""
    json.dump(res, open(os.path.join(OUTD, f"airflow_results{TAG}.json"), "w"), indent=1)
    runs = [r for r in RUNS if r[0] in res]

    fig = plt.figure(figsize=(15, 7.4), dpi=130)
    n = len(runs)
    gs = fig.add_gridspec(n, 2, width_ratios=[1.0, 1.25], wspace=0.04, hspace=0.25, left=0.16, right=0.97, top=0.77 if CW else 0.80, bottom=0.11)
    xmax = max(r["cfm"] for r in res.values()) * 1.45
    secs = [section(stl, R_SHOW) for key, name, col, stl, run in runs]
    Lmax = max(sc[1] for sc in secs)
    for i, ((key, name, col, stl, run), (poly, L)) in enumerate(zip(runs, secs)):
        ax = fig.add_subplot(gs[i, 0]); ax.axis("off"); ax.set_aspect("equal")
        ax.fill(poly[:, 0], poly[:, 1], color=col, lw=0.8, ec=col)
        ax.set_xlim(-2, Lmax + 2); ax.set_ylim(-9, 9)
        ax.text(-0.04, 0.56, name, transform=ax.transAxes, ha="right", va="center", fontsize=14, fontweight="bold", color=col)
        ax.text(-0.04, 0.22, SUB[key], transform=ax.transAxes, ha="right", va="center", fontsize=10.5, color="#555")
        bx = fig.add_subplot(gs[i, 1])
        v = res[key]["cfm"]
        bx.barh(0, v, height=0.62, color=col)
        bx.text(v + 3, 0.1, f"{v:.0f} CFM", va="center", fontsize=15, fontweight="bold", color="#1d2330")
        bx.text(v + 3, -0.22, f"thrust {res[key]['thrust_N']:.2f} N · motor {res[key]['shaft_power_W']:.1f} W",
                va="center", fontsize=10.5, color="#555")
        bx.set_xlim(0, xmax); bx.set_ylim(-0.5, 0.5); bx.set_yticks([])
        bx.grid(axis="x", color="#e3e6ec"); bx.set_axisbelow(True)
        for sp in ("top", "right", "left"):
            bx.spines[sp].set_visible(False)
        if i < n - 1:
            bx.tick_params(axis="x", labelbottom=False, length=0); bx.spines["bottom"].set_visible(False)
        else:
            bx.set_xlabel("airflow, CFM (one impeller, 1250 rpm)")
        if i == 0:
            ax.set_title(f"Blade cut at mid-span (r = {R_SHOW:g} mm)", loc="left", fontsize=12, color="#555")
            bx.set_title("Airflow", loc="left", fontsize=12, color="#555")
    fig.text(0.03, 0.965, "Airflow: our blade vs normal airfoil blades", fontsize=19, fontweight="bold", va="top")
    fig.text(0.03, 0.915, ("Fan turning the way the real one does (counter-clockwise seen from the motor side).\n" if CW else "")
             + "Same outline, chord and pitch; only the cross-section changes.  "
             "OpenFOAM, 1250 rpm, 9 in opening.", fontsize=12, color="#444", va="top", linespacing=1.5)
    fig.savefig(os.path.join(OUTD, f"airflow_vs_naca{TAG}.png"), facecolor="white")
    print("wrote", os.path.join(OUTD, f"airflow_vs_naca{TAG}.png"))


if __name__ == "__main__":
    main()
