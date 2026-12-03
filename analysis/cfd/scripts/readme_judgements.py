#!/usr/bin/env python3
"""The judgements of README.md -> scripts/readme_judgements.json (read by readme_notes.py).

The sentences are hand-written.  The numbers in them are taken from results.json (which also carries the numbers of the
independent review, key independent_review, copied from analysis/review_cfd by finalize.py), from histories/*.csv (block
means of Q) and from queue6.log, so that the text cannot drift from the tables.  The few numbers that come from outside this
study (zero-lift bound of the geometry audit, measurements on a sibling model) are the constants below.

The qualitative statements (which run is in which flow state, which runs fluctuate about a steady mean) are written for the
22 runs of 3 December.  CHECKS at the end of the file compares them with results.json and stops the script if one of them no
longer holds, so that a later run cannot leave a stale sentence in README.md.

Until 3 December the free-standing conclusions were kept in scripts/readme_hand.py / readme_hand.json.  They are in this
file now, with their numbers pulled from results.json.
"""
import csv, json, math, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CFD = os.path.abspath(os.path.join(HERE, ".."))
R = json.load(open(f"{CFD}/results.json"))
BE = {(e["case"], e["direction"]): e for e in R["best_estimates_per_impeller_free_delivery_1250rpm"]}
HV = {(v["variant"], v["direction"]): v for v in R["housing_variants_free_delivery"]}
DG = R["momentum_diagnosis"]
RUN = {r["name"]: r for r in R["runs"]}
RF = R["runs_full"]
GR = R["grille_effect"]["operating_points"]
CL = {c["run"]: c for c in R["closure_sensitivity"]}
MS = R["mesh_sensitivity"]
PR = {e["direction"]: e for e in R.get("product_estimate_per_impeller_1250rpm", [])}
RV = R.get("independent_review") or {}
RVR = RV.get("sharp_ring_free_delivery") or {}
MZ = RV.get("longer_mrf_zone") or {}
PUB = R["published"]["cfm_whole_unit"]
CFM = R["definitions"]["cfm_per_m3s"]
# ---- numbers from outside this study ----
ZERO_LIFT = {"CCW": 0.203, "CW": 0.120}     # m3/s, inviscid zero-lift (no-load) flow of the bladed annulus, analysis/geomcheck
SIBLING_THRUST = (0.33, 0.64)               # N per fan, thrust measured on a sibling twin fan (analysis/research_benchmarks/notes.md)
SIBLING_BOX_CFM = 754                       # CFM for the pair, box test of the same sibling
J = {}
CHECKS = []                                 # (condition, what the text assumes)


def need(cond, what):
    CHECKS.append((bool(cond), what))
    return cond


def pct(a, b):
    return 100.0 * (a / b - 1.0)


def block_means(run, first, size=50):
    """means of Q on the upstream plenum boundary over whole blocks of `size` iterations after iteration `first`"""
    rows = list(csv.DictReader(open(f"{CFD}/histories/{run}_history.csv")))
    col = "Q_plus_m3s" if RUN[run]["air_moves_toward"] == "-Z" else "Q_minus_m3s"
    it = [int(float(r["iter"])) for r in rows]; q = [abs(float(r[col])) for r in rows]
    out = []
    for a in range(first, it[-1], size):
        b = [x for i, x in zip(it, q) if a < i <= a + size]
        if len(b) == size:
            out.append(sum(b) / size)
    return out


def bm(run, first, size=50):
    m = block_means(run, first, size)
    return f"{min(m):.4f} ... {max(m):.4f} m3/s"


def bl(run, first, size):
    return " / ".join(f"{x:.4f}" for x in block_means(run, first, size)) + " m3/s"


def backflow(run):
    """forward flow through the plane 1 mm outside the downstream end of the opening minus the net flow"""
    return DG[run]["jet_exit_plane"]["Q_forward_m3s"] - DG[run]["Q_m3s"]


def force(run, k):
    return DG[run]["force_on_air_in_flow_direction_N"][k]["total"]


EXT = {}                                    # runs that were extended by scripts/queue6.sh: run -> (iterations before, after)
if os.path.exists(f"{CFD}/queue6.log"):
    for m in re.finditer(r"extend (\S+) from (\d+) to (\d+)", open(f"{CFD}/queue6.log").read()):
        EXT[m.group(1)] = (int(m.group(2)), int(m.group(3)))

rc, rw = BE[("ring", "CCW")], BE[("ring", "CW")]
vc, vw = RVR.get("CCW"), RVR.get("CW")
# this study's estimates are printed with the decimals that results.json stores (Q 4, shaft power 2, thrust 3): one decimal less
# would round a rounded number (CW rotor thrust 0.1554 N -> 0.155 -> "0.15")
own = lambda e: f"{e['Q_m3s_best']:.4f} m3/s = {e['cfm_best']} CFM ({e['cfm_low']} ... {e['cfm_high']})"
rvw = lambda v: f"{v['Q_m3s_best']:.4g} m3/s = {v['cfm_best']} CFM ({v['cfm_low']} ... {v['cfm_high']})"
fr = R["free_delivery_ring"]
bc, bw = RUN["ring_ccw_h102"], RUN["ring_cw_h102"]              # the sharp ring on the mesh size of the variants
yp = [r["yPlus_blades_avg"] for r in R["runs"] if r["case"] == "ring" and r["model"] == "kOmegaSST" and r["back_pressure_Pa"] == 0]
ypmax = max(r["yPlus_blades_max"] for r in R["runs"] if r["yPlus_blades_max"] == r["yPlus_blades_max"])

# ================================================= RESULT block =================================================
J["headline"] = (
    f"**Sharp 9 in ring, free delivery, no grilles.** This study (mean of the three meshes): CCW {own(rc)} toward -Z, shaft power "
    f"{rc['shaft_power_W']:.2f} W, rotor thrust {rc['thrust_N']:.3f} N; CW {own(rw)} toward +Z, {rw['shaft_power_W']:.2f} W, {rw['thrust_N']:.3f} N.")
if vc and vw:
    zc, zw = MZ.get("CCW"), MZ.get("CW")
    hi = RV.get("ccw_flow_more_likely_too_high_by_percent")
    zz = RV.get("mrf_zone_z_mm")
    J["headline"] += (
        f" Independent review (`{RV['source']}`, verdict \"{RV['verdict']}\"): CCW {rvw(vc)}, {vc['shaft_power_W']:.1f} W, {vc['thrust_N']:.2f} N; "
        f"CW {rvw(vw)}, {vw['shaft_power_W']:.1f} W, {vw['thrust_N']:.2f} N. **The reviewed values are the ones to quote.** "
        "Both sets rest on the same six baseline runs (the review adds two runs of its own); they differ in how the runs are read:\n\n"
        f"1. *The CW mean mixes two flow states.* On the coarse and the medium mesh the swirling CW discharge attaches to the downstream face "
        f"of the wall and leaves as a radial wall jet ({fr['CW']['mesh_h102']['Q_m3s']:.4f} / {fr['CW']['mesh_h077']['Q_m3s']:.4f} m3/s, steady, net axial force on "
        f"the air about zero); on the fine mesh it is a free swirling jet ({fr['CW']['mesh_h060']['Q_m3s']:.4f} m3/s, fluctuating)"
        + (f", and so it is in the reviewer's run with a longer MRF zone ({zw['Q_m3s']:.4f} m3/s)" if zw else "")
        + ". This study's CW value is the mean of the three meshes; the reviewed value is that of the free jet, and its high end covers the "
          "attached state, which needs a large clean flat wall.\n"
        f"2. *The mesh scatter is not the accuracy.* The three meshes agree within {MS['CCW']['Q_spread_percent_of_mean']:.1f} % for CCW, but they share "
        f"the wall treatment (wall functions, no prism layers, y+ {min(yp):.0f} ... {max(yp):.0f} on the blades), so the reviewer widens the CCW band from "
        f"+-{rc['band_percent']:.0f} % to {vc['low_percent_of_best']:+.0f} / {vc['high_percent_of_best']:+.0f} %"
        + (f", with the flow judged more likely {hi[0]}-{hi[1]} % too high than too low" if hi else "")
        + ".\n"
        + (f"3. *Check with a longer MRF zone* (reviewer; zone extended from z = {zz['baseline'][0]} ... {zz['baseline'][1]:+d} mm to "
           f"{zz['review'][0]} ... {zz['review'][1]:+d} mm): CCW flow unchanged ({zc['Q_m3s']:.4f} against {zc['Q_baseline_m3s']:.4f} m3/s), shaft power "
           f"{zc['power_change_percent']:+.1f} %, rotor thrust {zc['thrust_change_percent']:+.1f} %; CW stays a free jet at {zw['Q_m3s']:.4f} m3/s "
           f"({zw['iterations']} iterations).\n" if zc and zw and zz else "")
        + f"\nEither way the two directions move a similar volume (CW {-pct(vw['cfm_best'], vc['cfm_best']):.0f} % less by the reviewed values, inside the "
          f"bands). CCW does it with a fast axial jet, CW with a slower swirling discharge at {vw['thrust_N'] / vc['thrust_N']:.1f} of the rotor thrust "
          f"and {vw['shaft_power_W'] / vc['shaft_power_W']:.1f} of the shaft power.")
if ("open", "CCW") in BE:
    oc, ow = BE[("open", "CCW")], BE.get(("open", "CW"))
    fo, fw_ = RF["open_ccw_h077"], RF["open_cw_h077"]
    J["headline"] += (
        f"\n\n**Bare rotor in free air:** CCW {own(oc)} through the rotor disc, thrust {oc['thrust_N']:.3f} N, {oc['shaft_power_W']:.2f} W"
        + (f"; CW {own(ow)}, thrust {ow['thrust_N']:.3f} N, {ow['shaft_power_W']:.2f} W" if ow else "")
        + f". The disc flow depends on where the disc is put (CCW: {fo['Q_disc_tip_radius_upstream_plane_m3s']:.3f} m3/s ahead of the rotor, "
          f"{fo['Q_disc_tip_radius_downstream_plane_m3s']:.3f} m3/s behind it; the number given is the mean), and the CW run is not settled "
          f"({RUN['open_cw_h077']['iterations']} iterations, band {RUN['open_cw_h077']['Q_variation_last_iters_percent']:.0f} %, "
          f"drift {RUN['open_cw_h077']['Q_drift_percent']:+.1f} %).")

# ---- housing ----
rat = {k: v["Q_over_sharp_ring_same_mesh"] for k, v in HV.items() if k[0] not in ("ring", "open") and v["Q_over_sharp_ring_same_mesh"]}
pc = lambda k: 100 * (rat[k] - 1)
dC, dW = HV[("duct", "CCW")], HV[("duct", "CW")]
pC, pW = HV[("ring250", "CCW")], HV[("ring250", "CW")]
lC, lW = HV[("ringR", "CCW")], HV[("ringR", "CW")]
gd, gdw, gb = DG[dC["run"]], DG[dW["run"]], DG["ring_ccw_h102"]
qfree = fr["CW"]["mesh_h060"]["Q_m3s"]                           # the sharp ring in the free-jet state (fine mesh)
need(gd["behaves_as"] == "between duct and propeller" and gdw["behaves_as"] == "between duct and propeller", "duct: between duct and propeller")
need(all(DG[HV[(v, "CW")]["run"]]["discharge"] == "axial jet" for v in ("ringR", "ring250", "duct")), "all CW variants are free (axial) jets")
need(all(DG[n]["discharge"].startswith("radial jet") for n in ("ring_cw_h102", "ring_cw_h077", "ring_cw_h102_lam")),
     "ring_cw_h102, ring_cw_h077 and ring_cw_h102_lam are wall-attached")
need(DG["ring_cw_h060"]["discharge"] == "axial jet", "ring_cw_h060 is a free jet")
need(dC["Q_m3s"] == max(v["Q_m3s"] for k, v in HV.items() if k[0] != "open"), "the duct (CCW) has the largest flow of all housings")
need(pW["Q_m3s"] == min(v["Q_m3s"] for k, v in HV.items() if k[0] != "open"), "ring250 (CW) has the smallest flow of all housings")
need(7 <= pc(("ringR", "CCW")) <= 12, "rounded lips: about a tenth more CCW flow")
need(lC["converged"] and pC["converged"] and dW["converged"] and not lW["converged"] and not pW["converged"] and not dC["converged"],
     "settled: ringR CCW, ring250 CCW, duct CW; not: ringR CW, ring250 CW, duct CCW")
J["housing"] = (
    "**Housing sensitivity** (coarse mesh, one run per variant and direction; Q relative to the sharp ring on the same mesh): "
    + "; ".join(f"{vn} {d}: x {x:.2f}" for (vn, d), x in rat.items()) + ".\n\n"
    f"- *Lips.* Rounding both lips (r = 15 mm) changes the CCW flow by {pc(('ringR', 'CCW')):+.0f} % and the CW flow by {pc(('ringR', 'CW')):+.0f} % "
    f"(the CW run wanders by {lW['Q_variation_last_iters_percent']:.0f} %, so that is zero within its scatter). The sharp inlet edge costs about a "
    "tenth of the CCW flow.\n"
    f"- *Opening diameter.* Opening the sharp bore from {HV[('ring', 'CCW')]['opening_diameter_mm']:.1f} to {pC['opening_diameter_mm']:.0f} mm (tip gap "
    f"{pC['tip_gap_mm']:.1f} instead of {HV[('ring', 'CCW')]['tip_gap_mm']:.1f} mm) changes the CCW flow by {pc(('ring250', 'CCW')):+.0f} %: nothing is "
    f"gained, the rotor only works harder ({pC['shaft_power_W']:.2f} W and {pC['rotor_thrust_N']:.2f} N instead of {bc['shaft_power_W']:.2f} W and "
    f"{bc['thrust_N']:.2f} N), and the extra work goes into recirculation around the blade tips (backflow through the exit plane "
    f"{backflow(pC['run']):.3f} against {backflow('ring_ccw_h102'):.3f} m3/s). For CW it gives {pW['Q_m3s']:.4f} m3/s = {pW['cfm']:.0f} CFM "
    f"(x {rat[('ring250', 'CW')]:.2f}), the lowest flow of any housing computed here. That run is a free swirling jet, while the baseline on the "
    f"same mesh is in the wall-attached state, so part of the {-pc(('ring250', 'CW')):.0f} % is the change of flow state (against the free jet of "
    f"the sharp ring on the fine mesh, {qfree:.4f} m3/s: x {pW['Q_m3s'] / qfree:.2f}).\n"
    f"- *Tip gap and length: the duct.* A close-fitting duct with rounded lips ({dC['opening_diameter_mm']:.1f} mm bore, {dC['tip_gap_mm']:.0f} mm tip "
    f"gap, {dC['opening_length_mm']:.0f} mm long, lips r = {dC['lip_radius_mm']:.0f} mm) is the best housing computed: CCW x {rat[('duct', 'CCW')]:.2f} on "
    f"the same mesh, {dC['Q_m3s']:.4f} m3/s = {dC['cfm']:.0f} CFM, with {-pct(dC['shaft_power_W'], bc['shaft_power_W']):.0f} % less shaft power "
    f"({dC['shaft_power_W']:.2f} against {bc['shaft_power_W']:.2f} W) and {-pct(dC['rotor_thrust_N'], bc['thrust_N']):.0f} % less rotor thrust "
    f"({dC['rotor_thrust_N']:.3f} against {bc['thrust_N']:.3f} N). The rotor carries {dC['rotor_share_of_total_thrust']:.2f} of the axial force on the "
    f"air, the bore with its lips {force(dC['run'], 'ring') / gd['F_total_N']:.2f} and the wall {force(dC['run'], 'wall') / gd['F_total_N']:.2f} "
    f"(rotor share of the sharp ring on the same mesh: {gb['F_rotor_over_F_total']:.2f}; of an ideal duct: 0.5), and the jet fills "
    f"{100 * gd['jet_area_at_exit_over_opening_area']:.0f} % of the opening instead of {100 * gb['jet_area_at_exit_over_opening_area']:.0f} %. By these "
    f"measures the configuration is \"{gd['behaves_as']}\": the housing takes a real share of the load, but it is not an ideal duct. CW: "
    f"x {rat[('duct', 'CW')]:.2f} ({dW['Q_m3s']:.4f} m3/s = {dW['cfm']:.0f} CFM, settled, a free axial jet, rotor share "
    f"{dW['rotor_share_of_total_thrust']:.2f}). The CCW run fluctuates (band {dC['Q_variation_last_iters_percent']:.1f} %, no trend) and the "
    f"{dC['tip_gap_mm']:.0f} mm gap is about two cells wide, so x {rat[('duct', 'CCW')]:.2f} is the size of the gain, not a second decimal. "
    f"**Even this best housing gives 2 x {dC['cfm']:.0f} = {2 * round(dC['cfm'])} CFM for the pair, without grilles.**\n"
    f"- *Theory.* If the sharp ring's axial force went into a jet that fills the opening, the flow would be sqrt(F A_ring / rho) = "
    f"{DG['ring_ccw_h077']['Q_duct_limit_m3s']:.3f} m3/s (x {DG['ring_ccw_h077']['Q_duct_limit_m3s'] / DG['ring_ccw_h077']['Q_m3s']:.1f}). The computed duct "
    f"reaches x {rat[('duct', 'CCW')]:.2f}, which is {gd['Q_over_duct_limit']:.2f} of its own duct limit ({gd['Q_duct_limit_m3s']:.3f} m3/s).")

# ---- closure ----
cmax = max(abs(c["Q_change_percent"]) for c in CL.values())
need(all(c["converged"] for c in CL.values()), "all closure restarts are settled")
need(len(CL) == 3 and {"ring_ccw_h102_ke", "ring_ccw_h102_lam", "ring_cw_h102_lam"} == set(CL), "three closure restarts")
J["closure"] = (
    "**Closure:** " + "; ".join(f"{c['model']} restart ({c['direction']}): Q {c['Q_change_percent']:+.1f} %, shaft power {c['power_change_percent']:+.1f} %"
                                for c in CL.values())
    + f". The flow rate changes by at most {cmax:.1f} % between k-omega SST, k-epsilon and no turbulence model: thin blades with sharp edges fix the "
      "separation lines, and the forces are pressure forces. The laminar CW restart stays in the wall-attached state it was started from. "
      "This is a sensitivity on one mesh, not a validation: the three restarts share the coarse mesh and its near-wall resolution"
    + (f", and the reviewer finds an eddy-viscosity ratio of about {RV['median_eddy_viscosity_ratio_rotor_zone']:.0f} in the rotor zone, so the closure has "
       "little to act on" if RV.get("median_eddy_viscosity_ratio_rotor_zone") else "")
    + f". The error budget keeps {rc['error_budget_percent']['closure']:.0f} % for the closure"
    + (f"; the reviewer's {vc['low_percent_of_best']:+.0f} / {vc['high_percent_of_best']:+.0f} % for the near-wall treatment is the more cautious number."
       if vc else "."))

# ---- grilles ----
if GR:
    g = lambda d: " / ".join(f"{100 * o['Q_over_free_delivery']:.0f} %" for o in GR[d]) if d in GR else "n/a"
    J["grille"] = (
        f"**Grilles** (lumped loss K on the net opening area, from the fan curve of the sharp ring): K = 0.5 / 1 / 2 leave {g('CCW')} of the "
        f"free-delivery flow for CCW and {g('CW')} for CW. Grilles with K around 1 cost about a tenth of the flow; they do not change the comparison "
        f"with the published figure. K = 0.5 and K = 1 lie at or next to the settled 2.5 Pa points (operating pressures {GR['CCW'][0]['dp_Pa']:.1f} and "
        f"{GR['CCW'][1]['dp_Pa']:.1f} Pa). The K = 2 values lean on the 5 Pa points: the CCW one is not settled (it wanders between "
        f"{RF['ring_ccw_h077_bp5']['Q_band_m3s'][0]:.3f} and {RF['ring_ccw_h077_bp5']['Q_band_m3s'][1]:.3f} m3/s), and the CW curve is that of the "
        "wall-attached state (reviewer's note), so K = 2 is an indication.")

# ---- product ----
if PR:
    nm = {"ring": "the sharp ring at the low end of this study's band", "ring (reviewed band)": "the sharp ring at the low end of the reviewed band",
          "ringR": "the rounded ring at the low end of its band", "ring250": "the 250 mm opening at the low end of its band"}
    nh = {"ring": "the sharp ring at the top of this study's band", "ring (reviewed band)": "the sharp ring at the top of the reviewed band",
          "ringR": "the rounded ring at the top of its band", "ring250": "the 250 mm opening at the top of its band",
          "duct (best value)": "the duct at its best value"}
    need(PR["CCW"]["high_set_by"] == "duct (best value)" and PR["CW"]["high_set_by"] == "ringR", "product high end: duct for CCW, ringR for CW")
    need(PR["CW"]["low_set_by"] == "ring250", "product low end for CW: ring250")
    ends = []
    for d, e in PR.items():
        k2, k05 = e["grille_factors_K0p5_K1_K2"][2], e["grille_factors_K0p5_K1_K2"][0]
        lo, hi_ = e["low_set_by"], e["high_set_by"]
        qhi = BE[("duct", d)]["Q_m3s_best"] if hi_.startswith("duct") else e["candidates_Q_high_m3s"][hi_]
        s = (f"{d}: low = {nm[lo]} ({e['candidates_Q_low_m3s'][lo]:.4f} m3/s) x {k2:.3f} = {e['Q_m3s_low']:.4f} m3/s; "
             f"high = {nh[hi_]} ({qhi:.4f} m3/s) x {k05:.3f} = {e['Q_m3s_high']:.4f} m3/s")
        if hi_.startswith("duct"):
            s += f" (the three candidates alone reach {e['Q_m3s_high_of_candidates']:.4f} m3/s)"
        elif e.get("duct_best_with_grille_K0p5"):
            s += f" (the duct at its best value behind the same grille: {e['duct_best_with_grille_K0p5']['Q_m3s']:.4f} m3/s)"
        ends.append(s)
    pcw, pccw = PR["CW"], PR["CCW"]
    J["product"] = (
        "**Product estimate** (one impeller in the product housing with a grille on each side; `product_estimate_per_impeller_1250rpm` in "
        "`results.json`): " + "; ".join(
            f"{d}: {e['Q_m3s_best']:.4f} m3/s = {e['cfm_best']} CFM ({e['cfm_low']} ... {e['cfm_high']}), twin unit {e['twin_unit_cfm_low_best_high'][1]} CFM "
            f"({e['twin_unit_cfm_low_best_high'][0]} ... {e['twin_unit_cfm_low_best_high'][2]})" for d, e in PR.items())
        + ".\n\n"
        f"- *Best* = this study's sharp-ring estimate x mean of sharp and rounded lips (x {pccw['lip_factor_best']:.3f} CCW, x {pcw['lip_factor_best']:.3f} CW) "
          f"x grille loss K = 1 (x {pccw['grille_factors_K0p5_K1_K2'][1]:.2f} / x {pcw['grille_factors_K0p5_K1_K2'][1]:.2f}). The same formula started from "
          "the reviewed sharp-ring values gives "
        + " / ".join(f"{e['best_from_reviewed_sharp_ring']['cfm']}" for e in PR.values() if e.get("best_from_reviewed_sharp_ring"))
        + " CFM (CCW / CW).\n"
          "- *Low / high* = the lowest low end and the highest high end of the housings the product may have (`ring`, `ringR`, `ring250`, each with "
          "its own error band; for the sharp ring also the reviewed band), behind a grille of K = 2 and K = 0.5. " + ". ".join(ends) + ". The grille "
          "factors are those of the sharp ring's fan curve (for CW the curve of the wall-attached state) and are applied to every housing.\n"
          "- *The duct* enters only as the favourable bound: its best value behind a K = 0.5 grille is the least the high end must reach, and it is "
          "not part of the best value, because a 3 mm gap around a flexible moulded impeller is not a credible low-cost housing (see below).\n"
          "- The band is the stack of the extremes, not a confidence interval. Every housing that was run lies inside it at its best value behind a "
          "K = 1 grille (" + "; ".join(
              f"{d}: " + ", ".join(f"{k} {q:.4f}" for k, q in e["housings_at_best_with_grille_K1_m3s"].items()) + " m3/s" for d, e in PR.items())
        + ").\n"
          "- *Changed definition.* Before the `ring250` and `duct` runs existed, low / high were the band of the sharp ring x the extreme housing "
          f"ratio x the grille factor. With `ring250` that gives a CW low end of {pcw['previous_definition']['cfm_low_best_high'][0]} CFM, below what the "
          f"runs support: the ring250 CW ratio ({rat[('ring250', 'CW')]:.2f}) is taken against the wall-attached baseline, and the band of the sharp ring "
          f"already contains the spread between the two CW states, so the change of state was counted twice. The CW low end is now the ring250 run "
          f"itself with its own band and a K = 2 grille ({pcw['cfm_low']} CFM). Old / new ends in CFM: "
        + "; ".join(f"{d} low {e['previous_definition']['cfm_low_best_high'][0]} / {e['cfm_low']}, high {e['previous_definition']['cfm_low_best_high'][2]} / "
                    f"{e['cfm_high']}" for d, e in PR.items())
        + f". The CCW low end is lower because the reviewed band of the sharp ring is now one of the candidates (this study alone: "
          f"{pccw['this_study_alone']['cfm_low']} CFM); the CW high end is higher because the rounded ring enters with its own band, which is wide "
          "because that run is not settled. The best values did not change.")

# ---- published figure ----
twin_own = rc["twin_unit_cfm_best"]                             # 2 x the unrounded flow, as in the table of best estimates
k1 = next((o for o in GR.get("CCW", []) if o["K"] == 1.0), None)
need(abs(PUB / (2 * ZERO_LIFT["CCW"] * CFM) - 1) < 0.03, "the published figure is as large as twice the zero-lift bound (within 3 %)")
cq = vc["cfm_best"] if vc else rc["cfm_best"]                   # the sharp-ring CCW value to quote
J["published"] = (
    f"**Against the published {PUB:.0f} CFM** (taken as the twin unit on high): two impellers in sharp rings give 2 x {cq} = {2 * cq} CFM without "
    "grilles" + (f" (reviewed value; this study's own mean gives {twin_own} CFM)" if vc else "")
    + (f", about {2 * k1['cfm']} CFM with a grille loss of K = 1" if k1 else "")
    + f". The best housing computed here, the close-fitting duct with rounded lips, gives {dC['cfm']:.0f} CFM per impeller and "
      f"2 x {dC['cfm']:.0f} = {2 * round(dC['cfm'])} CFM for the pair without grilles"
    + ("; the product estimate for the pair is " + " and ".join(
        f"{e['twin_unit_cfm_low_best_high'][1]} CFM ({e['twin_unit_cfm_low_best_high'][0]} ... {e['twin_unit_cfm_low_best_high'][2]}) for {d}"
        for d, e in PR.items()) if PR else "")
    + f". {PUB:.0f} CFM is {PUB / (2 * cq):.1f} x the sharp-ring value and {PUB / (2 * round(dC['cfm'])):.1f} x the duct value. It is as large as twice the "
      f"inviscid zero-lift bound of the bladed annulus for CCW (2 x {ZERO_LIFT['CCW']:.3f} m3/s = {2 * ZERO_LIFT['CCW'] * CFM:.0f} CFM), the flow at "
      f"which the blades would do no work, so it cannot be a delivered flow of this impeller at 1250 rpm in any housing. At a fixed geometry the flow "
      f"scales with speed: {PUB / 2:.0f} CFM per impeller would need about {round(1250 * PUB / 2 / cq, -2):.0f} rpm in the sharp ring and about "
      f"{round(1250 * PUB / 2 / dC['cfm'], -2):.0f} rpm in the duct. The thrust measured on a sibling model ({SIBLING_THRUST[0]:.2f} ... "
      f"{SIBLING_THRUST[1]:.2f} N per fan, research notes) brackets the computed axial force of {rc['total_axial_force_on_air_N']:.2f} N per impeller "
      f"(sharp ring; duct {gd['F_total_N']:.2f} N); the {SIBLING_BOX_CFM} CFM box test of the same sibling does not fit the computation.")
J["closest"] = (
    "**Closest to the product:** the sharp 9 in ring (`ring`) with a grille loss of about K = 1, with the rounded ring (`ringR`) as the favourable "
    "side for the lips; this is the best value of the product estimate above. Reasons: (1) the fan is sold as '9 inch' with an 8.3 in blade, so a "
    f"bore of about {HV[('ring', 'CCW')]['opening_diameter_mm']:.1f} mm (tip gap about 9 mm) is the natural reading, while 250 mm is the visible grille "
    f"opening and not necessarily the bore; the `ring250` run shows that for CCW the choice hardly matters (x {rat[('ring250', 'CCW')]:.2f}), while for "
    f"CW the wider opening is the unfavourable side (x {rat[('ring250', 'CW')]:.2f}) and sets the low end; (2) a moulded housing has edge radii of a few "
    "millimetres, between the sharp edge and the 15 mm of `ringR`; (3) a 3 mm tip gap over 85 mm (`duct`) is not credible for a low-cost moulded "
    f"housing around a flexible one-piece impeller: `duct` is the favourable bound for a good housing (x {rat[('duct', 'CCW')]:.2f} for CCW) and enters "
    "the product estimate only through its high end; (4) the product has a grille on each side, and the fan curve shows that such losses cost flow "
    "directly.")

# ================================================= DETAILS block =================================================
J["mesh"] = (
    "The CCW result does not depend on the mesh size. The CW result looks as if it did, but what changes is the flow state: the coarse and the "
    "medium mesh converge to a steady solution in which the discharge turns outward and runs along the wall; the fine mesh gives a free swirling "
    f"jet that fluctuates about a steady mean, with {-pct(fr['CW']['mesh_h060']['Q_m3s'], fr['CW']['mesh_h077']['Q_m3s']):.0f} % less flow (see the momentum "
    "diagnosis)."
    + (f" The reviewer's run with a longer MRF zone on a mesh of the medium size also gives the free jet ({MZ['CW']['Q_m3s']:.4f} m3/s)." if MZ.get("CW") else "")
    + " The spread is therefore a change of state, not a discretisation error. This study's CW best estimate is the mean of the three meshes with "
      "the spread in its band"
    + (f"; the reviewed CW value ({vw['Q_m3s_best']:.3f} m3/s) is that of the free jet, with the attached state inside its high end" if vw else "")
    + ". For both directions the three meshes share the wall treatment, so their agreement says nothing about the near-wall error.")

# run -> (first iteration of the 50-iteration means quoted, first iteration and length of the long windows that show "no trend")
STATIONARY = {"ring_cw_h060": (300, 300, 200), "duct_ccw_h102": (450, 450, 50), "ring250_cw_h102": (200, 200, 200)}
SHORT = ("ringR_cw_h102", "open_cw_h077")
UNSTEADY = ("ring_ccw_h077_bp5", "ring_ccw_h077_bp10")
uns = {r["name"] for r in R["runs"] if not r["converged"]}
need(uns == set(STATIONARY) | set(SHORT) | set(UNSTEADY), f"runs outside the 'settled' criterion: {sorted(uns)}")
for n_, (_, f_, w_) in STATIONARY.items():       # no trend: the means over the long windows stay within 2 % (the band of the criterion)
    m_ = block_means(n_, f_, w_)
    need(len(m_) >= 3 and (max(m_) - min(m_)) / (sum(m_) / len(m_)) < 0.02, f"{n_}: window means without a trend")
lc = RUN["ring_cw_h060"].get("limit_cycle") or {}
rq = RV.get("ring_cw_h060_50_iteration_means_m3s")
b5, b10 = RF["ring_ccw_h077_bp5"]["Q_band_m3s"], RF["ring_ccw_h077_bp10"]
S6, SD, S2 = STATIONARY["ring_cw_h060"], STATIONARY["duct_ccw_h102"], STATIONARY["ring250_cw_h102"]
dearly = block_means("duct_ccw_h102", 300)[0]
J["convergence"] = (
    "A run outside the criterion is not necessarily unconverged. Three kinds:\n\n"
    "- *Stationary but fluctuating* (the mean is usable, more iterations would not settle it): "
    f"`ring_cw_h060` (the free CW jet on the fine mesh: 50-iteration means of Q {bm('ring_cw_h060', S6[0])} from iteration {S6[0]} to "
    f"{RUN['ring_cw_h060']['iterations']}, means over {S6[2]} iterations {bl('ring_cw_h060', S6[1], S6[2])}"
    + (f", cycle of about {lc['period_iterations']} iterations" if lc else "")
    + (f"; the reviewer finds {rq['min']:.4f} ... {rq['max']:.4f} m3/s from iteration {rq['from_iteration']} on with no trend and corrects the "
       "earlier wording 'not settled')" if rq else ")")
    + f"; `duct_ccw_h102` (band {RUN['duct_ccw_h102']['Q_variation_last_iters_percent']:.1f} %, drift {RUN['duct_ccw_h102']['Q_drift_percent']:+.1f} %: "
      f"50-iteration means {bm('duct_ccw_h102', SD[0])} from iteration {SD[0]} to {RUN['duct_ccw_h102']['iterations']}, after a rise from "
      f"{dearly:.4f} m3/s over iterations 301-350); `ring250_cw_h102` (band {RUN['ring250_cw_h102']['Q_variation_last_iters_percent']:.1f} %: "
      f"50-iteration means {bm('ring250_cw_h102', S2[0])} from iteration {S2[0]} to {RUN['ring250_cw_h102']['iterations']}, means over {S2[2]} "
      f"iterations {bl('ring250_cw_h102', S2[1], S2[2])}; the drift of {RUN['ring250_cw_h102']['Q_drift_percent']:+.1f} % is the difference between the "
      "two halves of a window in which Q swings by several per cent).\n"
    f"- *Too short to tell*: `ringR_cw_h102` ({RUN['ringR_cw_h102']['iterations']} iterations; Q between {RF['ringR_cw_h102']['Q_band_m3s'][0]:.3f} and "
    f"{RF['ringR_cw_h102']['Q_band_m3s'][1]:.3f} m3/s in the averaging window) and `open_cw_h077` ({RUN['open_cw_h077']['iterations']} iterations, drift "
    f"{RUN['open_cw_h077']['Q_drift_percent']:+.1f} %). They were not continued.\n"
    "- *No steady solution*: the CCW points at 5 and 10 Pa lie in the stalled part of the fan curve, where a steady frozen-rotor solution does not "
    f"exist: at 5 Pa the flow wanders between {b5[0]:.3f} and {b5[1]:.3f} m3/s, and at 10 Pa it fell from "
    f"{max(block_means('ring_ccw_h077_bp10', 0, 25)):.3f} to {b10['Q_m3s']:.3f} m3/s during the {b10['iterations']} iterations (the value given is the "
    f"mean of the last {b10['averaged_over_last_iterations']}). "
    "They are indications only; the reviewer advises against fitting a fan curve through them.")

c77, w77 = DG.get("ring_ccw_h077"), DG.get("ring_cw_h077")
if c77:
    je = c77["jet_exit_plane"]
    imp = [je["impulse_N"], c77["jet_0p1m"]["impulse_N"], c77["jet_0p3m"]["impulse_N"]]
    clos = max(abs(i / c77["F_total_N"] - 1) for i in imp)                                       # largest defect of the three planes
    J["momentum"] = (
        f"Sharp ring, CCW: an open propeller in a hole. The rotor carries {100 * c77['F_rotor_over_F_total']:.0f} % of the axial force on the air, ring and wall the rest. "
        f"At the exit plane the jet fills {100 * c77['jet_area_at_exit_over_opening_area']:.0f} % of the opening area (a free propeller slipstream contracts to 50 % "
        f"of the disc); the jet carries {je['Q_forward_m3s']:.3f} m3/s forward, and {je['Q_forward_m3s'] - c77['Q_m3s']:.3f} m3/s of that are drawn back into the opening along the bore wall, outside the blade tips. "
        f"The axial impulse is conserved downstream ({je['impulse_N']:.2f} / {c77['jet_0p1m']['impulse_N']:.2f} / {c77['jet_0p3m']['impulse_N']:.2f} N at 1 mm / 0.1 m / 0.3 m "
        f"against {c77['F_total_N']:.2f} N of total force), which closes the balance within {math.ceil(100 * clos - 1e-9)} %. Q = {c77['Q_over_propeller_limit']:.2f} x the propeller limit "
        f"sqrt(F_rotor A_disc / (2 rho)) = {c77['Q_propeller_limit_m3s']:.3f} m3/s and {c77['Q_over_duct_limit']:.2f} x the duct limit sqrt(F_total A_ring / rho) = "
        f"{c77['Q_duct_limit_m3s']:.3f} m3/s. The short sharp ring with its 8.9 mm gap carries no load: it is a hole, not a duct. The k-epsilon and the "
        f"laminar restart give the same picture (rotor share {100 * DG['ring_ccw_h102_ke']['F_rotor_over_F_total']:.0f} % and "
        f"{100 * DG['ring_ccw_h102_lam']['F_rotor_over_F_total']:.0f} %).\n\n"
        "Sharp ring, CW, coarse and medium mesh, and the laminar CW restart: the discharge clings to the wall, the net axial force on the air is "
        "zero, no jet is left 0.1 m downstream. Sharp ring CW on the fine mesh and all three CW variants: a free swirling jet (net axial force on "
        f"the air {DG['ring_cw_h060']['F_total_N']:.2f} N on the fine mesh, {DG[lW['run']]['F_total_N']:.2f} N rounded ring, {DG[pW['run']]['F_total_N']:.2f} N "
        f"250 mm opening, {gdw['F_total_N']:.2f} N duct).\n\n"
        f"Rounded ring and 250 mm opening, CCW: still a propeller in a hole (rotor {100 * DG[lC['run']]['F_rotor_over_F_total']:.0f} % and "
        f"{100 * DG[pC['run']]['F_rotor_over_F_total']:.0f} % of the force, jet on {100 * DG[lC['run']]['jet_area_at_exit_over_opening_area']:.0f} % and "
        f"{100 * DG[pC['run']]['jet_area_at_exit_over_opening_area']:.0f} % of the opening area). Duct, CCW: the housing carries a real share for the first "
        f"time: rotor {100 * gd['F_rotor_over_F_total']:.0f} %, bore and lips {100 * force(dC['run'], 'ring') / gd['F_total_N']:.0f} %, wall "
        f"{100 * force(dC['run'], 'wall') / gd['F_total_N']:.0f} % of {gd['F_total_N']:.3f} N; the jet fills {100 * gd['jet_area_at_exit_over_opening_area']:.0f} % "
        f"of the opening, the impulse is conserved ({gd['jet_exit_plane']['impulse_N']:.2f} / {gd['jet_0p1m']['impulse_N']:.2f} / "
        f"{gd['jet_0p3m']['impulse_N']:.2f} N) and Q = {gd['Q_over_duct_limit']:.2f} x the duct limit. Duct, CW: rotor {100 * gdw['F_rotor_over_F_total']:.0f} %, "
        f"jet on {100 * gdw['jet_area_at_exit_over_opening_area']:.0f} % of the opening, Q = {gdw['Q_over_duct_limit']:.2f} x the duct limit. Q above that "
        "'limit' shows what it is worth for a swirling jet: the pressure in the exit plane is below ambient (I = "
        f"{gdw['jet_exit_plane']['impulse_N']:.2f} N against J = {gdw['jet_exit_plane']['momentum_flux_N']:.2f} N), so less force is needed for the same "
        "flow than in a uniform jet at ambient pressure. No variant behaves as an ideal duct (jet at the opening area, rotor carrying half of the "
        f"force); the duct variant comes closest. Open rotor: the propeller limit sqrt(T A_disc / (2 rho)) is {DG['open_ccw_h077']['Q_propeller_limit_m3s']:.3f} "
        "m3/s for CCW, between the disc flows ahead of and behind the rotor.")
if c77 and w77:
    jc, jw = c77["jet_exit_plane"], w77["jet_exit_plane"]; pw = w77["force_on_air_in_flow_direction_N"]
    cwt = [r["thrust_N"] for r in R["runs"] if r["direction"] == "CW" and abs(r["back_pressure_Pa"]) < 1e-6]   # every CW run at free delivery
    need(len(cwt) == 8, "eight CW runs at free delivery")
    J["cw_thrust"] = (
        "**Why the CW rotor thrust is only a third of the CCW one at the same flow.** Thrust follows the axial momentum the rotor has to give the air, not "
        f"the volume flow. CCW: the blades work with their camber (zero-lift flow bound {ZERO_LIFT['CCW']:.3f} m3/s), the air leaves as a fast annular jet between r = 45 and "
        f"93 mm (peak {jc['peak_azimuthal_mean_velocity_ms']:.1f} m/s, momentum flux {jc['momentum_flux_N']:.2f} N at the exit plane) and keeps going straight; its axial "
        f"impulse of {jc['impulse_N']:.2f} N comes from the rotor alone. CW: the blades work against their camber (bound {ZERO_LIFT['CW']:.3f} m3/s); the same volume leaves slower "
        f"through a wider annulus (r = 53 ... 100 mm, peak {jw['peak_azimuthal_mean_velocity_ms']:.1f} m/s, momentum flux {jw['momentum_flux_N']:.2f} N, hardly any backflow along the bore), "
        "and on the coarse and medium mesh this swirling discharge does not form an axial jet at all: it turns outward and runs along the downstream face "
        f"of the wall. 0.1 m downstream the forward flow is {w77['jet_0p1m']['Q_forward_m3s']:.3f} m3/s and the air on the axis moves back toward the fan. The low pressure "
        f"under that wall jet pulls on ring and wall with {-(pw['ring']['total'] + pw['wall']['total']):.2f} N against the flow, which cancels the {pw['rotor']['total']:.2f} N "
        f"of the rotor: the net axial force on the air is {w77['F_total_N']:+.3f} N. The rotor only holds the pressure difference between its two faces (about 5 Pa on "
        "the bladed annulus instead of 14 Pa for CCW), and the shaft power is a third lower as well. In the free-jet state (fine mesh, the reviewer's "
        f"run, every CW variant, the bare rotor) the rotor thrust is about the same ({min(cwt):.2f} ... {max(cwt):.2f} N over all CW runs of this study "
        "at free delivery, attached or not), "
        "but nothing cancels it: the jet carries it away.")

need(not RUN[lW["run"]]["limit_cycle"] and not RUN[pW["run"]]["limit_cycle"], "ringR CW and ring250 CW: no regular cycle")
ow_, oc_ = RUN["open_cw_h077"], RUN["open_ccw_h077"]
J["variants"] = (
    f"*Rounded lips.* CCW (`{lC['run']}`, settled): the flow rises by {pc(('ringR', 'CCW')):.0f} % ({lC['Q_m3s']:.4f} against {bc['Q_m3s']:.4f} m3/s on the "
    f"same mesh size), the shaft power by {pct(lC['shaft_power_W'], bc['shaft_power_W']):.0f} % and the rotor thrust by "
    f"{pct(lC['rotor_thrust_N'], bc['thrust_N']):.0f} %. The rotor still carries {100 * lC['rotor_share_of_total_thrust']:.0f} % of the axial force on the "
    f"air and the jet still fills only half of the opening (D = {DG[lC['run']]['jet_exit_plane']['top_hat_equivalent_diameter_mm']:.0f} mm at the exit "
    f"plane): rounding removes the separation at the sharp inlet edge and lets the blade tips work harder, but with a tip gap of {lC['tip_gap_mm']:.1f} mm "
    f"the bore still does not act as a duct. CW (`{lW['run']}`): {lW['Q_m3s']:.3f} m3/s (x {rat[('ringR', 'CW')]:.2f}), not settled after "
    f"{lW['iterations']} iterations: Q wanders between {RF[lW['run']]['Q_band_m3s'][0]:.3f} and {RF[lW['run']]['Q_band_m3s'][1]:.3f} m3/s without a regular "
    f"cycle. The discharge is a wide free swirling jet (forward flow {DG[lW['run']]['jet_0p1m']['Q_forward_m3s']:.2f} m3/s 0.1 m downstream, net axial force "
    f"on the air {DG[lW['run']]['F_total_N']:+.2f} N, of which the rotor gives {lW['rotor_thrust_N']:.2f} N), not the wall-attached state of the sharp ring "
    "on the same mesh.\n\n"
    f"*250 mm opening.* CCW (`{pC['run']}`, settled after {pC['iterations']} iterations, band {pC['Q_variation_last_iters_percent']:.1f} %): "
    f"{pC['Q_m3s']:.4f} m3/s (x {rat[('ring250', 'CCW')]:.2f}), shaft power {pct(pC['shaft_power_W'], bc['shaft_power_W']):+.0f} % ({pC['shaft_power_W']:.2f} W), "
    f"rotor thrust {pct(pC['rotor_thrust_N'], bc['thrust_N']):+.0f} % ({pC['rotor_thrust_N']:.3f} N), rotor share "
    f"{100 * pC['rotor_share_of_total_thrust']:.0f} %. The jet is the one of the 9 in ring (D = "
    f"{DG[pC['run']]['jet_exit_plane']['top_hat_equivalent_diameter_mm']:.0f} against {gb['jet_exit_plane']['top_hat_equivalent_diameter_mm']:.0f} mm at the exit "
    f"plane, which is {100 * DG[pC['run']]['jet_area_at_exit_over_opening_area']:.0f} % of the larger opening); the wider hole only adds recirculation "
    f"around the tips (backflow through the exit plane {backflow(pC['run']):.3f} against {backflow('ring_ccw_h102'):.3f} m3/s) and moves the rotor toward "
    f"the loading of the bare rotor ({oc_['shaft_power_W']:.2f} W, {oc_['thrust_N']:.3f} N). CW (`{pW['run']}`, {pW['iterations']} iterations): "
    f"{pW['Q_m3s']:.4f} m3/s (x {rat[('ring250', 'CW')]:.2f} of the wall-attached baseline), fluctuating between "
    f"{RF[pW['run']]['Q_band_m3s'][0]:.3f} and {RF[pW['run']]['Q_band_m3s'][1]:.3f} m3/s without a regular cycle and without a trend (see Convergence). "
    f"A free swirling jet (net axial force on the air {DG[pW['run']]['F_total_N']:+.2f} N, rotor {pW['rotor_thrust_N']:.2f} N; D = "
    f"{DG[pW['run']]['jet_0p1m']['top_hat_equivalent_diameter_mm']:.0f} mm 0.1 m downstream). Flow, power and thrust ({pW['shaft_power_W']:.2f} W, "
    f"{pW['rotor_thrust_N']:.3f} N) are close to those of the bare rotor in CW ({ow_['Q_m3s']:.4f} m3/s through the disc, {ow_['shaft_power_W']:.2f} W, {ow_['thrust_N']:.3f} N): "
    "for CW a sharp 250 mm hole does little more than no housing.\n\n"
    f"*Duct.* CCW (`{dC['run']}`, {dC['iterations']} iterations): {dC['Q_m3s']:.4f} m3/s = {dC['cfm']:.0f} CFM (x {rat[('duct', 'CCW')]:.2f}), "
    f"{dC['shaft_power_W']:.2f} W ({pct(dC['shaft_power_W'], bc['shaft_power_W']):+.0f} %), rotor thrust {dC['rotor_thrust_N']:.3f} N "
    f"({pct(dC['rotor_thrust_N'], bc['thrust_N']):+.0f} %). Forces on the air: rotor {force(dC['run'], 'rotor'):.3f} N, bore and lips "
    f"{force(dC['run'], 'ring'):.3f} N, wall {force(dC['run'], 'wall'):.3f} N, total {gd['F_total_N']:.3f} N. That is the total of the sharp ring "
    f"({gb['F_total_N']:.3f} N on the same mesh), but {100 * (1 - gd['F_rotor_over_F_total']):.0f} % of it now comes from the housing, and the same force "
    f"moves more air: the jet is a little wider (D = {gd['jet_exit_plane']['top_hat_equivalent_diameter_mm']:.0f} against "
    f"{gb['jet_exit_plane']['top_hat_equivalent_diameter_mm']:.0f} mm at the exit plane, {100 * gd['jet_area_at_exit_over_opening_area']:.0f} % of the "
    f"smaller opening) and slower ({gd['jet_exit_plane']['top_hat_equivalent_velocity_ms']:.1f} against "
    f"{gb['jet_exit_plane']['top_hat_equivalent_velocity_ms']:.1f} m/s top-hat velocity), and the backflow through the exit plane drops from "
    f"{backflow('ring_ccw_h102'):.3f} to {backflow(dC['run']):.3f} m3/s. Q = {gd['Q_over_duct_limit']:.2f} x the duct limit and {gd['Q_over_propeller_limit']:.2f} x the propeller "
    f"limit. The run misses the 'settled' criterion by its band ({dC['Q_variation_last_iters_percent']:.1f} %): Q fluctuates between "
    f"{RF[dC['run']]['Q_band_m3s'][0]:.4f} and {RF[dC['run']]['Q_band_m3s'][1]:.4f} m3/s about a steady mean (see Convergence). CW (`{dW['run']}`, "
    f"{dW['iterations']} iterations, settled, band {dW['Q_variation_last_iters_percent']:.1f} %): {dW['Q_m3s']:.4f} m3/s = {dW['cfm']:.0f} CFM "
    f"(x {rat[('duct', 'CW')]:.2f} of the wall-attached baseline), {dW['shaft_power_W']:.2f} W ({pct(dW['shaft_power_W'], bw['shaft_power_W']):+.0f} %), rotor "
    f"thrust {dW['rotor_thrust_N']:.3f} N; a free axial jet with {gdw['F_total_N']:.3f} N of net force on the air, of which the rotor gives "
    f"{100 * gdw['F_rotor_over_F_total']:.0f} %; jet on {100 * gdw['jet_area_at_exit_over_opening_area']:.0f} % of the opening.\n\n"
    "*Reading the CW ratios.* The CW baseline on the same mesh (`ring_cw_h102`) is in the wall-attached state; all three CW variants are free jets. "
    f"Against the free jet of the sharp ring ({qfree:.4f} m3/s on the fine mesh"
    + (f", {MZ['CW']['Q_m3s']:.4f} m3/s in the reviewer's run" if MZ.get("CW") else "")
    + "; other meshes, so indicative only) the CW ratios are "
    + ", ".join(f"x {v['Q_m3s'] / (MZ['CW']['Q_m3s'] if MZ.get('CW') else qfree):.2f} ... {v['Q_m3s'] / qfree:.2f} ({n})"
                for n, v in (("ringR", lW), ("ring250", pW), ("duct", dW)))
    + f": for the lips and the duct that is about the CCW gain (x {rat[('ringR', 'CCW')]:.2f}, x {rat[('duct', 'CCW')]:.2f}). No CW variant reproduces the "
      "wall-attached state, which supports the reviewer's choice of the free jet as the CW value.\n\n"
      "*What limits these numbers.* One run per variant and direction on the coarse mesh settings. In the duct the "
    f"{dC['tip_gap_mm']:.0f} mm tip gap is about two cells wide ({R['meshes']['mesh_duct_h102']['tip_gap_cell_mm']:.1f} mm cells), and the MRF cylinder "
      "(r = 110 mm) reaches the bore, which is declared a non-rotating patch: the leakage through the gap is modelled crudely. The independent review "
      "did not cover the variants.")

ke, lmc, lmw = CL["ring_ccw_h102_ke"], CL["ring_ccw_h102_lam"], CL["ring_cw_h102_lam"]
glw = DG["ring_cw_h102_lam"]
J["closure_detail"] = (
    f"All three restarts start from the converged k-omega SST field on the coarse mesh and settle (bands {ke['Q_variation_last_iters_percent']:.1f} / "
    f"{lmc['Q_variation_last_iters_percent']:.1f} / {lmw['Q_variation_last_iters_percent']:.1f} %). They change Q by {ke['Q_change_percent']:+.1f} % "
    f"(k-epsilon, CCW), {lmc['Q_change_percent']:+.1f} % (laminar, CCW) and {lmw['Q_change_percent']:+.1f} % (laminar, CW), the shaft power by "
    f"{ke['power_change_percent']:+.1f} / {lmc['power_change_percent']:+.1f} / {lmw['power_change_percent']:+.1f} % and the rotor thrust by "
    f"{ke['thrust_change_percent']:+.1f} / {lmc['thrust_change_percent']:+.1f} / {lmw['thrust_change_percent']:+.1f} %. The flow pattern does not change: "
    "CCW stays a propeller in a hole, and the laminar CW restart stays in the wall-attached state it was started from (net axial force on the air "
    f"{glw['F_total_N']:+.3f} N, forward flow 0.1 m downstream {glw['jet_0p1m']['Q_forward_m3s']:.3f} m3/s); a restart cannot say which CW state a fresh "
    "start would reach. On this mesh a 'laminar' run is not a resolved laminar flow (the mesh and the upwind-biased scheme supply dissipation), so "
    "this measures the sensitivity to the turbulence model, not the truth at Re = 2e4 ... 5e4"
    + (f"; and with an eddy-viscosity ratio of about {RV['median_eddy_viscosity_ratio_rotor_zone']:.0f} in the rotor zone (reviewer) the model has little to "
       "act on, so the small changes are no validation of the near-wall treatment" if RV.get("median_eddy_viscosity_ratio_rotor_zone") else "")
    + f". In the k-epsilon restart the fluxes through the two plenum boundaries differ by {abs(RUN['ring_ccw_h102_ke']['mass_balance_defect_percent']):.1f} % in "
      "the mean (the downstream boundary flux is noisy); Q is the upstream flux.")
J["fan_curve"] = (
    "Near free delivery both curves fall by about 0.0035 m3/s per Pa (10 % of the flow for 2.5 Pa): the fan is weak against pressure, "
    "as expected of a propeller in a hole. CCW is stalled and unsteady from about 5 Pa on; CW stays steady up to 5 Pa but loses flow "
    f"faster ({R['fan_curve_ring_mesh_h077']['CW'][-1]['Q_m3s']:.3f} m3/s at 5 Pa). The CW points were started from the wall-attached solution and sit "
    "on that state; the fan curve of the free CW jet was not computed. The lumped K does not describe what a grille 20-40 mm from the blades does "
    "to the swirl, nor the blockage by the solid 72 mm centre cap, which covers the hub and costs little.")
J["open"] = (
    f"**Bare rotor** (`open_ccw_h077`, medium mesh settings without the wall, {RUN['open_ccw_h077']['cells'] / 1e3:.0f} k cells): thrust "
    f"{oc_['thrust_N']:.2f} N and shaft power {oc_['shaft_power_W']:.1f} W, both larger than in the sharp ring ({RUN['ring_ccw_h077']['thrust_N']:.2f} N, "
    f"{RUN['ring_ccw_h077']['shaft_power_W']:.1f} W). In free air the blade tips draw air in radially, which the wall prevents; the sharp ring makes the "
    "rotor work less, not more. For the same reason the flow of the open rotor has no single value: "
    f"{RF['open_ccw_h077']['Q_disc_tip_radius_upstream_plane_m3s']:.3f} m3/s cross the tip-radius disc 4 mm ahead of the rotor and "
    f"{RF['open_ccw_h077']['Q_disc_tip_radius_downstream_plane_m3s']:.3f} m3/s the disc 5 mm behind it. The tabulated {oc_['Q_m3s']:.3f} m3/s is their mean "
    f"and half the difference ({100 * abs(fo['Q_disc_tip_radius_downstream_plane_m3s'] - fo['Q_disc_tip_radius_upstream_plane_m3s']) / (fo['Q_disc_tip_radius_downstream_plane_m3s'] + fo['Q_disc_tip_radius_upstream_plane_m3s']):.0f} %) "
    f"is in the band. Momentum theory for a free "
    f"propeller with this thrust gives sqrt(T A_disc / (2 rho)) = {DG['open_ccw_h077']['Q_propeller_limit_m3s']:.3f} m3/s. CW (`open_cw_h077`): "
    f"{ow_['Q_m3s']:.3f} m3/s through the disc ({RF['open_cw_h077']['Q_disc_tip_radius_upstream_plane_m3s']:.3f} ahead, "
    f"{RF['open_cw_h077']['Q_disc_tip_radius_downstream_plane_m3s']:.3f} behind), thrust {ow_['thrust_N']:.2f} N, {ow_['shaft_power_W']:.1f} W; the run is not "
    f"settled after {ow_['iterations']} iterations (the disc flow wanders between {RF['open_cw_h077']['Q_band_m3s'][0]:.3f} and "
    f"{RF['open_cw_h077']['Q_band_m3s'][1]:.3f} m3/s) and was not continued. Against its camber the bare rotor moves a fifth less air than with it, at a "
    "quarter of the thrust.")
if RV:
    vm = RV.get("max_velocity_in_saved_fields_ms")
    J["review"] = (
        f"**Independent review** (`{RV['source']}`, evidence in `analysis/review_cfd/checks/`; verdict \"{RV['verdict']}\"). It covers the six baseline "
        "runs and the back-pressure points, not the housing variants and not the closure restarts. Confirmed with the reviewer's own reader of the "
        "saved fields: the rotor geometry in the mesh, the closed wall, the MRF zone and the sign of the rotation, the boundary conditions, the "
        "momentum balance, and Q recomputed from the face fluxes inside the ring"
        + (f" (within {RV['Q_recomputed_from_face_fluxes_within_percent']:.1f} % of the values here)" if RV.get("Q_recomputed_from_face_fluxes_within_percent") else "")
        + ". Its corrections, all taken over in this file:\n\n"
        f"1. CW is two flow states (see Result and Mesh sensitivity). Reviewed CW value: {rvw(vw)}, the free jet; the wall-attached state "
        f"({RV['cw_flow_states']['wall_attached']['Q_m3s_low']:.3f} ... {RV['cw_flow_states']['wall_attached']['Q_m3s_high']:.3f} m3/s) is not to be used as "
        "the CW value.\n"
        f"2. The mesh scatter is not the accuracy; reviewed CCW value {rvw(vc)}.\n"
        + (f"3. Longer MRF zone (`{MZ['CCW']['run']}`, `{MZ['CW']['run']}`, medium mesh size): CCW Q {MZ['CCW']['Q_m3s']:.4f} m3/s "
           f"({MZ['CCW']['Q_change_percent']:+.1f} %), {MZ['CCW']['shaft_power_W']:.2f} W ({MZ['CCW']['power_change_percent']:+.1f} %), "
           f"{MZ['CCW']['thrust_N']:.3f} N ({MZ['CCW']['thrust_change_percent']:+.1f} %), same flow pattern; CW after {MZ['CW']['iterations']} iterations a free jet, "
           f"Q {MZ['CW']['Q_m3s']:.4f} m3/s (band {MZ['CW']['Q_variation_last_iters_percent']:.1f} %), {MZ['CW']['shaft_power_W']:.2f} W, {MZ['CW']['thrust_N']:.3f} N. "
           "The CCW flow is robust to the position of the MRF interface; the attached CW state is not.\n" if MZ.get("CCW") and MZ.get("CW") else "")
        + (f"4. An earlier version of this file said that the converged fields stay below 15 m/s. They do not: the saved fields reach {vm['CCW']:.1f} m/s "
           f"for CCW and {vm['CW_mesh_h077']:.1f} m/s for CW on mesh_h077 (at the hooked leading edge). The 40 m/s limiter is inactive in them all the "
           "same.\n" if vm else "")
        + "5. `ring_cw_h060` was called 'not settled'. It is statistically stationary but fluctuating; its mean is a fair value of the free-jet "
          "state, and more iterations would only show whether the jet eventually attaches.\n"
          "6. Back-pressure points: only the 2.5 Pa points and CW at 5 Pa are settled, and the CW points sit on the wall-attached state.\n\n"
          "Left open by the review: which CW state a real fan takes (a grille, the housing rim or a window frame would decide; a steady frozen-rotor "
          "RANS cannot), the near-wall and transition error at these Reynolds numbers, and the difference between a steady frozen rotor and the real "
          "unsteady flow (no transient run was made).")

new = ("duct_ccw_h102", "duct_cw_h102", "ring250_ccw_h102", "ring250_cw_h102", "ring_ccw_h102_ke", "ring_cw_h102_lam")
need(all(n in RUN for n in new), "the six runs added on 3 December are in results.json")
J["dropped"] = (
    "**Added after the first version, and what is still not done.** The first version of this file was written with 16 runs; the `duct` and "
    "`ring250` variants, the k-epsilon restart and the laminar CW restart had been dropped for lack of CPU time. The study lead has run them since "
    "(`scripts/queue5b.sh` with the file `RUN_TAIL5`, then `scripts/queue6.sh`; logs `queue5.log`, `queue6.log`): "
    + ", ".join(f"`{n}` ({RUN[n]['iterations']} iterations)" for n in new) + "."
    + (" The first runs of " + ", ".join(f"`{n}`" for n in EXT) + " had " + " / ".join(str(a) for a, _ in EXT.values())
       + " iterations and were extended by `scripts/queue6.sh`." if EXT else "")
    + " All of them, and the laminar CCW restart and `ringR`, are on the coarse mesh settings (h0 = 102.4 mm), not the medium ones as first planned; "
      "`plot_data/` holds the coarse-mesh fields for them. Still not done: more iterations for `ringR_cw_h102`, `open_cw_h077` and the stalled "
      "back-pressure points; the variants on a finer mesh; a fresh CW start with another closure and a transient (sliding-mesh) run, which is what "
      "it would take to decide between the two CW states; a mesh with prism layers to test the near-wall treatment.")

# ================================================= CAVEATS block =================================================
mb = sorted(R["runs"], key=lambda r: -abs(r["mass_balance_defect_percent"]))
ux = [RF[n]["residuals_initial_last_iter"]["Ux_initial"] for n in RF]
pp = [RF[n]["residuals_initial_last_iter"]["p_initial"] for n in RF]
RES_STALL = 5e-3                                                                                 # initial residual of Ux above this: stalled
stall = [n for n in RF if RF[n]["residuals_initial_last_iter"]["Ux_initial"] > RES_STALL]
uxs = statistics.median(RF[n]["residuals_initial_last_iter"]["Ux_initial"] for n in stall)
pps = statistics.median(RF[n]["residuals_initial_last_iter"]["p_initial"] for n in stall)
ATTACHED = [n for n in RF if n.startswith("ring_cw_") and n != "ring_cw_h060"]                   # the wall-attached CW solutions
need(all(DG[n]["discharge"].startswith("radial jet") for n in ATTACHED if n in DG), "the sharp-ring CW runs other than ring_cw_h060 are wall-attached")
need(max(RF[n]["residuals_initial_last_iter"]["Ux_initial"] for n in ATTACHED) < 1e-3
     and min(ux) == min(RF[n]["residuals_initial_last_iter"]["Ux_initial"] for n in ATTACHED),
     "the residuals of U fall below 1e-3 in the wall-attached CW runs, which include the lowest of all runs")
need({n for n in RF if RF[n]["residuals_initial_last_iter"]["Ux_initial"] < 1e-3} == set(ATTACHED), "only the wall-attached CW runs have residuals of U below 1e-3")
need(uns <= set(stall), "every run outside the 'settled' criterion has stalled residuals")
need(all(DG[n]["discharge"].startswith("axial jet") for n in stall if n in DG), "the free-delivery runs with stalled residuals have an axial jet")
need(dW["converged"] and not lW["converged"] and not pW["converged"] and not RUN["ring_cw_h060"]["converged"]
     and (not MZ.get("CW") or MZ["CW"]["Q_variation_last_iters_percent"] > 2.0), "the free CW jet fluctuates in every run except the duct")
up1 = lambda x: math.ceil(10 * abs(x) - 1e-9) / 10                                               # rounded up to one decimal
side = [RUN[n]["iterations"] for n in RUN if RUN[n]["case"] != "ring" and RUN[n]["case"] != "open" or RUN[n]["model"] != "kOmegaSST"]
pw_all = [e["shaft_power_W"] for e in BE.values()] + [v["shaft_power_W"] for v in (vc, vw) if v]   # this study and the reviewed values
term = {"iteration": "the iteration scatter of the unsettled run", "disc_flux_definition": "the definition of the disc flow", "mesh": "the mesh term"}
geo_not_largest = []
for (c_, d_), e_ in BE.items():
    k_, v_ = max(e_["error_budget_percent"].items(), key=lambda kv: kv[1])
    if k_ != "geometry":
        geo_not_largest.append(f"{'the bare rotor' if c_ == 'open' else '`' + c_ + '`'} {d_} ({term[k_]}, {v_:.0f} %)")
e1 = lambda x: f"{x:.0e}".replace("e-0", "e-")
J["caveats"] = "\n".join([
    "1. **Housing (the largest unknown).** The real bore around the impeller, its lips, the motor on the -Z side, the three-armed mount, the 72 mm "
    "centre cap and both grilles are not modelled. The housing variants show how far the bore alone moves the flow: from x "
    f"{min(rat.values()):.2f} (sharp 250 mm opening, CW) to x {max(rat.values()):.2f} (close-fitting duct, CCW) of the sharp ring. The grilles enter only "
    "as a lumped loss on the fan curve of the sharp ring. A grille close to the blades also changes the swirl and, for CW, may decide whether the "
    "discharge clings to the wall.",
    "2. **Geometry.** The impeller is reverse-engineered from photos. Camber +-1 mm and scale +-2 % are worth about +-8 % of Q (geometry audit); "
    "this is the largest term of the error budget of "
    + ("every case." if not geo_not_largest else f"{len(BE) - len(geo_not_largest)} of the {len(BE)} cases; larger terms: " + ", ".join(geo_not_largest) + "."),
    "3. **Steady frozen-rotor RANS.** The housing is axisymmetric, so no rotor-stator interaction is lost, but the stalled back-pressure points and "
    "the CW flow are unsteady: for CW the steady solver returns either the wall-attached branch (sharp ring, coarse and medium mesh) or a "
    "free jet (fine mesh, the reviewer's run, every CW variant), which fluctuates in all of these runs except the duct, and it cannot say which "
    "one a real fan takes. The MRF zone ends "
    "3.6 mm / 5 mm from the blade edges"
    + (f"; the reviewer's run with a longer zone leaves the CCW flow unchanged ({MZ['CCW']['Q_change_percent']:+.1f} %), raises the shaft power by "
       f"{MZ['CCW']['power_change_percent']:.1f} % and the rotor thrust by {MZ['CCW']['thrust_change_percent']:.1f} %, and gives the free jet for CW" if MZ.get("CCW") else "")
    + f". {rc['error_budget_percent']['frozen_rotor']:.0f} % stay in the budget of Q for the frozen-rotor treatment as a whole; that is an assumption, "
      "no transient run was made.",
    f"4. **Low Reynolds number and wall treatment.** The chord Reynolds number is 2e4 ... 5e4. k-omega SST runs fully turbulent with wall functions "
    f"on a mesh without prism layers (y+ on the blades {min(r['yPlus_blades_avg'] for r in R['runs'] if r['yPlus_blades_avg'] == r['yPlus_blades_avg']):.0f}-"
    f"{max(r['yPlus_blades_avg'] for r in R['runs'] if r['yPlus_blades_avg'] == r['yPlus_blades_avg']):.0f} on average, up to {ypmax:.0f}). Laminar "
    f"separation and transition are not modelled. The closure restarts change Q by at most {cmax:.1f} %, but they share the mesh: they give the size "
    "of the closure effect, not the right answer"
    + (f". The reviewer's judgement for this item is {vc['low_percent_of_best']:+.0f} / {vc['high_percent_of_best']:+.0f} % on Q"
       + (f", with the CCW flow more likely {RV['ccw_flow_more_likely_too_high_by_percent'][0]}-{RV['ccw_flow_more_likely_too_high_by_percent'][1]} % too "
          "high than too low" if RV.get("ccw_flow_more_likely_too_high_by_percent") else "") if vc else "")
    + ".",
    f"5. **Convergence.** The judgement rests on Q, force and torque, not on the residuals. The initial residuals at the last iteration fall below "
    f"1e-3 for U only in the {len(ATTACHED)} steady wall-attached CW solutions (down to {e1(min(ux))} for U and {e1(min(pp))} for p). In {len(stall)} of the "
    f"{len(RF)} runs they stay above {e1(RES_STALL)} for U (typically {e1(uxs)} for U and {e1(pps)} for p, at worst {e1(max(ux))} and {e1(max(pp))}): all "
    f"{len(uns)} runs outside the 'settled' criterion and {len(stall) - len(uns)} settled runs with an axial jet. {len(uns)} of {len(R['runs'])} runs are outside the 'settled' criterion: {len(STATIONARY)} fluctuate about a steady mean, "
    f"{len(SHORT)} are too short to tell, {len(UNSTEADY)} have no steady solution (see Convergence). The variant and closure runs are single runs of {min(side)}-{max(side)} iterations on "
    "the coarse mesh.",
    f"6. **Domain.** A 1.3 m box with total-pressure boundaries 0.65 m from the fan cuts the far field of the jet. The fluxes through the two plenum "
    f"boundaries agree within {up1(mb[1]['mass_balance_defect_percent']):.1f} % in the mean in every run except `{mb[0]['name']}` "
    f"({up1(mb[0]['mass_balance_defect_percent']):.1f} %).",
    "7. **Speed.** 1250 rpm is taken from sibling models. Q scales with rpm, pressures and thrust with rpm^2, shaft power with rpm^3.",
    f"8. **Shaft power** is aerodynamic only ({min(pw_all):.1f} ... {max(pw_all):.1f} W per impeller over all cases, reviewed values included). It cannot be compared with the 65 W nameplate input "
    "of two small induction motors.",
    "9. **Rotor thrust** includes the force on the disc that closes the cup of the hub"
    + (f" ({RV['force_on_cap_disc_in_ccw_rotor_thrust_N']:+.3f} N for CCW, reviewer)" if RV.get("force_on_cap_disc_in_ccw_rotor_thrust_N") else "")
    + "; in the product the cup faces the motor."])

bad = [w for ok, w in CHECKS if not ok]
if bad:
    sys.exit("readme_judgements.py: the hand-written text no longer matches results.json; revise it. Failed: " + "; ".join(bad))
json.dump(J, open(f"{HERE}/readme_judgements.json", "w"), indent=1)
print(f"readme_judgements.json written ({len(CHECKS)} statements checked against results.json)")
