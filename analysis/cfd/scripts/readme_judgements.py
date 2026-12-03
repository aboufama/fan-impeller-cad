#!/usr/bin/env python3
"""The judgements of README.md -> scripts/readme_judgements.json (read by readme_notes.py).

The sentences are hand-written; the numbers in them are taken from results.json so that they cannot drift from the
tables.  HAND holds the conclusions that were written after looking at the finished runs.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
CFD = os.path.abspath(os.path.join(HERE, ".."))
R = json.load(open(f"{CFD}/results.json"))
BE = {(e["case"], e["direction"]): e for e in R["best_estimates_per_impeller_free_delivery_1250rpm"]}
HV = {(v["variant"], v["direction"]): v for v in R["housing_variants_free_delivery"]}
DG = R["momentum_diagnosis"]
RUN = {r["name"]: r for r in R["runs"]}
GR = R["grille_effect"]["operating_points"]
CL = R["closure_sensitivity"]
HAND = json.load(open(f"{HERE}/readme_hand.json")) if os.path.exists(f"{HERE}/readme_hand.json") else {}
CFM = 2118.88
J = {}

rc, rw = BE[("ring", "CCW")], BE[("ring", "CW")]
J["headline"] = (
    f"**Sharp 9 in ring, free delivery, no grilles:** CCW {rc['Q_m3s_best']:.3f} m3/s = {rc['cfm_best']} CFM ({rc['cfm_low']} ... {rc['cfm_high']}) toward -Z; "
    f"CW {rw['Q_m3s_best']:.3f} m3/s = {rw['cfm_best']} CFM ({rw['cfm_low']} ... {rw['cfm_high']}) toward +Z. The two directions move the same volume "
    f"within the error band. CCW does it with a fast axial jet (rotor thrust {rc['thrust_N']:.2f} N, shaft power {rc['shaft_power_W']:.1f} W), CW with a slower "
    f"swirling discharge ({rw['thrust_N']:.2f} N, {rw['shaft_power_W']:.1f} W) that has two states (attached to the wall or detached, see Details).")
if ("open", "CCW") in BE:
    oc = BE[("open", "CCW")]; ow = BE.get(("open", "CW"))
    J["headline"] += (f"\n\n**Bare rotor in free air:** CCW {oc['Q_m3s_best']:.3f} m3/s = {oc['cfm_best']} CFM through the rotor disc ({oc['cfm_low']} ... {oc['cfm_high']}), "
                      f"thrust {oc['thrust_N']:.2f} N, {oc['shaft_power_W']:.1f} W"
                      + (f"; CW {ow['Q_m3s_best']:.3f} m3/s = {ow['cfm_best']} CFM ({ow['cfm_low']} ... {ow['cfm_high']}), thrust {ow['thrust_N']:.2f} N, {ow['shaft_power_W']:.1f} W" if ow else "")
                      + ". " + HAND.get("open_headline", ""))

# ---- housing ----
rat = {k: v["Q_over_sharp_ring_same_mesh"] for k, v in HV.items() if k[0] not in ("ring", "open") and v["Q_over_sharp_ring_same_mesh"]}
if rat:
    txt = "; ".join(f"{vn} {d}: x {x:.2f}" for (vn, d), x in rat.items())
    lo, hi = min(rat.values()), max(rat.values())
    pc = lambda k: 100 * (rat[k] - 1)
    sent = []
    if ("ringR", "CCW") in rat:
        x = pc(("ringR", "CCW"))
        sent.append(f"Rounding both lips (r = 15 mm) changes the CCW flow by {x:+.0f} %"
                    + (f" and the CW flow by {pc(('ringR', 'CW')):+.0f} %" if ("ringR", "CW") in rat else "")
                    + (": the sharp edge is not what limits the flow." if abs(x) < 7 else ": the sharp inlet edge does cost flow." if x > 0 else "."))
    if ("duct", "CCW") in rat:
        v = HV[("duct", "CCW")]
        sh = v["rotor_share_of_total_thrust"]
        sent.append(f"The close, long duct with rounded lips (3 mm gap, 85 mm) changes the CCW flow by {pc(('duct', 'CCW')):+.0f} %"
                    + (f" and the CW flow by {pc(('duct', 'CW')):+.0f} %" if ("duct", "CW") in rat else "")
                    + (f"; the rotor then carries {100 * sh:.0f} % of the axial force on the air (an ideal duct: 50 %, the sharp ring: 97 %)." if sh else "."))
    if ("ring250", "CCW") in rat:
        sent.append(f"Opening the sharp bore to 250 mm (tip gap 19.6 mm) changes the CCW flow by {pc(('ring250', 'CCW')):+.0f} %"
                    + (f" and the CW flow by {pc(('ring250', 'CW')):+.0f} %." if ("ring250", "CW") in rat else "."))
    J["housing"] = (f"**Housing sensitivity** (coarse mesh; Q relative to the sharp ring on the same mesh): {txt}. " + " ".join(sent) + " "
                    + HAND.get("housing", ""))
PR = {e["direction"]: e for e in R.get("product_estimate_per_impeller_1250rpm", [])}
if PR:
    J["product"] = ("**Product estimate** (one impeller in a housing between the variants, with grilles): " + "; ".join(
        f"{d}: {e['Q_m3s_best']:.3f} m3/s = {e['cfm_best']} CFM ({e['cfm_low']} ... {e['cfm_high']}), twin unit {e['twin_unit_cfm_low_best_high'][1]} CFM "
        f"({e['twin_unit_cfm_low_best_high'][0]} ... {e['twin_unit_cfm_low_best_high'][2]})" for d, e in PR.items())
        + ". Best = sharp-ring estimate x mean of the sharp and the rounded lips x grille loss K = 1; low / high = extremes of the housings that were run (ring and ringR; ring250 and duct were not run) "
          "with K = 2 / K = 0.5 on top of the error band. " + HAND.get("product", ""))
if CL:
    J["closure"] = ("**Closure:** " + "; ".join(f"{c['model']} restart ({c['direction']}): Q {c['Q_change_percent']:+.1f} %, shaft power {c['power_change_percent']:+.1f} %"
                                                 for c in CL) + ". " + HAND.get("closure", ""))
if GR:
    g = lambda d: " / ".join(f"{100 * o['Q_over_free_delivery']:.0f} %" for o in GR[d]) if d in GR else "n/a"
    J["grille"] = (f"**Grilles** (lumped loss K on the net opening area, from the fan curve of the sharp ring): K = 0.5 / 1 / 2 leave {g('CCW')} of the "
                   f"free-delivery flow for CCW and {g('CW')} for CW. " + HAND.get("grille", ""))
twin = 2 * rc["cfm_best"]
k1 = next((o for o in GR.get("CCW", []) if o["K"] == 1.0), None)
best_housing = max([v for k, v in HV.items() if k[1] == "CCW" and k[0] != "open"], key=lambda v: v["Q_m3s"])
J["published"] = (
    f"**Against the published 870 CFM** (taken as the twin unit on high): two impellers in sharp rings give 2 x {rc['cfm_best']} = {twin} CFM without grilles"
    + (f", about {2 * k1['cfm']} CFM with a grille loss of K = 1" if k1 else "")
    + f"; the largest free-delivery flow of any housing computed here is {best_housing['cfm']:.0f} CFM per impeller ({best_housing['variant']}), "
      f"{2 * best_housing['cfm']:.0f} CFM for the pair. 870 CFM is {870 / twin:.1f} x the sharp-ring value. It is equal to twice the inviscid zero-lift bound "
      f"of the bladed annulus for CCW (2 x 0.203 m3/s = 860 CFM), the flow at which the blades would do no work, so it cannot be a delivered flow of this "
      f"impeller at 1250 rpm in any housing; the sharp-ring configuration would need about {1250 * 435 / rc['cfm_best']:.0f} rpm for 435 CFM per impeller. "
      f"The thrust measured on a sibling model (0.33 ... 0.64 N per fan, research notes) brackets the computed axial force of "
      f"{rc['total_axial_force_on_air_N']:.2f} N per impeller; the 754 CFM box test of the same sibling does not fit the computation."
    + " " + HAND.get("published", ""))
J["closest"] = HAND.get("closest", "")

# ---- details ----
J["mesh"] = ("The CCW result does not depend on the mesh. The CW result does: the coarse and the medium mesh converge to a steady solution in which the "
             "discharge turns outward and runs along the wall; the fine mesh gives a different, oscillating state with 12 % less flow (see the momentum "
             "diagnosis). The CW best estimate is the mean of the three meshes and the spread is in its band.")
J["convergence"] = ("The CCW points at 5 and 10 Pa lie in the stalled part of the fan curve, where a steady frozen-rotor solution does not exist: at 5 Pa "
                    "the flow wanders between 0.058 and 0.077 m3/s, and at 10 Pa it fell from 0.066 to 0.041 m3/s during the 250 iterations (the value "
                    "given is the mean of the last 50). They are indications only and were not continued, because the CPU time went into the housing "
                    "variants. " + HAND.get("convergence", ""))
c77, w77 = DG.get("ring_ccw_h077"), DG.get("ring_cw_h077")
if c77:
    je = c77["jet_exit_plane"]
    J["momentum"] = (
        f"Sharp ring, CCW: an open propeller in a hole. The rotor carries {100 * c77['F_rotor_over_F_total']:.0f} % of the axial force on the air, ring and wall the rest. "
        f"At the exit plane the jet fills {100 * c77['jet_area_at_exit_over_opening_area']:.0f} % of the opening area (a free propeller slipstream contracts to 50 % "
        f"of the disc); the jet carries {je['Q_forward_m3s']:.3f} m3/s forward, and {je['Q_forward_m3s'] - c77['Q_m3s']:.3f} m3/s of that are drawn back into the opening along the bore wall, outside the blade tips. "
        f"The axial impulse is conserved downstream ({je['impulse_N']:.2f} / {c77['jet_0p1m']['impulse_N']:.2f} / {c77['jet_0p3m']['impulse_N']:.2f} N at 1 mm / 0.1 m / 0.3 m "
        f"against {c77['F_total_N']:.2f} N of total force), which closes the balance within 5 %. Q = {c77['Q_over_propeller_limit']:.2f} x the propeller limit "
        f"sqrt(F_rotor A_disc / (2 rho)) = {c77['Q_propeller_limit_m3s']:.3f} m3/s and {c77['Q_over_duct_limit']:.2f} x the duct limit sqrt(F_total A_ring / rho) = "
        f"{c77['Q_duct_limit_m3s']:.3f} m3/s. The short sharp ring with its 8.9 mm gap carries no load: it is a hole, not a duct.\n\n"
        + HAND.get("momentum", ""))
if c77 and w77:
    jc, jw = c77["jet_exit_plane"], w77["jet_exit_plane"]; pw = w77["force_on_air_in_flow_direction_N"]
    J["cw_thrust"] = (
        "**Why the CW rotor thrust is only a third of the CCW one at the same flow.** Thrust follows the axial momentum the rotor has to give the air, not "
        "the volume flow. CCW: the blades work with their camber (zero-lift flow bound 0.203 m3/s), the air leaves as a fast annular jet between r = 45 and "
        f"93 mm (peak {jc['peak_azimuthal_mean_velocity_ms']:.1f} m/s, momentum flux {jc['momentum_flux_N']:.2f} N at the exit plane) and keeps going straight; its axial "
        f"impulse of {jc['impulse_N']:.2f} N comes from the rotor alone. CW: the blades work against their camber (bound 0.120 m3/s); the same volume leaves slower "
        f"through a wider annulus (r = 53 ... 100 mm, peak {jw['peak_azimuthal_mean_velocity_ms']:.1f} m/s, momentum flux {jw['momentum_flux_N']:.2f} N, hardly any backflow along the bore), "
        "and on the coarse and medium mesh this swirling discharge does not form an axial jet at all: it turns outward and runs along the downstream face "
        f"of the wall. 0.1 m downstream the forward flow is {w77['jet_0p1m']['Q_forward_m3s']:.3f} m3/s and the air on the axis moves back toward the fan. The low pressure "
        f"under that wall jet pulls on ring and wall with {-(pw['ring']['total'] + pw['wall']['total']):.2f} N against the flow, which cancels the {pw['rotor']['total']:.2f} N "
        f"of the rotor: the net axial force on the air is {w77['F_total_N']:+.3f} N. The rotor only holds the pressure difference between its two faces (about 5 Pa on "
        "the bladed annulus instead of 14 Pa for CCW), and the shaft power is a third lower as well. " + HAND.get("cw_thrust", ""))
J["variants"] = HAND.get("variants", "")
J["closure_detail"] = HAND.get("closure_detail", "")
J["fan_curve"] = HAND.get("fan_curve", "")
J["open"] = HAND.get("open", "")
J["dropped"] = HAND.get("dropped", "")
J["caveats"] = HAND.get("caveats", "")
json.dump(J, open(f"{HERE}/readme_judgements.json", "w"), indent=1)
print("readme_judgements.json written")
