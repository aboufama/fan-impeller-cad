"""Comparison figure for deliverables/xfoil_dat: one panel per saw cut, CAD vs photo outlines.

Each outline is drawn as delivered, in its own normalised coordinates (chord = 1, LE at (0,0),
upper = +Z / suction face up).  Run from anywhere; writes deliverables/xfoil_dat/cuts_overview.png.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
D = os.path.join(REPO, "deliverables/xfoil_dat")
OUT = os.path.join(D, "cuts_overview.png")

BLUE = "#257de0"      # CAD, sharp TE (the XFOIL file)
DARK = "#0f4a96"      # photo, main view of the cut
ORANGE = "#e76624"    # photo, second view of the same face
GREY_LINE = "#9a9a9a" # CAD as built (rounded TE)
GREY_DOT = "#6b6b6b"  # photo 09 (root or 6|7, unsure)
INK = "#1d1d1f"
INK2 = "#4a4a4f"
GRID = "#e8e8ea"
SPINE = "#bdbdc2"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "text.color": INK,
    "axes.labelcolor": INK2,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "axes.edgecolor": SPINE,
})

cad = json.load(open(os.path.join(REPO, "analysis/xfoil_dat/cad_cuts.json")))
cuts = {c["cut"]: c for c in cad["cuts"]}
order = ["root", "6|7", "5|6", "4|5", "3|4", "2|3", "1|2"]
fname = {"root": "cut_root", "6|7": "cut_6-7", "5|6": "cut_5-6", "4|5": "cut_4-5",
         "3|4": "cut_3-4", "2|3": "cut_2-3", "1|2": "cut_1-2"}

# photos per cut: (file relative to D, label, colour, linestyle)
photos = {
    "root": [("photos/photo13_cut_root.dat", "photo 13", DARK, (0, (5, 2.5))),
             ("photos/extra_views/photo12_cut_root.dat", "photo 12 (same face as 13)", ORANGE, (0, (5, 2.5))),
             ("photos/extra_views/photo09_cut_root-or-6-7.dat", "photo 09 (root or 6|7;\ntrailing end unsure)", GREY_DOT, (0, (1.2, 1.8)))],
    "6|7": [("photos/photo10_cut_6-7.dat", "photo 10 (6|7, or 5|6)", DARK, (0, (5, 2.5)))],
    "5|6": [("photos/photo11_cut_5-6.dat", "photo 11 (5|6, or 4|5)", DARK, (0, (5, 2.5)))],
    "4|5": [("photos/photo08_cut_4-5.dat", "photo 08", DARK, (0, (5, 2.5)))],
    "3|4": [("photos/photo07_cut_3-4.dat", "photo 07", DARK, (0, (5, 2.5)))],
    "2|3": [("photos/photo06_cut_2-3.dat", "photo 06 (2|3, or 1|2)", DARK, (0, (5, 2.5)))],
    "1|2": [("photos/photo04_cut_1-2.dat", "photo 04", DARK, (0, (5, 2.5))),
            ("photos/extra_views/photo03_cut_1-2.dat", "photo 03 (same face as 04)", ORANGE, (0, (5, 2.5)))],
}


def load(rel):
    return np.loadtxt(os.path.join(D, rel), skiprows=1)


XL = (-0.02, 1.03)
YL = (-0.09, 0.125)

fig_w = 11.0
left, right_ax = 0.055, 0.715          # axes span in figure fraction
ax_w_in = (right_ax - left) * fig_w
ax_h_in = ax_w_in * (YL[1] - YL[0]) / (XL[1] - XL[0])
row_in = ax_h_in + 0.62                 # axes + title + gap
top_in = 1.55                           # header
bot_in = 0.45                           # x label
fig_h = top_in + 7 * row_in + bot_in

fig = plt.figure(figsize=(fig_w, fig_h))
fig.patch.set_facecolor("white")

fig.text(left, 1 - 0.30 / fig_h, "Blade sections at the seven saw cuts: CAD files and photo traces",
         fontsize=15, fontweight="bold", color=INK, va="top")
fig.text(left, 1 - 0.68 / fig_h,
         "Each outline as its .dat file has it: chord = 1, leading edge (the raised, high-z edge) on the left, "
         "suction (+Z) face up, equal x and y scale.",
         fontsize=10, color=INK2, va="top")
fig.text(left, 1 - 0.93 / fig_h,
         "Photo outlines cover only the visible chord (x = 0 is where the fingers held the strip) and end in a "
         "blunt base. Hub at the top, tip at the bottom.",
         fontsize=10, color=INK2, va="top")
fig.legend(handles=[Line2D([], [], color=BLUE, lw=2.0, label="CAD, sharp trailing edge (the XFOIL file)"),
                    Line2D([], [], color=GREY_LINE, lw=1.0, label="CAD as built, rounded trailing edge"),
                    Line2D([], [], color=DARK, lw=1.5, ls=(0, (5, 2.5)), label="photo trace (named at the right)")],
           loc="upper left", bbox_to_anchor=(left - 0.006, 1 - 1.13 / fig_h), ncol=3, frameon=False, fontsize=9.5,
           handlelength=3.2, columnspacing=1.8, borderaxespad=0.0)

for i, cut in enumerate(order):
    c = cuts[cut]
    y_top_in = top_in + i * row_in + 0.36
    bottom = 1 - (y_top_in + ax_h_in) / fig_h
    ax = fig.add_axes([left, bottom, right_ax - left, ax_h_in / fig_h])
    ax.set_xlim(*XL)
    ax.set_ylim(*YL)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticks([-0.05, 0, 0.05, 0.10])
    ax.tick_params(labelsize=8.5, length=2.5, width=0.6)
    if i < len(order) - 1:
        ax.set_xticklabels([])
    else:
        ax.set_xlabel("x / chord", fontsize=9.5)
    ax.grid(True, color=GRID, lw=0.6, zorder=0)
    for s in ax.spines.values():
        s.set_linewidth(0.6)
    ax.axhline(0, color="#d3d3d7", lw=0.7, zorder=1)

    r0, r1 = c["outline_r_range_mm"]
    chord = c["sharp_te"]["chord_mm"]
    name = "Root cut" if cut == "root" else f"Cut {cut}"
    ax.set_title(f"{name}   ·   r {r0:.1f}–{r1:.1f} mm   ·   chord {chord:.1f} mm",
                 loc="left", fontsize=11, fontweight="bold", color=INK, pad=5)

    handles = []
    asb = load(f"cad_asbuilt_roundTE/{fname[cut]}.dat")
    ax.plot(asb[:, 0], asb[:, 1], color=GREY_LINE, lw=1.0, zorder=2)
    shp = load(f"cad_sharp_te/{fname[cut]}.dat")
    ax.plot(shp[:, 0], shp[:, 1], color=BLUE, lw=2.0, zorder=4, solid_joinstyle="round")
    for rel, lab, col, ls in photos[cut]:
        p = load(rel)
        lw = 1.5 if col != GREY_DOT else 1.4
        ax.plot(p[:, 0], p[:, 1], color=col, lw=lw, ls=ls, zorder=3 if col != DARK else 5,
                dash_capstyle="butt")
        handles.append(Line2D([], [], color=col, lw=lw, ls=ls, label=lab))
    leg = ax.legend(handles=handles, loc="center left", bbox_to_anchor=(1.015, 0.5), frameon=False,
                    fontsize=9, handlelength=3.2, labelspacing=0.45, borderaxespad=0.0)
    for t in leg.get_texts():
        t.set_color(INK)
    if i == 0:
        ax.text(0.0, YL[1] - 0.012, "LE", fontsize=8.5, color=INK2, ha="left", va="top")
        ax.text(1.0, YL[1] - 0.012, "TE", fontsize=8.5, color=INK2, ha="right", va="top")

fig.savefig(OUT, dpi=150, facecolor="white")
print("wrote", OUT, "size in:", fig_w, round(fig_h, 2))
