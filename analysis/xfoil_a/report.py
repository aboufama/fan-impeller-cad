#!/usr/bin/env python3
"""Step 4: results.json -> report.md (two pages: numbers, method, limits).

    python3 report.py

The numbers are taken from results.json; the sentences around them were written after reading the full run.
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
QS = (0, 100, 175, 200, 250, 300, 435, 500)


def main():
    R = json.load(open(os.path.join(HERE, "results.json")))
    M, X, C = R["meta"], R["xfoil_convergence"], R["with_cfd_inflow"]
    W, W1, WS, SP = (X["working_range"], X["working_range_primary_marches_only"], X["whole_sweep_0_to_500cfm"],
                     X["second_pass"])
    fp = {int(e["cfm"]): e["share_of_abs_thrust"] for e in R["flat_plate_share"]}
    ops, sens, per = R["operating_points"], R["sensitivities"], R["per_section"]
    tv = {int(e["cfm"]): e for e in R["thrust_vs_flow"]}
    cs, oc = C["per_section"], C["on_cfd_radii"]
    r = np.array([p["r_mm"] for p in per])
    L = []
    w = L.append

    def band(lo, hi, key):
        return sum(x[key] for x in C["bands"] if x["r_from_mm"] >= lo - 0.2 and x["r_to_mm"] <= hi + 0.2)

    def rng(values, lo, hi, radii=r):
        v = np.array(values)[(np.array(radii) >= lo) & (np.array(radii) < hi)]
        return float(v.min()), float(v.max()), float(v.mean())

    def p0(x):
        """Signed whole per cent without a minus sign on zero."""
        t = "%+.0f" % x
        return "0 %" if t in ("+0", "-0") else t + " %"

    w("# Blade thrust of the six-blade impeller from XFOIL strip theory (builder A)")
    w("")
    w("One impeller, 1250 rpm (counter-clockwise from +Z), air 1.20 kg/m3.%s `python3 run_all.py` reproduces "
      "everything; all numbers are in `results.json`, the figure is `fig_thrust.png`."
      % (" **PARTIAL RUN: every tenth section only.**" if M["partial_run"] else ""))
    w("")
    w("## Numbers")
    w("")
    w("**Uniform axial velocity, no swirl** (flow = v_a x 0.0299 m2):")
    w("")
    w("| flow (CFM) | " + " | ".join("%d" % q for q in QS) + " |")
    w("|---|" + "---|" * len(QS))
    w("| blade thrust (N) | " + " | ".join("%.2f" % tv[q]["thrust_N"] for q in QS) + " |")
    w("| shaft power (W) | " + " | ".join("%.1f" % tv[q]["shaft_power_W"] for q in QS) + " |")
    w("")
    mid = [fp[q] for q in (150, 175, 200, 225, 250, 275, 300)]
    w("Zero thrust at **%.0f CFM**. The static value is %.0f %% flat-plate model (the sections stand at their pitch "
      "angle, %.0f to %.0f degrees); between 150 and 300 CFM the model carries %.0f to %.0f %%."
      % (R["zero_thrust_flow_cfm"], 100 * fp[0], min(p["pitch_deg"] for p in per), max(p["pitch_deg"] for p in per),
         100 * min(mid), 100 * max(mid)))
    w("")
    w("**Operating point, strip by strip with induced swirl:**")
    w("")
    w("| closure | k_p | flow (CFM) | range over the sensitivities | blade thrust (N) | shaft power (W) | "
      "uniform-inflow crossing (CFM) |")
    w("|---|---|---|---|---|---|---|")
    for o in ops:
        w("| %s | %.2f | **%.0f** | %.0f to %.0f | %.2f | %.1f | %.0f |" % (
            o["closure"].split(" (")[0], o["k_p"], o["cfm"], o["cfm_low"], o["cfm_high"], o["thrust_N"],
            o["shaft_power_W"], o["uniform_flow_intersection_cfm"]))
    w("")
    o = ops[1]["radial"]
    a_u = rng([p["at_200cfm"]["alpha_deg"] for p in per], 55, 85)
    a_s = np.median(np.array(o["alpha_deg"])[(r >= 55) & (r < 85)])
    va_s = rng(o["v_a"], 55, 85)
    vt_s = rng(o["v_t_at_blade"], 55, 85)
    w("The last column is where the uniform-inflow curve crosses the thrust the air needs, rho k_p v_a2 x 0.0299 m2. "
      "It is higher: uniform inflow at 200 CFM puts the sections between 55 and 85 mm at %.0f to %.0f degrees; "
      "strip by strip (k_p 1.18) they draw up to %.1f m/s plus %.1f m/s of swirl and sit near %.1f degrees, on the "
      "steep part of the lift curve."
      % (a_u[0], a_u[1], va_s[1], vt_s[2], a_s))
    w("")
    w("**With the simulation's inflow** (mean of the planes above and below the blades): **%.3f N, %.4f N m** "
      "against %.3f N, %.4f N m in the simulation at 176 CFM (%s, %s)."
      % (C["thrust_N"], C["torque_Nm"], C["cfd_blade_thrust_N"], C["cfd_blade_torque_Nm"],
         p0(100 * (C["thrust_N"] / C["cfd_blade_thrust_N"] - 1)), p0(100 * (C["torque_Nm"] / C["cfd_blade_torque_Nm"] - 1))))
    w("")
    b = C["bands"]
    w("| radius (mm) | " + " | ".join("%.0f to %.0f" % (x["r_from_mm"], x["r_to_mm"]) for x in b) + " |")
    w("|---|" + "---|" * len(b))
    w("| thrust, XFOIL / simulation (N) | " + " | ".join(
        "%.3f / %.3f" % (x["xfoil_thrust_N"], x["cfd_thrust_N"]) for x in b) + " |")
    w("| torque, XFOIL / simulation (N m) | " + " | ".join(
        "%.4f / %.4f" % (x["xfoil_torque_Nm"], x["cfd_torque_Nm"]) for x in b) + " |")
    w("")
    a1, a2 = rng(cs["alpha_deg"], 55, 80), rng(cs["alpha_deg"], 85, 106)
    c1, c2 = rng(cs["cl"], 55, 80), rng(cs["cl"], 85, 106)
    s1 = rng(oc["cl_the_simulation_loading_corresponds_to"], 55, 80, oc["r_mm"])
    s2 = rng(oc["cl_the_simulation_loading_corresponds_to"], 85, 101, oc["r_mm"])
    w("The totals hide opposite errors. From 55 to 80 mm the sections meet the inflow at %.1f to %.1f degrees, below "
      "XFOIL's steep lift rise (Cl %.2f to %.2f; the simulation's loading corresponds to %.2f to %.2f). Outboard "
      "of 85 mm they stand at %.0f to %.0f degrees and XFOIL's Cl averages %.1f against %.1f. Below the blades the "
      "simulation's flow is reversed from %.1f mm; the mean axial velocity is negative from %.0f mm, where phi is "
      "negative and the same formulas apply."
      % (a1[0], a1[1], c1[0], c1[1], s1[0], s1[1], a2[0], a2[1], c2[2], s2[2],
         C["reversed_flow_below_blades_from_r_mm"], C["reversed_mean_axial_flow_from_r_mm"]))
    w("")
    w("## Method")
    w("")
    w("- **Sections.** %d cylinder cuts of the CAD blade surface, %.2f mm apart, hub wall (%.1f mm) to 0.5 mm "
      "inside the tip (%.1f %% of the span left out; shortest chord %.0f mm, so none dropped). Profile: thickness "
      "normal to the camber line, 2:1 elliptic leading edge one thickness long, trailing edge thinned parabolically "
      "over six thicknesses to a 0.1-thickness base (the real round edge does not run in XFOIL)."
      % (M["n_sections_per_blade"], M["strip_width_mm"], M["r_hub_wall_mm"],
         100 * M["span_not_covered"]["tip_stop_share_of_span"], min(s["chord_mm"] for s in per)))
    w("- **XFOIL 6.99.** %d panels, Ncrit %.0f, Re = W c / nu = %s to %s. -12 to +18 degrees in 0.5-degree steps, "
      "up and down from a small start angle plus a downward sweep from 18 degrees; failed angles retried from a "
      "fresh boundary layer; gaps of 1.5 degrees or more re-entered in 0.25-degree steps. Converged: rms < 1e-4 "
      "within %d iterations."
      % (M["xfoil"]["panels"], M["xfoil"]["ncrit_baseline"], "{:,.0f}".format(round(X["Re_min"], -2)),
         "{:,.0f}".format(round(X["Re_max"], -2)), M["xfoil"]["iter"]))
    w("- **Polar.** Converged points; linear interpolation across gaps up to %.0f degrees; a longer gap ends the "
      "polar. Beyond it a flat plate (Hoerner): C_N = 1 / (0.222 + 0.283 / sin a), Cd = C_N sin a + 0.02, offset "
      "at the last converged point fading over %.0f degrees."
      % (M["polar_assembly"]["gap_max_deg"], M["polar_assembly"]["blend_deg"]))
    w("- **Thrust.** dT = 6 x 0.5 rho W2 c (Cl cos phi - Cd sin phi) dr, dTorque = 6 x 0.5 rho W2 c "
      "(Cl sin phi + Cd cos phi) r dr. Operating point per strip: 0.5 sigma W2 C_t = 2 v_a v_t and "
      "0.5 sigma W2 C_n = k_p v_a2, no tip loss.")
    w("")
    w("## What XFOIL delivered")
    w("")
    w("- %s of %s attempted points converged. Of the angles used between 100 and 300 CFM, %.0f %% carry a "
      "converged value (%.0f %% before the 0.25-degree pass), %.0f %% are interpolated, %.0f %% fall to the flat "
      "plate. %d sections keep a gap longer than %.0f degrees; their %d converged points beyond it are unused "
      "(narrow dips in the figure)."
      % ("{:,}".format(X["march_points_converged"]), "{:,}".format(X["march_points_attempted"]),
         100 * W["converged_fraction"], 100 * W1["converged_fraction"],
         100.0 * W["interpolated_short_gap"] / W["points"], 100.0 * W["flat_plate_model"] / W["points"],
         SP["sections_with_such_a_gap"], M["polar_assembly"]["gap_max_deg"], X["grid_points_converged_but_not_used"]))
    sel = [p["steepest_lift_rise"] for p in per if 55 <= p["r_mm"] <= 100]
    d = np.array([q["cl_to"] - q["cl_from"] for q in sel])
    a0 = np.array([q["from_alpha_deg"] for q in sel])
    nc = X["never_converged"]
    w("- The cambered sections have a steep lift rise: between 55 and 100 mm Cl climbs by %.1f to %.1f within one "
      "degree, starting at %.0f to %.0f degrees. Forced transition shows the same rise. Of %d angles that never "
      "converged, %d lie on or next to it."
      % (np.percentile(d, 10), np.percentile(d, 90), np.percentile(a0, 10), np.percentile(a0, 90),
         nc["grid_angles"], nc["on_or_next_to_the_steepest_lift_rise"]))
    w("- With plotting off (PLOP, G F) this Debian build traps at the first operating point, so it ran with plotting "
      "on under a private Xvfb display. XFOIL died or hung %d times and was restarted." % X["xfoil_process_restarts"])
    w("")
    w("## Sensitivities, one change at a time")
    w("")
    w("| change | static thrust | thrust at 200 CFM | zero-thrust flow (CFM) | operating flow, k_p 1.18 | thrust "
      "with simulation inflow |")
    w("|---|---|---|---|---|---|")
    h3 = [e for e in sens if e["short"] == "flat-plate offset fading over 3 degrees"][0]
    h12 = [e for e in sens if e["short"] == "flat-plate offset fading over 12 degrees"][0]
    stall = [e for e in sens if e["short"].startswith("stalled-side")][0]
    for e in sens:
        if e["short"].startswith("smallest root") or e is h12 or e is stall:
            continue
        only_op = "operating points only" in e["kind"]
        tenth = "tenth" in e["kind"]
        if e is h3:
            w("| flat-plate offset fading over 3 / 12 degrees | %s / %s | %s / %s | %.0f | %s | %s / %s |" % (
                p0(h3["static_thrust_pct"]), p0(h12["static_thrust_pct"]), p0(h3["thrust_200cfm_pct"]),
                p0(h12["thrust_200cfm_pct"]), h3["zero_thrust_cfm"], p0(h3["operating_cfm_pct"]["1.18"]),
                p0(h3["cfd_inflow_thrust_pct"]), p0(h12["cfd_inflow_thrust_pct"])))
            continue
        w("| %s%s | %s | %s | %s | %s | %s |" % (
            e["short"], " (24)" if tenth else "",
            "-" if only_op else p0(e["static_thrust_pct"]),
            "-" if only_op else p0(e["thrust_200cfm_pct"]),
            "-" if only_op else "%.0f" % e["zero_thrust_cfm"],
            p0(e["operating_cfm_pct"]["1.18"]), "-" if only_op else p0(e["cfd_inflow_thrust_pct"])))
    w("")
    cc = R["case_convergence"]
    wk = [e for e in sens if "K_min" in e][0]
    t10 = [e for e in sens if "tenth" in e["kind"]][0]
    assert abs(stall["thrust_200cfm_pct"]) < 0.5 and abs(stall["operating_cfm_pct"]["1.18"]) < 0.5
    w("(24): every tenth section against the baseline on the same sections (zero thrust at %.0f CFM). Ncrit 9 "
      "converges worse (%.0f %% of points usable against %.0f %%), so its row mixes physics and missing data. "
      "Preferring the stalled-side solution where XFOIL has two changes nothing. The Weinig factor (K = %.2f to "
      "%.2f) is the one labelled interference sensitivity; the headline stays plain XFOIL."
      % (t10["zero_thrust_cfm_ref"], 100 * cc["n9"]["share_used_from_xfoil"], 100 * cc["base"]["share_used_from_xfoil"],
         wk["K_min"], wk["K_max"]))
    w("")
    w("## Limits")
    w("")
    sol = np.array([p["solidity"] for p in per])
    hi = [fp[q] for q in (400, 425, 450, 475, 500)]
    w("- Isolated aerofoils, although the solidity is %.2f to %.2f inboard of 75 mm and %.2f at 89 mm."
      % (sol[r < 75].min(), sol[r < 75].max(), float(np.interp(89.0, r, sol))))
    w("- Re of 13,000 to 47,000 is XFOIL's weakest range, and the result hangs on where the lift rise sits.")
    w("- Two-dimensional, independent strips: no radial flow, tip vortex, tip clearance, hub or housing. Thinned "
      "trailing edge (base drag missing), no root blend, Re fixed per section.")
    w("- Static thrust is mostly the flat-plate model; above 400 CFM its share is %.0f to %.0f %%."
      % (100 * min(hi), 100 * max(hi)))
    w("- The closures are idealisations; this work does not choose between them. The comparison with the simulation "
      "is not a validation, and nothing was tuned toward it.")
    text = "\n".join(L) + "\n"
    open(os.path.join(HERE, "report.md"), "w").write(text)
    # rough page count: A4, 10 pt, about 100 characters and 58 lines per page
    lines = 0
    for ln in text.split("\n"):
        if ln.startswith("|---"):
            continue
        lines += 2 if ln.startswith("#") else (1 if ln.startswith("|") or not ln else -(-len(ln) // 100))
    print("report.md: %d words, about %d printed lines (2 pages = 116)" % (len(text.split()), lines))


if __name__ == "__main__":
    main()
