#!/usr/bin/env python3
"""Figures of the airflow study -> deliverables/airflow/*.png

    python3 analysis/make_figures.py            # all figures
    python3 analysis/make_figures.py flow       # one of: compare, flow, curve, housing

Inputs: analysis/airflow_summary.json (the numbers quoted in deliverables/AIRFLOW.md) and the sampled CFD fields in
analysis/cfd/plot_data/.  Colours mean the same in every figure: blue = counter-clockwise seen from the closed hub face
("other direction"), orange = clockwise (the real fan, "real direction"),
grey = figures published or measured by others (and context lines); one blue ramp for speed."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle, FancyBboxPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFD = os.path.join(ROOT, "analysis", "cfd")
OUT = os.path.join(ROOT, "deliverables", "airflow")
CFM = 2118.88

INK, INK2, GRID, AXIS, SURF = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
BLUE, ORANGE, GREY, GREY2 = "#257de0", "#f47230", "#9a9a9a", "#7a7a7a"
SPEED = LinearSegmentedColormap.from_list("speed", ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.labelcolor": INK2,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "xtick.color": INK2, "ytick.color": INK2,
    "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "axes.titlesize": 10, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 8.5,
})


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print("wrote", os.path.relpath(path, ROOT))


def bar_h(ax, y, x1, h_px, color, zorder=3):
    """Horizontal bar from 0 to x1, h_px pixels thick: square at the baseline, 4 px rounded at the data end."""
    fig = ax.figure
    fig.canvas.draw()
    inv = ax.transData.inverted()
    (x0d, y0d), (x1d, y1d) = inv.transform((0, 0)), inv.transform((1, 1))
    dx, dy = abs(x1d - x0d), abs(y1d - y0d)                 # data units per pixel
    px = fig.dpi / 100.0                                    # the specs are in CSS pixels (100 per inch here)
    h, r = h_px * px * dy, 4 * px * dx
    box = FancyBboxPatch((-4 * r, y - h / 2), x1 + 4 * r, h, boxstyle=f"round,pad=0,rounding_size={r}",
                         mutation_aspect=dy / dx, fc=color, ec="none", zorder=zorder)
    ax.add_patch(box)
    box.set_clip_path(Rectangle((0, y - h), max(x1, 0) + r, 2 * h, transform=ax.transData))
    return box


# Short on-figure text for slides; the long notes stay in airflow_summary.json and AIRFLOW.md.
# Direction names: clockwise seen from the closed hub face = the real fan = "real direction".
COMPARE_SHORT = {
    ("Simulation (CFD), plain 9 in opening", "ccw"): ("CFD, plain 9 in opening", "other direction"),
    ("Simulation (CFD), plain 9 in opening", "cw"): ("CFD, plain 9 in opening", "real direction"),
    ("Blade-element theory, same opening", "ccw"): ("Blade-element theory", None),
    ("XFOIL strip estimate, three housing cases", "ccw"): ("XFOIL strip estimate", None),
    ("Simulation, close-fitting rounded duct", "ccw"): ("CFD, close-fitting duct", None),
    ("Blade theory, ideal duct (upper bound)", "ccw"): ("Blade theory, ideal duct", "upper bound"),
    ("Published for the Utilitech WDF9-1", "outside"): ("Utilitech WDF9-1, published", None),
    ("Box test of the sibling WDF9-1S", "outside"): ("WDF9-1S box test", None),
    ("One listing of the sibling WDF9-2", "outside"): ("WDF9-2 listing", None),
    ("Catalogue fans of this size at 1250 RPM", "outside"): ("Catalogue fans, same size", "scaled to 1250 RPM"),
    ("Certified 200 mm wall fans at 1250 RPM", "outside"): ("Certified 200 mm wall fans", "scaled to 1250 RPM"),
}
HOUSING_SHORT = {
    "Plain 9 in opening, sharp edges": ("Plain 9 in opening", "tip gap 8.9 mm"),
    "Same opening, rounded edges": ("Rounded edges", "edge radius 15 mm"),
    "Wider opening, sharp edges": ("Wider opening (250 mm)", "tip gap 19.6 mm"),
    "Close-fitting rounded duct": ("Close-fitting rounded duct", "tip gap 3 mm"),
    "No housing (bare rotor), medium mesh": ("No housing (bare rotor)", None),
}


def clean_axes(ax, grid="x"):
    ax.grid(axis=grid, color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


# ---------------------------------------------------------------------------------------------------------
# flow field on the plane y = 0 for the two rotation directions
# ---------------------------------------------------------------------------------------------------------
def rotor_section():
    """Outline of the impeller cut by the plane y = 0.2 mm, as (z, x) polygons in metres."""
    import trimesh
    m = trimesh.load(os.path.join(ROOT, "deliverables", "fan.stl"), process=True)
    sec = m.section(plane_origin=[0, 0.2, 0], plane_normal=[0, 1, 0])
    polys = []
    for ent in sec.entities:
        P = sec.vertices[ent.points] * 1e-3
        polys.append(np.c_[P[:, 2], P[:, 0]])
    return polys


def flow_panel(ax, run, title, polys, ring_r=0.1143, wall=(-0.040, 0.005), vmax=6.0, zlim=(-0.42, 0.42), xlim=(-0.26, 0.26)):
    from scipy.interpolate import griddata
    d = np.genfromtxt(os.path.join(CFD, "plot_data", f"{run}_planeY0.csv"), delimiter=",", names=True)
    z, x = d["z_m"], d["x_m"]
    spd = np.sqrt(d["Ux_ms"] ** 2 + d["Uy_ms"] ** 2 + d["Uz_ms"] ** 2)
    gz, gx = np.meshgrid(np.linspace(*zlim, 421), np.linspace(*xlim, 261))
    S = griddata((z, x), spd, (gz, gx), method="linear")
    Uz = griddata((z, x), d["Uz_ms"], (gz, gx), method="linear")
    Ux = griddata((z, x), d["Ux_ms"], (gz, gx), method="linear")
    im = ax.pcolormesh(gz, gx, S, cmap=SPEED, vmin=0, vmax=vmax, shading="auto", rasterized=True, zorder=1)
    ax.streamplot(gz, gx, np.nan_to_num(Uz), np.nan_to_num(Ux), density=1.1, color="#191919", linewidth=0.45,
                  arrowsize=0.6, zorder=2)
    for sgn in (-1, 1):                                    # the wall with its opening
        y0 = ring_r if sgn > 0 else xlim[0]
        ax.add_patch(Rectangle((wall[0], y0), wall[1] - wall[0], (xlim[1] - ring_r), color="#b8b8b8", lw=0, zorder=4))
    ax.add_patch(Rectangle((-0.02704, -0.0398), 0.02704 + 0.0007, 0.0796, color="#4a4a4a", lw=0, zorder=5))   # hub (closed in the CFD)
    for P in polys:
        ax.fill(P[:, 0], P[:, 1], color="#4a4a4a", lw=0, zorder=5)
    ax.set_xlim(*zlim); ax.set_ylim(*xlim); ax.set_aspect("equal")
    ax.set_title(title)
    ax.set_xticks([-0.4, -0.2, 0, 0.2, 0.4]); ax.set_yticks([-0.2, 0, 0.2])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    return im


def fig_flow(S=None):
    polys = rotor_section()
    fig, axes = plt.subplots(3, 1, figsize=(8.0, 13.6), constrained_layout=True)
    S = S or {}
    lab = S.get("flow_titles", {})
    im = flow_panel(axes[0], "ring_ccw_h077", lab.get("ccw", "Other direction: straight jet toward the motor side"), polys)
    flow_panel(axes[1], "ring_cw_h077", lab.get("cw1", "Real direction, pattern 1: flow clings to the wall"), polys)
    flow_panel(axes[2], "ring_cw_h060", lab.get("cw2", "Real direction, pattern 2: wide swirling cone"), polys)
    for ax in axes:
        ax.set_ylabel("across the opening (m)")
        bb = dict(boxstyle="round,pad=0.25", fc=SURF, ec="none", alpha=0.85)
        ax.text(-0.41, -0.247, "motor side", ha="left", va="bottom", fontsize=8.5, color=INK2, zorder=6, bbox=bb)
        ax.text(0.41, -0.247, "closed hub side", ha="right", va="bottom", fontsize=8.5, color=INK2, zorder=6, bbox=bb)
    axes[-1].set_xlabel("along the axis (m)")
    cb = fig.colorbar(im, ax=axes, shrink=0.36, aspect=28, pad=0.02)
    cb.set_label("air speed (m/s)"); cb.outline.set_visible(False); cb.ax.tick_params(length=0)
    fig.suptitle("Air speed around one impeller",
                 x=0.01, ha="left", fontsize=11.5, fontweight="bold")
    save(fig, "flow_field.png")


# ---------------------------------------------------------------------------------------------------------
# the computed flow against published and measured figures (pair of impellers, CFM)
# ---------------------------------------------------------------------------------------------------------
def fig_compare(S):
    rows = S["compare"]["rows"]                      # label, kind ("ccw" / "cw" / "outside"), best, low, high, note
    n = len(rows)
    fig, ax = plt.subplots(figsize=(8.0, 0.44 * n + 1.5))
    fig.subplots_adjust(left=0.40, right=0.95, top=1 - 0.75 / (0.44 * n + 1.5), bottom=0.62 / (0.44 * n + 1.5))
    xmax = S["compare"].get("xmax", 1000)
    ax.set_xlim(0, xmax); ax.set_ylim(n - 0.5, -0.5)
    clean_axes(ax)
    col = {"ccw": BLUE, "cw": ORANGE, "outside": GREY2}
    num = lambda v: f"{v:.0f}" if abs(v - round(v)) < 1e-9 else f"{v:.1f}"
    rows = [dict(r, label=COMPARE_SHORT.get((r["label"], r["kind"]), (r["label"], None))[0],
                 note=COMPARE_SHORT.get((r["label"], r["kind"]), (None, None))[1]) for r in rows]
    for i, r in enumerate(rows):
        bar_h(ax, i, r["best"], 14, col[r["kind"]])
        end = r["best"]
        if r.get("low") is not None and r.get("high") is not None:
            ax.plot([r["low"], r["high"]], [i, i], color=INK, linewidth=1.2, solid_capstyle="butt", zorder=4)
            for v in (r["low"], r["high"]):
                ax.plot([v, v], [i - 0.13, i + 0.13], color=INK, linewidth=1.2, zorder=4)
            end = max(end, r["high"])
        ax.text(end + xmax * 0.012, i, num(r["best"]), va="center", ha="left", fontsize=9, color=INK, fontweight="bold")
        ax.text(-xmax * 0.015, i - (0.17 if r.get("note") else 0), r["label"], va="center", ha="right", fontsize=9, color=INK)
        if r.get("note"):
            ax.text(-xmax * 0.015, i + 0.22, r["note"], va="center", ha="right", fontsize=7.5, color=INK2)
    ax.set_yticks([])
    ax.spines["left"].set_color(AXIS); ax.spines["bottom"].set_visible(False)
    ax.set_xlabel("airflow of the twin unit (CFM)")
    h = [Rectangle((0, 0), 1, 1, fc=BLUE, ec="none"), Rectangle((0, 0), 1, 1, fc=ORANGE, ec="none"),
         Rectangle((0, 0), 1, 1, fc=GREY2, ec="none"), plt.Line2D([0], [0], color=INK, linewidth=1.2)]
    fig.legend(h, ["computed, other direction", "computed, real direction", "published or measured", "range"],
               loc="upper left", bbox_to_anchor=(0.01, 1 - 0.36 / (0.44 * n + 1.5)), ncol=4, handlelength=1.2, columnspacing=1.4)
    fig.suptitle("Twin-fan airflow at 1250 RPM: computed vs published", x=0.01, y=0.985, ha="left", fontsize=11.5, fontweight="bold")
    save(fig, "comparison.png")


# ---------------------------------------------------------------------------------------------------------
# fan curve: flow against back pressure, and what grilles would cost
# ---------------------------------------------------------------------------------------------------------
def fig_curve(S):
    C = S["curve"]
    fig, ax = plt.subplots(figsize=(8.0, 4.6))
    fig.subplots_adjust(left=0.09, right=0.90, top=0.84, bottom=0.12)
    clean_axes(ax, "both")
    q = np.linspace(0, C["xmax"], 200)
    for K in C["K"]:                                           # system curves dp = K rho/2 (Q/A)^2
        dp = K * 0.5 * 1.2 * (q / CFM / C["area_m2"]) ** 2
        ax.plot(q, dp, color=GREY, linewidth=1.0, zorder=2)
        m = dp < C["ymax"] * 0.97
        ax.text(q[m][-1] + 2, min(dp[m][-1], C["ymax"] * 0.97), f"K = {K:g}", fontsize=8, color=INK2, va="center", ha="left")
    for d, colr in (("CCW", BLUE), ("CW", ORANGE)):
        pts = sorted(C["points"][d], key=lambda p: p["bp"])
        for a, b in zip(pts[:-1], pts[1:]):                    # a segment that ends in a point that did not settle is dashed
            ok = a.get("settled", True) and b.get("settled", True)
            ax.plot([a["cfm"], b["cfm"]], [a["bp"], b["bp"]], color=colr, linewidth=2, solid_capstyle="round", zorder=3,
                    linestyle="-" if ok else (0, (4, 3)))
        for p in pts:
            ax.plot(p["cfm"], p["bp"], "o", ms=7.5, mfc=colr if p.get("settled", True) else SURF, mec=colr if not p.get("settled", True) else SURF,
                    mew=1.6, zorder=4)
    ax.set_xlim(0, C["xmax"]); ax.set_ylim(-C["ymax"] * 0.05, C["ymax"])
    ax.set_xlabel("airflow of one impeller (CFM)"); ax.set_ylabel("back pressure (Pa)")
    h = [plt.Line2D([0], [0], color=BLUE, lw=2, marker="o", ms=7, mec=SURF), plt.Line2D([0], [0], color=ORANGE, lw=2, marker="o", ms=7, mec=SURF),
         plt.Line2D([0], [0], color=GREY, lw=1), plt.Line2D([0], [0], color=INK2, lw=0, marker="o", ms=7, mfc=SURF, mec=INK2, mew=1.4)]
    fig.legend(h, ["other direction", "real direction", "grille resistance K", "not settled"], loc="upper left",
               bbox_to_anchor=(0.01, 0.92), ncol=4, handlelength=1.6, columnspacing=1.6)
    fig.suptitle("Airflow vs back pressure, one impeller", x=0.01, y=0.97, ha="left", fontsize=11.5, fontweight="bold")
    save(fig, "fan_curve.png")


# ---------------------------------------------------------------------------------------------------------
# housing variants, both directions (one impeller, CFM)
# ---------------------------------------------------------------------------------------------------------
def fig_housing(S):
    H = S["housing"]
    rows = [dict(r, label=HOUSING_SHORT.get(r["label"], (r["label"], r.get("note")))[0],
                 note=HOUSING_SHORT.get(r["label"], (r["label"], r.get("note")))[1]) for r in H["rows"]]   # label, note, ccw, cw
    n = len(rows)
    hgt = 0.62 * n + 1.5
    fig, ax = plt.subplots(figsize=(8.0, hgt))
    fig.subplots_adjust(left=0.33, right=0.95, top=1 - 0.75 / hgt, bottom=0.62 / hgt)
    ax.set_xlim(0, H["xmax"]); ax.set_ylim(n - 0.5, -0.5)
    clean_axes(ax)
    for i, r in enumerate(rows):
        for off, key, colr in ((-0.17, "ccw", BLUE), (0.17, "cw", ORANGE)):
            v = r.get(key)
            if v is None:
                ax.text(H["xmax"] * 0.012, i + off, "not run", va="center", ha="left", fontsize=8, color=INK2)
                continue
            bar_h(ax, i + off, v, 11, colr)
            t = ax.text(v + H["xmax"] * 0.012, i + off, f"{v:.0f}", va="center", ha="left", fontsize=9, color=INK, fontweight="bold")
            if r.get(key + "_settled") is False:               # the run still fluctuates: say so next to the value
                ax.annotate("  not settled", xy=(1, 0.5), xycoords=t, va="center", ha="left", fontsize=7.5, color=INK2)
        ax.text(-H["xmax"] * 0.015, i - (0.15 if r.get("note") else 0), r["label"], va="center", ha="right", fontsize=9, color=INK)
        if r.get("note"):
            ax.text(-H["xmax"] * 0.015, i + 0.18, r["note"], va="center", ha="right", fontsize=7.5, color=INK2)
    ax.set_yticks([])
    ax.spines["left"].set_color(AXIS); ax.spines["bottom"].set_visible(False)
    ax.set_xlabel("airflow of one impeller (CFM)")
    h = [Rectangle((0, 0), 1, 1, fc=BLUE, ec="none"), Rectangle((0, 0), 1, 1, fc=ORANGE, ec="none")]
    fig.legend(h, ["other direction", "real direction"], loc="upper left",
               bbox_to_anchor=(0.01, 1 - 0.36 / hgt), ncol=2, handlelength=1.2, columnspacing=1.6)
    fig.suptitle("Airflow in different housings, one impeller", x=0.01, y=0.985, ha="left", fontsize=11.5, fontweight="bold")
    save(fig, "housing.png")


if __name__ == "__main__":
    which = sys.argv[1:] or ["compare", "flow", "curve", "housing"]
    sp = os.environ.get("AIRFLOW_SUMMARY") or os.path.join(ROOT, "analysis", "airflow_summary.json")
    S = json.load(open(sp)) if os.path.exists(sp) else {}
    for name, fn in (("compare", fig_compare), ("flow", fig_flow), ("curve", fig_curve), ("housing", fig_housing)):
        if name in which and (name == "flow" or name in S):
            fn(S)
