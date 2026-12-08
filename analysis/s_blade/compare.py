"""Compare the CFD of the three blades (less S / as built / more S): flow, thrust, power and the swirl they leave in the air.

  python3 analysis/s_blade/compare.py        ->  deliverables/s_blade/swirl_comparison.png, deliverables/s_blade/results.json
  python3 analysis/s_blade/compare.py --cw   ->  swirl_comparison_real_direction.png, results_real_direction.json: turning
                                                 clockwise seen from the closed hub face (counter-clockwise from the motor
                                                 side, the way the real fan turns), air leaving toward +Z.  Runs
                                                 ring_cw_h102 (variants: analysis/naca_blade/cfd_s_k*/runs/ring_cw_h102,
                                                 made by analysis/naca_blade/run_cfd_rot.sh); drawn flipped so the air
                                                 still goes down the page

Runs: as built = analysis/cfd/runs/ring_ccw_h102 (the coarse baseline), variants = analysis/s_blade/cfd_k*/runs/ring_ccw_h102,
all on the same settings (sharp 9 in ring, CCW 1250 rpm, h0 = 0.1024 m, 500 iterations).
"""
import glob, json, math, os, sys
import numpy as np
from scipy.interpolate import griddata
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUTD = os.path.join(ROOT, "deliverables", "s_blade")
for f in glob.glob("/usr/share/fonts/opentype/inter/Inter-*.otf"):
    font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Inter", "font.size": 11})
RUNS = [("0.30", "Way less S", "#257de0", os.path.join(HERE, "cfd_k0.30", "runs", "ring_ccw_h102")),
        ("1.00", "As built", "#1d2330", os.path.join(ROOT, "analysis", "cfd", "runs", "ring_ccw_h102")),
        ("1.70", "Way more S", "#e76624", os.path.join(HERE, "cfd_k1.70", "runs", "ring_ccw_h102"))]
CW = "--cw" in sys.argv
if CW:
    NB = os.path.join(ROOT, "analysis", "naca_blade")
    RUNS = [("0.30", "Way less S", "#257de0", os.path.join(NB, "cfd_s_k0.30", "runs", "ring_cw_h102")),
            ("1.00", "As built", "#1d2330", os.path.join(ROOT, "analysis", "cfd", "runs", "ring_cw_h102")),
            ("1.70", "Way more S", "#e76624", os.path.join(NB, "cfd_s_k1.70", "runs", "ring_cw_h102"))]
SG = -1.0 if CW else 1.0                 # +1: air leaves toward -Z and the rotor turns +theta; -1: the reverse
EXIT, JET1, ZEXIT = ("planeZexitPlus", "jetPlus01", 0.0061) if CW else ("planeZexitMinus", "jetMinus01", -0.041)
TAG = "_real_direction" if CW else ""
RHO = 1.2
CFM = 2118.88


def last(run, sub):
    d = [x for x in glob.glob(os.path.join(run, "postProcessing", sub, "*")) if os.path.isdir(x)]
    return max(d, key=lambda x: float(os.path.basename(x)))


def ring_profile(run, sub, tag, dr=0.0025, rmax=0.2):
    """azimuthal means on a z = const plane: r, axial speed downstream (+ = toward -Z), swirl speed (+ = with the rotor)"""
    U = np.loadtxt(os.path.join(last(run, sub), f"U_{tag}.raw"), comments="#")
    r = np.hypot(U[:, 0], U[:, 1]); th = np.arctan2(U[:, 1], U[:, 0])
    ut = SG * (-U[:, 3] * np.sin(th) + U[:, 4] * np.cos(th)); ua = -SG * U[:, 5]
    edges = np.arange(0, rmax + dr, dr); rc = 0.5 * (edges[1:] + edges[:-1])
    i = np.digitize(r, edges) - 1; ok = (i >= 0) & (i < len(rc))
    cnt = np.bincount(i[ok], minlength=len(rc)).astype(float)
    mean = lambda v: np.bincount(i[ok], weights=v[ok], minlength=len(rc)) / np.maximum(cnt, 1)
    va, vt = mean(ua), mean(ut)
    good = cnt >= 3                                # bins with too few samples: fill from the neighbours
    va = np.interp(rc, rc[good], va[good]); vt = np.interp(rc, rc[good], vt[good])
    # flux-weighted over the forward-flowing part of the plane: how fast the air spins for how fast it goes
    dA = 2 * np.pi * rc * dr; f = np.clip(va, 0, None) * dA
    swirl_m = float((f * vt).sum() / f.sum()); axial_m = float((f * va).sum() / f.sum())
    return rc, va, vt, swirl_m, axial_m


def meridional(run, rmax=0.2, z0=-0.40, z1=0.12, n=(160, 420)):
    """swirl speed on the plane y = 0, both halves folded onto r = |x|; Z is the downstream-down coordinate
    (z for counter-clockwise, -z for clockwise)"""
    U = np.loadtxt(os.path.join(last(run, "planes"), "U_planeY0.raw"), comments="#")
    R, Z = np.meshgrid(np.linspace(0, rmax, n[0]), np.linspace(z0, z1, n[1]))
    out = []
    for sgn in (1, -1):
        m = np.sign(U[:, 0]) == sgn
        out.append(griddata(np.column_stack((np.abs(U[m, 0]), SG * U[m, 2])), SG * sgn * U[m, 4], (R, Z), method="linear"))
    return R, Z, np.nanmean(np.stack(out), axis=0)


def main():
    os.makedirs(OUTD, exist_ok=True)
    res, data = {}, {}
    for k, name, col, run in RUNS:
        if not os.path.exists(os.path.join(run, "summary.json")):
            print("missing", run); continue
        S = json.load(open(os.path.join(run, "summary.json")))
        D = json.load(open(os.path.join(run, "diagnosis.json"))) if os.path.exists(os.path.join(run, "diagnosis.json")) else {}
        ex = ring_profile(run, "planes", EXIT)
        j1 = ring_profile(run, "jetPlanes", JET1, rmax=0.3)
        data[k] = dict(ex=ex, j1=j1, mer=meridional(run))
        res[k] = {"name": name, "camber_factor": float(k), "Q_m3s": S["Q_m3s"], "cfm": S["Q_m3s"] * CFM,
                  "thrust_N": S["thrust_N"], "shaft_power_W": S["shaft_power_W"], "torque_Nm": S["torque_Nm"],
                  "converged": S.get("converged"), "Q_variation_last_iters_percent": S.get("Q_variation_last_iters_percent"),
                  "exit_plane_z_m": ZEXIT,
                  "exit_swirl_speed_flux_weighted_ms": ex[3], "exit_axial_speed_flux_weighted_ms": ex[4],
                  "exit_swirl_angle_deg": math.degrees(math.atan2(ex[3], ex[4])),
                  "swirl_0p1m_flux_weighted_ms": j1[3], "axial_0p1m_flux_weighted_ms": j1[4],
                  "swirl_angle_0p1m_deg": math.degrees(math.atan2(j1[3], j1[4])),
                  "swirl_angular_momentum_flux_0p1m_Nm": (D.get("jet_0p1m") or {}).get("swirl_angular_momentum_flux_Nm")}
        print(f"{name:12s} Q {res[k]['cfm']:6.1f} CFM  thrust {S['thrust_N']:.3f} N  power {S['shaft_power_W']:.2f} W  "
              f"exit swirl {ex[3]:.2f} m/s vs axial {ex[4]:.2f} m/s -> {res[k]['exit_swirl_angle_deg']:.1f} deg")
    json.dump(res, open(os.path.join(OUTD, f"results{TAG}.json"), "w"), indent=1)

    ks = [r[0] for r in RUNS if r[0] in data]
    fig = plt.figure(figsize=(15, 11.5), dpi=130)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1.0], hspace=0.28, wspace=0.22)
    vmax = max(np.nanpercentile(data[k]["mer"][2], 99.5) for k in ks)
    for j, (k, name, col, run) in enumerate(RUNS):
        ax = fig.add_subplot(gs[0, j])
        if k not in data:
            ax.set_axis_off(); continue
        R, Z, vt = data[k]["mer"]
        im = ax.pcolormesh(R * 1e3, Z * 1e3, np.clip(vt, 0, None), cmap="Blues", vmin=0, vmax=vmax, shading="auto", rasterized=True)
        ax.add_patch(plt.Rectangle((114.3, -40 if not CW else -5), 100, 45, color="#9aa1aa", lw=0))   # the wall with the 9 in opening
        ax.add_patch(plt.Rectangle((0, -27 if not CW else -0.7), 39.6, 27.7, color="#c9ced6", lw=0))  # hub
        ax.plot([40, 105.4], [-17 * SG] * 2, color="#e76624" if k == "1.70" else col, lw=5, solid_capstyle="butt", alpha=0.9)
        ax.set_aspect("equal"); ax.set_xlim(0, 200); ax.set_ylim(-400, 120)
        ax.set_title(f"{name}:  {res[k]['cfm']:.0f} CFM", loc="left", fontsize=14, fontweight="bold", color=col)
        ax.set_xlabel("radius, mm", color="#444"); ax.tick_params(colors="#555", labelsize=9)
        if j == 0:
            ax.set_ylabel(("z, mm" if not CW else "z, mm, flipped") + "  (air goes down)", color="#444")
        for s in ax.spines.values():
            s.set_color("#c9ced8")
    cax = fig.add_axes([0.915, 0.555, 0.01, 0.32]); cb = fig.colorbar(im, cax=cax)
    cb.set_label("swirl speed, m/s (how fast the air spins around the axis)", color="#444"); cb.outline.set_edgecolor("#c9ced8")
    # profiles just past the opening
    for j, (idx, lab) in enumerate([(2, "swirl speed, m/s"), (1, "axial speed, m/s")]):
        ax = fig.add_subplot(gs[1, j])
        for k, name, col, run in RUNS:
            if k in data:
                rc, va, vt, *_ = data[k]["ex"]
                ax.plot(rc * 1e3, data[k]["ex"][idx], color=col, lw=2.6 if k == "1.00" else 2.0, label=name)
        ax.axvspan(0, 39.6, color="#eef1f5", lw=0); ax.axvline(105.4, color="#9aa1aa", lw=1, ls="--")
        ax.text(106.5, ax.get_ylim()[1] * 0.92 if j == 0 else 0.2, "blade tip", fontsize=9, color="#666")
        ax.set_xlim(0, 125); ax.grid(color="#e3e6ec"); ax.set_xlabel("radius, mm", color="#444")
        ax.set_title(("Swirl" if j == 0 else "Axial speed") + f" just past the opening (z = {1e3 * ZEXIT:+.0f} mm)".replace("-", "−"),
                     loc="left", fontsize=12.5)
        ax.set_ylabel(lab, color="#444"); ax.tick_params(colors="#555", labelsize=9)
        for s in ax.spines.values():
            s.set_color("#c9ced8")
        if j == 0:
            ax.legend(frameon=False, fontsize=10.5, loc="upper left")
    # numbers
    ax = fig.add_subplot(gs[1, 2]); ax.set_axis_off()
    rows = [("Airflow", "cfm", "{:.0f}"), ("Thrust, N", "thrust_N", "{:.2f}"), ("Motor power, W", "shaft_power_W", "{:.2f}"),
            ("Swirl angle at exit", "exit_swirl_angle_deg", "{:.0f}°"), ("Swirl angle 0.1 m out", "swirl_angle_0p1m_deg", "{:.0f}°"),
            ("Swirl ÷ axial speed", None, None)]
    if CW:      # turning this way the air spreads sideways: 0.1 m out there is little or no forward flow to measure
        rows = [r for r in rows if r[1] != "swirl_angle_0p1m_deg"]
    ax.text(0.0, 1.0, "Per impeller, 1250 rpm, 9 in ring (airflow in CFM)", fontsize=12.5, va="top", transform=ax.transAxes)
    xs = [0.62, 0.79, 0.96]
    for c, (k, name, col, run) in enumerate(RUNS):
        ax.text(xs[c], 0.88, name.replace("Way less S", "Less S").replace("Way more S", "More S"), color=col, fontweight="bold", ha="center", va="top",
                fontsize=10.5, transform=ax.transAxes)
    for i, (lab, key, fmt) in enumerate(rows):
        y = 0.70 - 0.12 * i
        ax.text(0.0, y, lab, fontsize=11, color="#333", va="center", transform=ax.transAxes)
        for c, (k, name, col, run) in enumerate(RUNS):
            if k not in res:
                continue
            v = (fmt.format(res[k][key]) if key else f"{res[k]['exit_swirl_speed_flux_weighted_ms'] / res[k]['exit_axial_speed_flux_weighted_ms']:.2f}")
            ax.text(xs[c], y, v, fontsize=11.5, ha="center", va="center", transform=ax.transAxes,
                    fontweight="bold" if k == "1.00" else "normal", color="#111")
    fig.text(0.012, 0.985, "What the S does to the air: same fan, same speed, only the blade camber changed", fontsize=17,
             fontweight="bold", va="top")
    fig.text(0.012, 0.957, ("Fan turning the way the real one does (counter-clockwise seen from the motor side).\n" if CW else "")
             + "OpenFOAM, one impeller at 1250 rpm in a 9 in opening.  Top: swirl speed on a slice through the axis "
             "(the blades sit in the orange/black band).  Swirl angle = how far the air leaving the fan is turned from straight.",
             fontsize=11, color="#444", va="top", linespacing=1.5)
    fig.savefig(os.path.join(OUTD, f"swirl_comparison{TAG}.png"), bbox_inches="tight", facecolor="white")
    print("wrote", os.path.join(OUTD, f"swirl_comparison{TAG}.png"))


if __name__ == "__main__":
    main()
