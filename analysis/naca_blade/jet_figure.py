"""Where the air goes: air speed and flow lines on a slice through the axis, our blade against the NACA-blade fans.

  python3 analysis/naca_blade/jet_figure.py        ->  deliverables/airfoil_compare/where_the_air_goes.png  (real direction)
  python3 analysis/naca_blade/jet_figure.py --ccw  ->  where_the_air_goes_other_direction.png

Real direction = counter-clockwise seen from the motor side (clockwise from the closed hub face), runs ring_cw_h102; the
picture is flipped so the air always goes down the page.  Plane y = 0.2 mm (planeY0), iteration 500.
"""
import glob, os, sys
import numpy as np
from scipy.interpolate import griddata
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUTD = os.path.join(ROOT, "deliverables", "airfoil_compare")
for f in glob.glob("/usr/share/fonts/opentype/inter/Inter-*.otf"):
    font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Inter", "font.size": 12})
CFM = 2118.88
CW = "--ccw" not in sys.argv
d, sfx = ("cw", "cw") if CW else ("ccw", "")
RUNS = [("Our blade", "#1d2330", os.path.join(ROOT, "analysis", "cfd", "runs", f"ring_{d}_h102")),
        ("NACA 4412", "#257de0", os.path.join(HERE, f"cfd_naca4412{sfx}", "runs", f"ring_{d}_h102")),
        ("NACA 8412", "#e76624", os.path.join(HERE, f"cfd_naca8412{sfx}", "runs", f"ring_{d}_h102"))]
SG = -1.0 if CW else 1.0              # z -> SG * z puts the downstream side at the bottom


def last(run, sub):
    dd = [x for x in glob.glob(os.path.join(run, "postProcessing", sub, "*")) if os.path.isdir(x)]
    return max(dd, key=lambda x: float(os.path.basename(x)))


def field(run, xr=0.30, z0=-0.46, z1=0.20, n=(300, 330)):
    U = np.loadtxt(os.path.join(last(run, "planes"), "U_planeY0.raw"), comments="#")
    P = np.column_stack((U[:, 0], SG * U[:, 2]))
    X, Z = np.meshgrid(np.linspace(-xr, xr, n[0]), np.linspace(z0, z1, n[1]))
    ux = griddata(P, U[:, 3], (X, Z)); uz = griddata(P, SG * U[:, 5], (X, Z))
    z = SG * Z                                                    # back to the fan's own z
    solid = ((np.abs(X) >= 0.1143) & (z >= -0.040) & (z <= 0.005)) | ((np.abs(X) <= 0.0396) & (z >= -0.027) & (z <= 0.0007))
    ux[solid] = np.nan; uz[solid] = np.nan                        # the wall with the 9 in opening, and the hub
    return X, Z, ux, uz


def main():
    import json
    fig, axs = plt.subplots(1, 3, figsize=(15, 7.1), dpi=130)
    fig.subplots_adjust(left=0.03, right=0.90, top=0.79, bottom=0.03, wspace=0.06)
    for ax, (name, col, run) in zip(axs, RUNS):
        S = json.load(open(os.path.join(run, "summary.json")))
        X, Z, ux, uz = field(run)
        sp = np.hypot(ux, uz)
        ax.set_facecolor("#aab1bb")                                         # NaN = solid, shows grey
        im = ax.pcolormesh(X * 1e3, Z * 1e3, sp, cmap="Blues", vmin=0, vmax=6, shading="auto", rasterized=True)
        ax.streamplot(X * 1e3, Z * 1e3, np.nan_to_num(ux), np.nan_to_num(uz), color="#3d4450", density=1.1,
                      linewidth=0.7, arrowsize=0.8, broken_streamlines=True)
        ax.set_aspect("equal"); ax.set_xlim(-300, 300); ax.set_ylim(-460, 200); ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(name, loc="left", fontsize=15, fontweight="bold", color=col)
        ax.text(1.0, 1.012, f"{S['Q_m3s'] * CFM:.0f} CFM  ·  thrust {S['thrust_N']:.2f} N", transform=ax.transAxes,
                fontsize=11.5, color="#444", va="bottom", ha="right")
    cax = fig.add_axes([0.915, 0.25, 0.012, 0.42]); cb = fig.colorbar(im, cax=cax)
    cb.set_label("air speed, m/s", color="#444"); cb.outline.set_visible(False)
    fig.text(0.03, 0.965, "Where the air goes", fontsize=19, fontweight="bold", va="top")
    fig.text(0.03, 0.918, ("Fan turning the way the real one does (counter-clockwise seen from the motor side).  " if CW else
                           "Fan turning the other way (clockwise seen from the motor side).  ")
             + "Slice through the axis, air goes down the page.\nGrey: the wall with the 9 in opening, and the hub.  "
             "Lines: the air's path.", fontsize=12, color="#444", va="top", linespacing=1.5)
    out = os.path.join(OUTD, "where_the_air_goes.png" if CW else "where_the_air_goes_other_direction.png")
    fig.savefig(out, facecolor="white"); print("wrote", out)


if __name__ == "__main__":
    main()
