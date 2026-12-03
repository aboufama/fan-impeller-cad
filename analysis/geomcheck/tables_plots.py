"""Tables (CSV + markdown) and figures for the geometry audit; called by geomcheck.py."""
import csv, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, INK2, GRID_C, SURF = "#191919", "#666666", "#e4e4e4", "#ffffff"
C1, C2, C3 = "#257de0", "#f47230", "#00b894"          # categorical slots 1-3 of the validated palette
CFM = 2118.88


def style(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID_C)
    ax.tick_params(colors=INK2, labelsize=8, length=0)
    ax.grid(True, color=GRID_C, linewidth=0.6)
    ax.set_axisbelow(True)


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def run(res, keep, ref, out):
    rows = res["compare_json_radii"]
    # ------------------------------------------------------------------ table 1: STL against sections.json
    with open(os.path.join(out, "compare_sections.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["r_mm", "chord_stl_mm", "chord_json_mm", "d_chord_mm", "pitch_stl_deg", "pitch_json_deg",
                    "d_pitch_deg", "camber_max_stl", "x_c_of_max_stl", "camber_max_json", "x_c_of_max_json",
                    "max_abs_d_camber_chord", "max_abs_d_camber_mm", "at_x_c", "camber_sign_agrees",
                    "low_edge_stl", "low_edge_json", "z_low_stl", "z_low_json", "z_high_stl", "z_high_json",
                    "thickness_stl_cyl_section_mm", "thickness_json_mm", "solidity_stl", "solidity_json",
                    "theta_low_deg", "theta_high_deg", "six_blade_spread_chord_mm", "six_blade_spread_pitch_deg"])
        for r in rows:
            w.writerow(["%.3f" % r["r"], "%.3f" % r["chord_stl"], "%.3f" % r["chord_json"], "%+.3f" % r["d_chord"],
                        "%.3f" % r["pitch_stl"], "%.3f" % r["pitch_json"], "%+.3f" % r["d_pitch"],
                        "%+.4f" % r["camber_max_stl"], "%.3f" % r["camber_xmax_stl"], "%+.4f" % r["camber_max_json"],
                        "%.3f" % r["camber_xmax_json"], "%.4f" % r["d_camber_max_abs"], "%.3f" % r["d_camber_max_mm"],
                        "%.3f" % r["d_camber_at_x"], r["camber_sign_agrees"], r["low_edge_stl"], r["low_edge_json"],
                        "%.2f" % r["z_low_stl"], "%.2f" % r["z_low_json"], "%.2f" % r["z_high_stl"],
                        "%.2f" % r["z_high_json"], "%.3f" % r["thick_stl"], "%.3f" % r["thick_json"],
                        "%.4f" % r["solidity_stl"], "%.4f" % r["solidity_json"], "%.2f" % r["theta_low_deg"],
                        "%.2f" % r["theta_high_deg"], "%.4f" % r["six_blade_spread"]["chord"],
                        "%.4f" % r["six_blade_spread"]["pitch_deg"]])
    t1 = md_table(
        ["r (mm)", "chord STL / json (mm)", "Δ chord (mm)", "pitch STL / json (°)", "Δ pitch (°)",
         "max camber STL (at x_c)", "max camber json (at x_c)", "max abs Δ camber (chord)", "low edge STL / json",
         "thickness STL / json (mm)"],
        [["%.2f" % r["r"], "%.2f / %.2f" % (r["chord_stl"], r["chord_json"]), "%+.2f" % r["d_chord"],
          "%.2f / %.2f" % (r["pitch_stl"], r["pitch_json"]), "%+.2f" % r["d_pitch"],
          "%+.4f (%.3f)" % (r["camber_max_stl"], r["camber_xmax_stl"]),
          "%+.4f (%.3f)" % (r["camber_max_json"], r["camber_xmax_json"]),
          "%.4f" % r["d_camber_max_abs"], "%s / %s" % (r["low_edge_stl"], r["low_edge_json"]),
          "%.2f / %.2f" % (r["thick_stl"], r["thick_json"])] for r in rows])
    rb = res["compare_round_radii"]
    t1b = md_table(
        ["r (mm)", "chord STL (mm)", "json interpolated (mm)", "Δ chord (mm)", "pitch STL (°)", "Δ pitch (°)",
         "max camber STL (at x_c)", "max abs Δ camber (chord)"],
        [["%.1f" % r["r"], "%.2f" % r["chord_stl"], "%.2f" % r["chord_json"], "%+.2f" % r["d_chord"],
          "%.2f" % r["pitch_stl"], "%+.2f" % r["d_pitch"],
          "%+.4f (%.3f)" % (r["camber_max_stl"], r["camber_xmax_stl"]), "%.4f" % r["d_camber_max_abs"]] for r in rb])

    # ------------------------------------------------------------------ table 3: no-load velocity
    dense = res["dense"]
    with open(os.path.join(out, "noload_table.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["r_mm", "U_m_s", "chord_mm", "pitch_deg", "solidity", "max_camber_chord", "x_c_of_max",
                    "max_camber_mm", "thickness_mm", "z_low_edge_mm", "z_high_edge_mm", "theta_low_deg",
                    "theta_high_deg", "metal_angle_low_edge_deg", "metal_angle_high_edge_deg", "v_pitch_only_m_s",
                    "CCW_alpha0_thin_airfoil_deg", "CCW_alpha0_isolated_deg", "CCW_alpha0_cascade_deg",
                    "CCW_v0_thin_airfoil_m_s", "CCW_v0_isolated_m_s", "CCW_v0_cascade_m_s",
                    "CCW_v0_cascade_camber_plus1mm", "CCW_v0_cascade_camber_minus1mm",
                    "CCW_v0_cascade_pitch_plus1deg", "CCW_v0_cascade_pitch_minus1deg",
                    "CW_alpha0_thin_airfoil_deg", "CW_alpha0_isolated_deg", "CW_alpha0_cascade_deg",
                    "CW_v0_thin_airfoil_m_s", "CW_v0_isolated_m_s", "CW_v0_cascade_m_s",
                    "CW_v0_cascade_camber_plus1mm", "CW_v0_cascade_camber_minus1mm",
                    "CW_v0_cascade_pitch_plus1deg", "CW_v0_cascade_pitch_minus1deg"])
        for d in dense:
            row = ["%.2f" % d["r"], "%.3f" % d["U"], "%.2f" % d["chord"], "%.2f" % d["pitch_deg"],
                   "%.4f" % d["solidity"], "%+.4f" % d["camber_max"], "%.3f" % d["camber_xmax"],
                   "%.2f" % d["camber_mm"], "%.2f" % d["thick"], "%.2f" % d["z_low"], "%.2f" % d["z_high"],
                   "%.2f" % d["theta_low_deg"], "%.2f" % d["theta_high_deg"], "%.1f" % d["metal_low_deg"],
                   "%.1f" % d["metal_high_deg"], "%.3f" % d["v_pitch"]]
            for dn in ("CCW", "CW"):
                q = d[dn]
                row += ["%.2f" % q["alpha0_glauert_deg"], "%.2f" % q["alpha0_iso_deg"], "%.2f" % q["alpha0_cascade_deg"],
                        "%.3f" % q["v_glauert"], "%.3f" % q["v_iso"], "%.3f" % q["v_cascade"],
                        "%.3f" % q["v_cascade_camber_plus"], "%.3f" % q["v_cascade_camber_minus"],
                        "%.3f" % q["v_cascade_pitch_plus"], "%.3f" % q["v_cascade_pitch_minus"]]
            w.writerow(row)
    want = (44.0, 48.0, 52.0, 56.0, 60.0, 64.0, 68.0, 72.0, 76.0, 80.0, 84.0, 88.0, 92.0, 96.0, 100.0, 102.0, 104.0)
    pick = [d for k, d in enumerate(dense) if d["r"] in want or k in (0, len(dense) - 1)]
    t3 = md_table(
        ["r (mm)", "U (m/s)", "chord (mm)", "solidity", "pitch (°)", "camber (mm)", "v pitch only (m/s)",
         "CCW α0 thin / cascade (°)", "CCW v0 thin / cascade (m/s)", "CW α0 thin / cascade (°)",
         "CW v0 thin / cascade (m/s)"],
        [["%.1f" % d["r"], "%.2f" % d["U"], "%.1f" % d["chord"], "%.3f" % d["solidity"], "%.1f" % d["pitch_deg"],
          "%+.1f" % (d["camber_max"] * d["chord"]), "%.2f" % d["v_pitch"],
          "%+.1f / %+.1f" % (d["CCW"]["alpha0_glauert_deg"], d["CCW"]["alpha0_cascade_deg"]),
          "%.2f / %.2f" % (d["CCW"]["v_glauert"], d["CCW"]["v_cascade"]),
          "%+.1f / %+.1f" % (d["CW"]["alpha0_glauert_deg"], d["CW"]["alpha0_cascade_deg"]),
          "%.2f / %.2f" % (d["CW"]["v_glauert"], d["CW"]["v_cascade"])] for d in pick])
    fl = res["flows"]
    A = res["annulus_area_m2"]

    def frow(name, q):
        return [name, "%.3f" % q, "%.0f" % (q * CFM), "%.2f" % (q / A)]
    t4 = md_table(
        ["no-load flow through the bladed annulus", "Q (m³/s)", "Q (CFM)", "mean axial velocity (m/s)"],
        [frow("pitch only (flat blades), either direction", fl["pitch_only"]["Q"]),
         frow("CCW, thin-airfoil zero-lift angle (isolated, linear)", fl["CCW"]["v_glauert"]["Q"]),
         frow("CCW, lumped vortex on the true camber line, isolated", fl["CCW"]["v_iso"]["Q"]),
         frow("**CCW, same as a cascade at the true spacing (best)**", fl["CCW"]["v_cascade"]["Q"]),
         frow("CCW, cascade, camber +1 mm / −1 mm", fl["CCW"]["v_cascade_camber_plus"]["Q"])[:1] + [
             "%.3f / %.3f" % (fl["CCW"]["v_cascade_camber_plus"]["Q"], fl["CCW"]["v_cascade_camber_minus"]["Q"]),
             "%.0f / %.0f" % (fl["CCW"]["v_cascade_camber_plus"]["CFM"], fl["CCW"]["v_cascade_camber_minus"]["CFM"]),
             "%.2f / %.2f" % (fl["CCW"]["v_cascade_camber_plus"]["v_mean"], fl["CCW"]["v_cascade_camber_minus"]["v_mean"])],
         ["CCW, cascade, pitch +1° / −1°",
          "%.3f / %.3f" % (fl["CCW"]["v_cascade_pitch_plus"]["Q"], fl["CCW"]["v_cascade_pitch_minus"]["Q"]),
          "%.0f / %.0f" % (fl["CCW"]["v_cascade_pitch_plus"]["CFM"], fl["CCW"]["v_cascade_pitch_minus"]["CFM"]),
          "%.2f / %.2f" % (fl["CCW"]["v_cascade_pitch_plus"]["v_mean"], fl["CCW"]["v_cascade_pitch_minus"]["v_mean"])],
         frow("CW, thin-airfoil zero-lift angle (isolated, linear)", fl["CW"]["v_glauert"]["Q"]),
         frow("CW, lumped vortex on the true camber line, isolated", fl["CW"]["v_iso"]["Q"]),
         frow("**CW, same as a cascade at the true spacing (best)**", fl["CW"]["v_cascade"]["Q"]),
         ["CW, cascade, camber +1 mm / −1 mm",
          "%.3f / %.3f" % (fl["CW"]["v_cascade_camber_plus"]["Q"], fl["CW"]["v_cascade_camber_minus"]["Q"]),
          "%.0f / %.0f" % (fl["CW"]["v_cascade_camber_plus"]["CFM"], fl["CW"]["v_cascade_camber_minus"]["CFM"]),
          "%.2f / %.2f" % (fl["CW"]["v_cascade_camber_plus"]["v_mean"], fl["CW"]["v_cascade_camber_minus"]["v_mean"])],
         ["CW, cascade, pitch +1° / −1°",
          "%.3f / %.3f" % (fl["CW"]["v_cascade_pitch_plus"]["Q"], fl["CW"]["v_cascade_pitch_minus"]["Q"]),
          "%.0f / %.0f" % (fl["CW"]["v_cascade_pitch_plus"]["CFM"], fl["CW"]["v_cascade_pitch_minus"]["CFM"]),
          "%.2f / %.2f" % (fl["CW"]["v_cascade_pitch_plus"]["v_mean"], fl["CW"]["v_cascade_pitch_minus"]["v_mean"])]])
    tth = md_table(["r (mm)", "thickness along the surface normal (mm)", "thickness in the cylinder cut (mm)",
                    "json nominal (mm)"],
                   [["%.1f" % t["r"], "%.2f" % t["t_normal"], "%.2f" % t["t_cyl_section"],
                     "%.2f" % next(r["thick_json"] for r in rows if r["r"] == t["r"])] for t in res["true_thickness"]])
    with open(os.path.join(out, "tables.md"), "w") as fh:
        fh.write("<!-- generated by geomcheck.py -->\n\n### T1\n\n" + t1 + "\n\n### T1b\n\n" + t1b +
                 "\n\n### T3\n\n" + t3 + "\n\n### T4\n\n" + t4 + "\n\n### TTH\n\n" + tth + "\n")

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
                         "axes.labelcolor": INK2, "axes.titlesize": 9, "axes.titlecolor": INK})

    # ------------------------------------------------------------------ figure 1: sections
    radii = [r["r"] for r in rows]
    sel = [radii[i] for i in (1, 3, 5, 7, 9, 11, 13, 16)]
    fig, axes = plt.subplots(2, 4, figsize=(13.5, 6.4), facecolor=SURF)
    for ax, r0 in zip(axes.ravel(), sel):
        a = keep[r0]
        sj = next(s for s in ref["sections"] if s["r"] == r0)
        mid = 0.5 * (a["E_low"] + a["E_high"])
        Q = a["loop"] - mid
        ax.fill(Q[:, 0], Q[:, 1], color="#c9c9c9", linewidth=0, label="section cut from fan.stl")
        b = math.radians(sj["pitch_deg"])
        e1 = np.array([math.cos(b), math.sin(b)])
        e2 = np.array([-math.sin(b), math.cos(b)])
        x = np.array(sj["camber_x_c"]) - 0.5
        cl = sj["chord"] * (np.outer(x, e1) + np.outer(sj["camber_y_c"], e2))
        ax.plot(cl[:, 0], cl[:, 1], color=C1, linewidth=1.2, label="camber line from sections.json")
        ch = sj["chord"] * np.outer([-0.5, 0.5], e1)
        ax.plot(ch[:, 0], ch[:, 1], color=INK2, linewidth=0.6, linestyle=(0, (4, 3)), label="chord line")
        ax.set_aspect("equal")
        style(ax)
        ax.set_xlim(-30, 30)
        ax.set_ylim(-19, 19)
        ax.set_title("r = %.1f mm   pitch %.1f°   chord %.1f mm" % (r0, a["pitch_deg"], a["chord"]), loc="left")
    fig.supxlabel("u = r·θ from mid-chord (mm), + = counter-clockwise seen from +Z", fontsize=9, color=INK2)
    fig.supylabel("z from mid-chord (mm), +Z = closed hub face", fontsize=9, color=INK2)
    a0 = axes[0, 0]
    a0.text(-28.5, -17.5, "low-z edge\n(clockwise end)", fontsize=8, color=INK, va="bottom", ha="left")
    a0.text(28.5, 14.2, "high-z edge\n(counter-clockwise end)", fontsize=8, color=INK, va="bottom", ha="right")
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 0.955))
    fig.suptitle("Blade sections on cylinders r = const: solid cut from fan.stl against the camber line stored in sections.json",
                 x=0.012, ha="left", fontsize=11, color=INK, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(os.path.join(out, "fig_sections.png"), dpi=150)
    plt.close(fig)

    # ------------------------------------------------------------------ figure 2: differences
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.6), facecolor=SURF)
    rr = np.array(radii)
    specs = [("Chord, STL − json (mm)", [r["d_chord"] for r in rows], 1.0, "audit threshold ±1 mm"),
             ("Pitch, STL − json (°)", [r["d_pitch"] for r in rows], 1.0, "audit threshold ±1°"),
             ("Camber line, largest difference (fraction of chord)", [r["d_camber_max_abs"] for r in rows], 0.01,
              "audit threshold 0.01 chord")]
    for ax, (ttl, v, lim, lab) in zip(axes, specs):
        style(ax)
        ax.axhline(lim, color=INK2, linewidth=0.8)
        if "Camber" not in ttl:
            ax.axhline(-lim, color=INK2, linewidth=0.8)
        ax.axhline(0, color=GRID_C, linewidth=0.8)
        ax.plot(rr, v, color=C1, linewidth=2, marker="o", markersize=5.5, markeredgecolor=SURF, markeredgewidth=1.2,
                solid_capstyle="round")
        ax.text(42, lim, lab, va="bottom", ha="left", fontsize=8, color=INK2)
        k = int(np.argmax(np.abs(v)))
        ax.annotate(("%+.2f" if lim == 1.0 else "%.4f") % v[k], xy=(rr[k], v[k]), xytext=(-6, 8),
                    textcoords="offset points", ha="right", fontsize=8, color=INK)
        ax.set_title(ttl, loc="left")
        ax.set_xlabel("radius (mm)")
        ax.set_ylim((-1.25 * lim, 1.25 * lim) if "Camber" not in ttl else (0, 1.25 * lim))
    fig.suptitle("sections.json against sections cut from fan.stl at the 18 json radii", x=0.012, ha="left",
                 fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(os.path.join(out, "fig_differences.png"), dpi=150)
    plt.close(fig)

    # ------------------------------------------------------------------ figure 3: no-load axial velocity
    r = np.array([d["r"] for d in dense])
    fig, ax = plt.subplots(figsize=(8.6, 5.0), facecolor=SURF)
    style(ax)
    series = [("CCW", C1, "CCW: high edge leads, air toward −Z"), ("CW", C2, "CW: low edge leads, air toward +Z")]
    for dn, col, lab in series:
        v = np.array([d[dn]["v_cascade"] for d in dense])
        lo = np.array([d[dn]["v_cascade_camber_minus"] for d in dense])
        hi = np.array([d[dn]["v_cascade_camber_plus"] for d in dense])
        ax.fill_between(r, np.minimum(lo, hi), np.maximum(lo, hi), color=col, alpha=0.12, linewidth=0)
        ax.plot(r, v, color=col, linewidth=2, solid_capstyle="round", label=lab)
    vp = np.array([d["v_pitch"] for d in dense])
    ax.plot(r, vp, color=C3, linewidth=2, solid_capstyle="round", label="pitch only (flat blade), either direction")
    vccw = np.array([d["CCW"]["v_cascade"] for d in dense])
    vcw = np.array([d["CW"]["v_cascade"] for d in dense])
    k = int(np.argmax(vccw))
    ax.annotate("CCW  %.1f m/s at r = %.0f mm" % (vccw[k], r[k]), xy=(r[k], vccw[k]), xytext=(0, 9),
                textcoords="offset points", ha="center", fontsize=8.5, color=INK)
    ax.annotate("CW", xy=(r[8], vcw[8]), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=8.5, color=INK)
    ax.annotate("pitch only", xy=(r[9], vp[9]), xytext=(0, -13), textcoords="offset points", ha="center",
                fontsize=8.5, color=INK)
    ax.axvline(res["r_hub"], color=INK2, linewidth=0.6)
    ax.axvline(res["r_tip"], color=INK2, linewidth=0.6)
    ax.text(res["r_hub"] + 0.6, 0.15, "hub wall", fontsize=8, color=INK2, rotation=90, va="bottom")
    ax.text(res["r_tip"] + 0.6, 0.15, "blade tip", fontsize=8, color=INK2, rotation=90, va="bottom")
    ax.set_xlim(36, 110)
    ax.set_ylim(0, 10.5)
    ax.set_xlabel("radius (mm)")
    ax.set_ylabel("axial velocity at zero lift (m/s)")
    ax.legend(loc="upper left", frameon=False, fontsize=8.5)
    ax.set_title("Geometric no-load axial velocity at 1250 rpm (cascade zero-lift direction; band = camber ±1 mm)",
                 loc="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig_noload.png"), dpi=150)
    plt.close(fig)
