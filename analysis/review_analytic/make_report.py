#!/usr/bin/env python3
"""Writes report.md and corrected.json of the adversarial review from the json files produced by run_theirs.py,
review_calc.py, reconcile.py and extra.py (run those first).  The tables are filled from those files; the corrected
low / best / high values are the reviewer's decisions and are set in CORRECTED below."""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
L = lambda n: json.load(open(os.path.join(HERE, n)))
th, rc, rec, ex = L("theirs.json"), L("review_calc.json"), L("reconcile.json"), L("extra.json")
CFM = 2118.88
q = lambda cfm: cfm / CFM

# ---------------------------------------------------------------------------------------------- reviewer's decisions
CORRECTED = [
    dict(case="ring", direction="CCW", air_moves_toward="-Z", cfm_low=170, cfm_best=200, cfm_high=240, shaft_power_W=3.7, thrust_N=0.60,
         thrust_toward="+Z",
         basis="Momentum-consistent contracting-jet closure (K_tot 3.0-3.4), swirl-pressure terms kept, classical tip factor; "
               "three models agree within +/-5 % at equal settings (A 193-199, reviewer 198-205, B 209-216 CFM)."),
    dict(case="ring", direction="CW", air_moves_toward="+Z", cfm_low=100, cfm_best=148, cfm_high=190, shaft_power_W=3.0, thrust_N=0.25,
         thrust_toward="-Z",
         basis="Same closure; midway between no swirl credit (109-140 CFM) and full radial-equilibrium credit (162-169 CFM). "
               "Indicative only: the hooked edge leads and is separated, and the momentum model is outside its range."),
    dict(case="open", direction="CCW", air_moves_toward="-Z", cfm_low=160, cfm_best=187, cfm_high=212, shaft_power_W=3.8, thrust_N=0.65,
         thrust_toward="+Z",
         basis="Free rotor, far wake at twice the disc velocity, swirl-pressure terms of general momentum theory kept "
               "(A with them 185, reviewer 189, B with classical tip factor 200 CFM)."),
    dict(case="open", direction="CW", air_moves_toward="+Z", cfm_low=85, cfm_best=130, cfm_high=165, shaft_power_W=3.1, thrust_N=0.25,
         thrust_toward="-Z",
         basis="Free rotor; midway between no swirl credit (89-122 CFM) and radial-equilibrium credit (149-159 CFM). Least "
               "reliable of the four."),
]
CLOSURES = [
    dict(case="ring_closure_duct_like", direction="CCW", air_moves_toward="-Z", cfm_low=235, cfm_best=255, cfm_high=271, shaft_power_W=2.8,
         thrust_N=0.31, thrust_toward="+Z",
         basis="Closure asked for, NOT believed: jet at the area it has at the rotor, Q = sqrt(T_total A / rho), K_tot 1.0 "
               "(A 242, reviewer 253, B 271 CFM). Needs 0.35 N of forward suction on the housing; a flat wall gives at most "
               "0.13 N. With a sharp-inlet loss of 0.5 heads (K_tot 1.5): 229 / 238 / 254 CFM."),
    dict(case="ring_closure_duct_like", direction="CW", air_moves_toward="+Z", cfm_low=183, cfm_best=200, cfm_high=206, shaft_power_W=2.4,
         thrust_N=0.15, thrust_toward="-Z",
         basis="Closure asked for, NOT believed: K_tot 1.0 (A 206, reviewer 197, B 201 CFM); with inlet loss K_tot 1.5: 182 / "
               "183 / 191 CFM."),
    dict(case="ring_closure_open_propeller_in_hole", direction="CCW", air_moves_toward="-Z", cfm_low=165, cfm_best=187, cfm_high=205,
         shaft_power_W=3.8, thrust_N=0.65, thrust_toward="+Z",
         basis="Closure asked for, lower limit of the ring case: slipstream contracts to half, Q = sqrt(T A / (2 rho)), "
               "K_tot 4.0 (A 165 without / 185 with swirl terms, reviewer 189, B 205 CFM). Identical to case open."),
    dict(case="ring_closure_open_propeller_in_hole", direction="CW", air_moves_toward="+Z", cfm_low=85, cfm_best=130, cfm_high=160,
         shaft_power_W=3.1, thrust_N=0.25, thrust_toward="-Z",
         basis="Closure asked for, lower limit of the ring case: K_tot 4.0 (A 112, reviewer 89 without / 149 with swirl "
               "credit, B 122 / 159 CFM). Identical to case open."),
]
for c in CORRECTED + CLOSURES:
    for k in ("low", "best", "high"):
        c["Q_m3s_" + k] = round(q(c["cfm_" + k]), 4)
json.dump(dict(corrected=CORRECTED, closures=CLOSURES), open(os.path.join(HERE, "corrected.json"), "w"), indent=1)

# ---------------------------------------------------------------------------------------------- helpers
def R(key):
    return rec[key]


def cl(d, name):
    return rec["closures|%s|%s" % (d, name)]


NAMES = [("duct-like, K_tot 1.0 (sigma_d 1)", "duct-like, jet at rotor area", 1.0),
         ("duct-like + sharp-inlet loss, K_tot 1.5", "duct-like with 0.5 heads inlet loss", 1.5),
         ("propeller in wall, K_tot 3.0", "propeller in a wall (B's best)", 3.0),
         ("momentum-consistent, K_tot 3.4", "momentum-consistent (reviewer)", 3.4),
         ("open propeller in hole, K_tot 4.0 (sigma_d 0.5)", "open propeller in a hole = case open", 4.0)]


def f0(x):
    return "%.0f" % x


out = []
w = out.append
w("# Adversarial review of the two analytical flow estimates (A: blade-element momentum, B: cascade)")
w("")
w("Working directory `analysis/review_analytic/`. One impeller, 1250 rpm, rho = 1.20 kg/m3, nu = 1.5e-5 m2/s,")
w("1 m3/s = 2118.88 CFM. \"CCW\" / \"CW\" = rotation seen from +Z. `analysis/cfd/` and `analysis/review_cfd/` were not read.")
w("The tables below are written by `make_report.py` from the json files of my own runs; nothing was changed in")
w("`analysis/bemt/` or `analysis/cascade/` (their modules were imported read-only).")
w("")
w("## 1. Verdict")
w("")
w("**Sound with corrections for CCW; indicative only for CW.** No sign, unit, area or conversion error was found in")
w("either estimate. Both contain modelling inconsistencies in the momentum balance; in estimate A two of them nearly")
w("cancel for the main case. Put on the same closure, the same swirl terms and the same tip treatment, A, B and my own")
w("independent calculation agree within +/-5 % for CCW.")
w("")
w("Corrected values, per impeller, free delivery, no grilles:")
w("")
w("| case | rotation | air moves toward | Q low / best / high, m3/s | CFM low / best / high | shaft power, W | blade thrust, N | estimate A | estimate B |")
w("|---|---|---|---|---|---|---|---|---|")
AB = {("ring", "CCW"): ("196 (160-237)", "220 (194-253)"), ("ring", "CW"): ("139 (97-180)", "169 (135-189)"),
      ("open", "CCW"): ("165 (152-188)", "205 (175-225)"), ("open", "CW"): ("112 (83-131)", "159 (118-170)")}
for c in CORRECTED:
    w("| %s | %s | %s | %.3f / **%.3f** / %.3f | %d / **%d** / %d | %.1f | %.2f toward %s | %s | %s |" % (
        c["case"], c["direction"], c["air_moves_toward"], c["Q_m3s_low"], c["Q_m3s_best"], c["Q_m3s_high"], c["cfm_low"], c["cfm_best"],
        c["cfm_high"], c["shaft_power_W"], c["thrust_N"], c["thrust_toward"], *AB[(c["case"], c["direction"])]))
w("")
w("The ring case under the two closures named in the task (same blade forces model, only the closure changes):")
w("")
w("| closure for case ring | CCW: A / reviewer / B, CFM | CCW taken | CW: A / reviewer / B, CFM | CW taken | status |")
w("|---|---|---|---|---|---|")
d1, d4 = cl("CCW", NAMES[0][0]), cl("CCW", NAMES[4][0])
e1, e4 = cl("CW", NAMES[0][0]), cl("CW", NAMES[4][0])
w("| duct-like: jet at the area it has at the rotor, Q = sqrt(T_total A / rho), K_tot 1.0 | %s / %s / %s | 255 (235-271) | %s / %s / %s | 200 (183-206) | upper bound, not defensible for a sharp-edged opening |" % (
    f0(d1["A_swirl"]["cfm"]), f0(d1["rev_full"]["cfm"]), f0(d1["B_sre"]["cfm"]), f0(e1["A_swirl"]["cfm"]), f0(e1["rev_full"]["cfm"]), f0(e1["B_sre"]["cfm"])))
w("| open propeller in a hole: slipstream contracts to half, Q = sqrt(T A / (2 rho)), K_tot 4.0 | %s (%s without swirl terms) / %s / %s | 187 (165-205) | %s / %s without, %s with swirl credit / %s | 130 (85-160) | lower limit; equals case open |" % (
    f0(d4["A_swirl"]["cfm"]), f0(d4["A_noswirl"]["cfm"]), f0(d4["rev_full"]["cfm"]), f0(d4["B_sre"]["cfm"]),
    f0(e4["A_noswirl"]["cfm"]), f0(e4["rev_noswirl"]["cfm"]), f0(e4["rev_sre"]["cfm"]), f0(e4["B_sre"]["cfm"])))
w("")
w("- The same blade forces would give 41 % more flow under the duct-like closure than under the open-propeller one.")
w("  The operating point moves along a steep fan curve, so the difference in delivered flow is 34 % (CCW, my model).")
w("- **What is defensible for this geometry: the contracting jet, about 3 to 8 % above the open-propeller value.**")
w("  The duct-like closure needs a forward suction force of 0.35 N on the housing. A flat wall with a sharp-edged")
w("  hole can supply at most 0.08 to 0.13 N at these flows (section 4.2), and there is no other forward-facing")
w("  surface. Granting a sharp-inlet loss of 0.5 heads lowers the need to 0.15 N, but that variant also needs the")
w("  stream to re-attach and fill a ring of 0.2 diameters whose gap is open to the room behind it.")
w("- Pair of impellers, CCW, ring: 400 CFM (340-480), 46 % of the published 870 CFM. 435 CFM per impeller stays")
w("  out of reach under every closure (the inviscid no-load flow is 431 CFM).")
w("- **Where A and B disagree.** Ring CCW (196 against 220): A's number is the closer one, B's reasoning is the better")
w("  one. A is right by cancellation: its closure is too generous (+7 to +12 %) and it drops the swirl-pressure terms (-7 to -9 %).")
w("  B derives its closure from the momentum balance and keeps the swirl pressure, but is about 10 % high: tip factor")
w("  squared (+2 %), camber effectiveness 0.75 (+2 %), K_tot 3.0 where the balance gives 3.2 to 3.7 (+2 to 3 %), a")
w("  more heavily loaded blade model (+3 %). Open CCW (165 against 205): the truth is between, A is 12 % low for the same reason")
w("  (its own alternative with swirl terms gives 185). CW (139 against 169, 112 against 159): neither is reliable; A")
w("  is at the low end (no swirl credit, lift plateau 0.35), B at the high end (full swirl credit, lift cap 0.8).")
w("")
w("## 2. What was done")
w("")
w("| step | script | result |")
w("|---|---|---|")
w("| Rerun both models without writing into their directories | `run_theirs.py` -> `theirs.json` | all published baseline numbers reproduced exactly |")
w("| Perturb them: closure scan, swirl terms on / off, section-model switches, tip factor | `run_theirs.py`, `reconcile.py` | sections 4 and 6 |")
w("| Own calculation from `sections.json`, written from scratch | `review_calc.py` -> `review_calc.json` | section 5 |")
w("| A, B and mine at identical settings | `reconcile.py` -> `reconcile.json` | section 6 |")
w("| Wall suction needed against available; CW lift variants; nozzle-like reference | `extra.py` -> `extra.json` | sections 4.2, 5, 7 |")
w("")
w("All scripts run single-threaded in 5 to 25 s.")
w("")
w("## 3. Signs, directions, units: no error found")
w("")
w("**Direction, re-derived.** `sections.json` says: +u = r x theta is counter-clockwise seen from +Z, and the clockwise")
w("edge of every section is its low-z edge. The blade surface therefore rises with theta: a right-handed helicoid.")
w("A right-handed screw turned counter-clockwise (seen from the side its axis points to) advances along +Z. So:")
w("")
w("| | CCW seen from +Z | CW seen from +Z |")
w("|---|---|---|")
w("| blade velocity | +u | -u |")
w("| leading edge | high-z (counter-clockwise) edge | low-z, hooked edge |")
w("| face that pushes | -Z face, normal (+sin beta, -cos beta) | +Z face |")
w("| air moves toward | -Z | +Z |")
w("| thrust on the rotor | +Z | -Z |")
w("| camber bulge (+Z) is on | the suction side: positive camber, maximum 70 % of chord behind the leading edge | the pressure side: negative camber, leading edge hooked 25-35 deg away from the inflow |")
w("")
w("This is what the geometry audit, estimate A and estimate B state. Numerical confirmation with my own cascade code")
w("in the physical (u, z) plane: zero-lift (no-load) flow **%.0f CFM CCW and %.0f CFM CW** (audit 430 / 254, B 431 / 253," % (
    rc["sections"]["CCW"]["noload_cfm"], rc["sections"]["CW"]["noload_cfm"]))
w("A 432 / 253), flat blades %.0f CFM (audit 274). A wrong leading edge or camber sign would swap or change these." % rc["noload_flat_cfm"])
w("My lift slope, zero-lift angle and shock-free angle agree with A's cascade values to 0.02 at every radius compared")
w("(for example r = 77 mm, CCW: K 1.052, alpha0 -12.5 deg; A at r = 78.6 mm: 1.057, -12.8 deg).")
w("")
w("**Units and areas, recomputed.** omega = 130.90 rad/s; tip speed 13.80 m/s; bladed annulus 0.02988 m2; opening")
w("0.04104 m2 (0.03602 m2 less the hub); disc 0.03490 m2; n D^3 = 0.19515 m3/s = 413.5 CFM; A: 0.0923 m3/s x 2118.88 =")
w("195.6 CFM, Q / (n D^3) = 0.473; B: 0.1039 m3/s = 220.2 CFM, 0.532. Thrust-rating side notes: sqrt(2 x 0.0349 x 0.65 /")
w("1.2) = 0.194 m3/s = 412 CFM (A) and 0.71 N -> 431 CFM (B). All as reported. Both estimates count the flow through")
w("the bladed annulus only and assign none to the hub or to the 8.9 mm gap, and both say so.")
w("")
w("**Closure parameters are the same thing.** A's sigma_d (far-jet area / stream-tube area at the rotor) and B's K_tot")
w("(rotor static pressure rise in dynamic heads at the rotor) are related by K_tot = 1 / sigma_d^2 (+ inlet loss):")
w("")
w("| | sigma_d | K_tot | wall share of jet momentum |")
w("|---|---|---|---|")
w("| duct-like (A's closure A) | 1.00 | 1.0 | 50 % |")
w("| B's duct-like (with 0.5 heads inlet loss) | 0.82 equivalent | 1.5 | 25 % |")
w("| A's best for ring | 0.65 | 2.37 | 23 % |")
w("| disc filling a sharp-edged hole (Kirchhoff) | 0.611 | 2.68 | 18 % |")
w("| B's best for ring | 0.577 | 3.0 | 13 % |")
w("| reviewer, from the momentum balance | 0.52-0.56 | 3.2-3.7 | 5-11 % |")
w("| open propeller | 0.50 | 4.0 | 0 |")
w("")
w("## 4. The momentum and energy balance")
w("")
w("### 4.1 Energy equation: correct in both")
w("")
w("Air from rest at p0, p1 = p0 - rho v^2 / 2 ahead of the rotor, Bernoulli behind it to a jet at ambient pressure:")
w("rotor static rise = rho v^2 / (2 sigma_d^2) - rho S. I re-derived the swirl term for a stream tube that contracts by")
w("sigma_d with its angular momentum conserved, S = I / sigma_d - (v_theta^2 / 2)(1 / sigma_d - 1), I = integral of")
w("v_theta^2 / r from r to the tip; it is the expression in A's code. A's swirl and axial strip equations, the closed")
w("form for W and the Prandtl factor are correct; B's passage momentum relations (exit swirl, static rise, Euler work,")
w("power = blade force x blade speed) are correct, signs included.")
w("")
w("### 4.2 Which sigma_d: the axial momentum balance decides, and neither estimate applies it fully")
w("")
w("Jet momentum = blade thrust + suction on the upstream wall face (+ hub forces, small). For a uniform stream this is")
w("1 / sigma_d - 1 / (2 sigma_d^2) = f, with f = F_wall / (rho Q v). f = 0 gives the open propeller, f = 0.5 the bellmouth")
w("duct. The wall suction follows from the inflow along the wall, F_wall = c_w rho Q^2:")
w("")
w("| inflow pattern | c_w, 1/m2 | f on the bladed annulus |")
w("|---|---|---|")
w("| point sink in the half-space, wall from r = 114.3 mm | %.2f | %.3f |" % (rc["c_w"]["point_sink"], rc["c_w"]["point_sink"] * 0.02988))
w("| uniform sink over the bladed annulus (my integral; B has 5.59) | %.2f | %.3f |" % (rc["c_w"]["uniform_sink_over_blades"], rc["c_w"]["uniform_sink_over_blades"] * 0.02988))
w("| sharp-edged orifice filled by a uniformly loaded disc (Kirchhoff, Cc 0.611): the largest a flat wall can give | %.2f | %.3f |" % (
    rc["c_w"]["sharp_orifice_filled"], rc["c_w"]["sharp_orifice_filled"] * 0.02988))
w("")
w("Wall suction each closure needs against what the wall can give (my model, CCW, swirl terms on):")
w("")
w("| sigma_d | K_tot | Q, CFM | blade thrust, N | wall suction needed, N | flat wall can give, N |")
w("|---|---|---|---|---|---|")
for sd in ("1.000", "0.816", "0.650", "0.577", "0.541", "0.500"):
    x = ex["wallneed|" + sd]
    w("| %s | %.2f | %.0f | %.3f | **%.3f** | %.3f - %.3f |" % (sd, x["K"], x["cfm"], x["T"], x["need_N"], x["avail_lo_N"], x["avail_hi_N"]))
w("")
w("- The balance closes for K_tot between 3.2 (Kirchhoff limit) and 3.7 (point sink). With the non-uniform velocity")
w("  profile of the rotor (momentum factor 1.17) the uniform-sink value gives sigma_d = %.3f, K_tot = %.2f." % (
    rc["consistent"]["CCW|uniform_sink_over_blades|full"]["sigma_d"], rc["consistent"]["CCW|uniform_sink_over_blades|full"]["K_tot"]))
w("- **Estimate A, sigma_d = 0.65:** needs 0.15 to 0.18 N; available 0.04 to 0.09 N. A's own text states that the")
w("  momentum balance gives sigma_d = 0.52 to 0.59 and then moves to 0.65 by judgement, toward a \"sealed\" limit of")
w("  0.84. That limit divides the orifice jet of the whole bore by the bladed annulus and would need 40 % of the jet")
w("  momentum as wall suction. It is not a physical limit.")
w("- **Estimate B, K_tot = 3.0:** needs 0.10 N; available at most 0.08 N. Slightly generous; B's balance assumes a")
w("  uniform velocity over the annulus. With the real profile K_tot is 3.2 to 3.4. Effect on flow: -1.5 to -3 %.")
w("- **Duct-like, K_tot 1.0:** needs 0.35 N, about three times the largest available value. A short sharp-edged ring")
w("  has no forward-facing surface, and its cylindrical wall carries no axial force whatever the flow inside does.")
w("  This is the known behaviour of shrouded propellers: the static benefit of a duct is lip suction, and it is lost")
w("  when the lip is sharp. The duct-like closure is an upper bound for this geometry, as both authors say.")
w("- **Duct-like with a sharp-inlet loss, K_tot 1.5 (B's definition: parallel jet, 0.5 heads lost):** the same strip")
w("  solution then needs %.2f N against at most %.2f N. The shortfall is moderate, so momentum alone does not rule it" % (
    ex["wallneed|0.816"]["need_parallel_with_inlet_loss_N"], ex["wallneed|0.816"]["avail_hi_N"]))
w("  out. What rules it out is that the separated stream would have to re-attach and mix inside the ring, as in a")
w("  short-tube orifice. That takes a bore of 0.5 to 1 diameter; this ring is 0.2 diameters long, ends 6 to 29 mm")
w("  behind the blades, and its 8.9 mm gap is open to the room on the downstream side. I keep 229 to 254 CFM (CCW)")
w("  as the upper edge of what cannot be excluded.")
w("- Position of the wall along the 45 mm ring is not given. If the ring stands proud of the wall on the inlet side")
w("  the suction falls toward the point-sink value or below, and the ring case approaches the open rotor.")
w("")
w("### 4.3 Swirl-pressure terms: A drops them where they matter, B keeps a partial form")
w("")
w("The swirl behind this rotor is large: 0.8 to 1.0 times the axial velocity for CCW, 1.3 to 1.8 times for CW.")
w("")
w("- I checked the global balance: with the full S above, the swirl contributions to blade thrust and to jet momentum")
w("  cancel for every sigma_d except for a hub-core term. Keeping S is therefore consistent with the momentum balance")
w("  that fixes sigma_d. Dropping it is the small-swirl approximation of propeller theory, which does not hold here.")
w("- **A** keeps S for the duct-like closure and drops it for contracting jets and for the open rotor. Rerun with S on")
w("  (A's own switch): ring CCW %.0f -> %.0f CFM at sigma_d 0.65, open CCW %.0f -> %.0f CFM. A's baselines for contracting" % (
    th["A"]["ring_CCW_sd0.650_sw0"]["cfm"], th["A"]["ring_CCW_sd0.650_sw1"]["cfm"], th["A"]["ring_CCW_sd0.500_sw0"]["cfm"], th["A"]["ring_CCW_sd0.500_sw1"]["cfm"]))
w("  jets are 7 to 12 % low. Without S the inner quarter of A's blade is stalled (alpha 10 to 17 deg); with S the hub")
w("  strips run at 2 to 3 deg in my model. A's statement that the inboard sections are stalled is a consequence of this choice.")
w("- **B** uses the radial-equilibrium deficit at the rotor exit (S = I) and neglects the growth of swirl in the")
w("  contracting jet. For CCW I get the same flow with either form (%.0f against %.0f CFM at K_tot 3.0), so B's estimate" % (
    R("CCW|reviewer, K_tot 3.0, Glauert tip, full swirl terms")["cfm"], R("CCW|reviewer, K_tot 3.0, Glauert tip, SRE swirl term")["cfm"]))
w("  of 2 to 3 % for the neglected part holds.")
w("- **CW breaks the model.** With the full S neither A's solver nor mine finds an operating point for sigma_d below")
w("  about 0.8 (A: 54 to 58 of 60 strips idle). The swirl energy exceeds the axial energy, and a uniform contraction")
w("  with conserved angular momentum would ask the blade for more than it can give. That is a failure of the uniform")
w("  contraction assumption, not zero flow: such a jet does not contract, it spreads. B's partial form has a solution")
w("  and takes a large credit (+21 % ring, +31 % open), part of it for swirl made by losses: tripling B's profile drag")
w("  raises its CW flow by 1 %. The CW results therefore span a factor of 1.5 on the swirl treatment alone")
w("  (ring, K_tot 3.0: %.0f / %.0f CFM without, %.0f / %.0f CFM with credit, reviewer / B)." % (
    R("CW|reviewer, K_tot 3.0, Glauert tip, no swirl terms")["cfm"], R("CW|B at K_tot 3.0, own tip (F^2), no SRE")["cfm"],
    R("CW|reviewer, K_tot 3.0, Glauert tip, SRE swirl term")["cfm"], R("CW|B as delivered (K_tot 3.0, F^2, SRE, k_c 0.75)")["cfm"]))
w("")
w("### 4.4 Tip factor: B squares it")
w("")
w("A uses the classical form: blade thrust per unit annulus area = F x K_tot x q at the blade, flow = F x v at the blade.")
w("B evaluates the blade force at the blade-local velocity but closes the energy equation with the mean velocity,")
w("which makes the required blade force F^2 x K_tot x q. Along a streamline through the blade passage Bernoulli needs")
w("the local velocity, so B's form is not energy-consistent. Patched to the classical form, B gives %.0f instead of" % R("CCW|B at K_tot 3.0, Glauert tip, SRE")["cfm"])
w("%.0f CFM (ring CCW) and %.0f instead of %.0f CFM (CW). Small, but systematic." % (
    R("CCW|B as delivered (K_tot 3.0, F^2, SRE, k_c 0.75)")["cfm"], R("CW|B at K_tot 3.0, Glauert tip, SRE")["cfm"], R("CW|B as delivered (K_tot 3.0, F^2, SRE, k_c 0.75)")["cfm"]))
w("")
w("Both use the full Prandtl factor (free tip). With the tip 16 mm (CCW) or 27 mm (CW) behind a sharp inlet edge the")
w("layer that separates from that edge would lie at about r = 104 to 107 mm at the rotor plane (shape of an orifice")
w("jet, my estimate), and the gap is open to the room behind the rotor, where the pressure is higher than in front")
w("of the blades. Air can therefore return through the gap and around the tips as on a free propeller. A free tip is")
w("the right picture. Removing the factor adds 9 to 13 % in all three models; that is the size of the doubt about")
w("the tip and gap flow.")
w("")
w("## 5. Own independent calculation (`review_calc.py`)")
w("")
w("Built from `sections.json` only: 36 strips; my own periodic lumped-vortex cascade in the physical plane (checks:")
w("isolated plate slope 1.0000 x 2 pi, Weinig flat-plate cascades to four decimals, 5 % arc -5.63 deg CCW and +5.63 deg")
w("when run backwards); a deliberately simple section model (lift slope x 0.90, 65 % of the inviscid zero-lift shift,")
w("lift cap 0.75 + 4.5 x equivalent camber for CCW and 0.55 for CW, half of the leading-edge suction lost for CCW and")
w("all of it for CW); classical tip factor; full swirl terms; sigma_d from the momentum balance of section 4.2.")
w("")
w("| closure (ring unless noted) | sigma_d | K_tot | CCW CFM | CCW blade thrust, N | CCW shaft, W | CW CFM (swirl credit as B) | CW thrust, N | CW shaft, W |")
w("|---|---|---|---|---|---|---|---|---|")
for nm, lab in (("point_sink", "wall suction of a point sink"), ("uniform_sink_over_blades", "wall suction of a uniform sink over the blades (reference)"),
                ("sharp_orifice_filled", "wall suction of a filled sharp-edged orifice"), ("open (no wall)", "case open: no wall")):
    a_, b_ = rc["consistent"]["CCW|%s|full" % nm], rc["consistent"]["CW|%s|sre" % nm]
    w("| %s | %.3f | %.2f | **%.0f** | %.3f | %.2f | %.0f | %.3f | %.2f |" % (lab, a_["sigma_d"], a_["K_tot"], a_["cfm"], a_["T"], a_["P"], b_["cfm"], b_["T"], b_["P"]))
w("")
w("Sensitivity of my model at K_tot 3.0 (ring): camber effectiveness 0.50 / 0.80: %+.1f / %+.1f %% (CCW); lift slope" % (
    rc["sens"]["CCW|kc 0.50"]["pct"], rc["sens"]["CCW|kc 0.80"]["pct"]))
w("0.80 / 1.00: %+.1f / %+.1f %%; lift caps -0.2 / +0.2: %+.1f / %+.1f %% (CCW), %+.1f / %+.1f %% (CW); drag x 0.5 / x 2:" % (
    rc["sens"]["CCW|ka 0.80"]["pct"], rc["sens"]["CCW|ka 1.00"]["pct"], rc["sens"]["CCW|clmax -0.2"]["pct"], rc["sens"]["CCW|clmax +0.2"]["pct"],
    rc["sens"]["CW|clmax -0.2"]["pct"], rc["sens"]["CW|clmax +0.2"]["pct"]))
w("%+.1f / %+.1f %% (CCW); camber -15 / +15 %%: %+.1f / %+.1f %%; pitch -1 / +1 deg: %+.1f / %+.1f %%; no cascade" % (
    rc["sens"]["CCW|drag x0.5"]["pct"], rc["sens"]["CCW|drag x2"]["pct"], rc["sens"]["CCW|camber -15 %"]["pct"], rc["sens"]["CCW|camber +15 %"]["pct"],
    rc["sens"]["CCW|pitch -1 deg"]["pct"], rc["sens"]["CCW|pitch +1 deg"]["pct"]))
w("interference: +0.4 %; 18 or 72 strips: within 0.2 %. The section model moves the CCW flow by a few per cent")
w("only, as both authors found: the fan curve is steep and the closure sets the operating point.")
w("")
w("Operating state, ring CCW at K_tot 3.0: chord angle of attack +2 deg inboard falling to -3 deg at the tip, 4 to 5 deg")
w("above shock-free entry, lift coefficient 0.6 to 0.95 between r = 52 and 90 mm against a cap of 1.0 to 1.3. The")
w("sections are attached, at 60 to 75 % of their assumed maximum lift at free delivery (A: 50 to 60 % of its limit,")
w("B: up to 87 % of its cap); under the open-propeller closure my mid-span reaches 1.0 to 1.14. Added resistance")
w("(grilles) pushes the blade toward stall. CW: lift at its cap over most of the span, lift-to-drag ratio below 2.")
w("")
w("## 6. A, B and the reviewer at identical settings")
w("")
w("Ring, classical tip factor unless noted. First number without, second with swirl-pressure terms (reviewer: none /")
w("full / radial-equilibrium form). `*` = strips without an operating point.")
w("")
w("| closure | K_tot | CCW A | CCW reviewer | CCW B (own tip) | CCW B (classical tip) | CW A | CW reviewer | CW B (own tip) |")
w("|---|---|---|---|---|---|---|---|---|")
for key, lab, K in NAMES:
    a_, b_ = cl("CCW", key), cl("CW", key)
    st = lambda x: "*" if x.get("idle") else ""
    w("| %s | %.1f | %.0f / %.0f | %.0f / %.0f / %.0f | %.0f / %.0f | %.0f | %.0f / %.0f%s | %.0f / %.0f%s / %.0f | %.0f / %.0f |" % (
        lab, K, a_["A_noswirl"]["cfm"], a_["A_swirl"]["cfm"], a_["rev_noswirl"]["cfm"], a_["rev_full"]["cfm"], a_["rev_sre"]["cfm"],
        a_["B_nosre"]["cfm"], a_["B_sre"]["cfm"], a_["B_sre_glauert"]["cfm"],
        b_["A_noswirl"]["cfm"], b_["A_swirl"]["cfm"], st(b_["A_swirl"]), b_["rev_noswirl"]["cfm"], b_["rev_full"]["cfm"], st(b_["rev_full"]),
        b_["rev_sre"]["cfm"], b_["B_nosre"]["cfm"], b_["B_sre"]["cfm"]))
w("")
w("Where the gap between A (196) and B (220) for ring CCW comes from, step by step:")
w("")
w("| step | CFM |")
w("|---|---|")
for lab in ("A as delivered (sigma_d 0.65, no swirl terms)", "A at K_tot 3.0, no swirl terms", "A at K_tot 3.0, swirl terms on",
            "A at K_tot 3.0, swirl on, camber effectiveness 0.75", "reviewer, K_tot 3.0, Glauert tip, full swirl terms",
            "B at K_tot 3.0, Glauert tip, SRE, k_c 0.65", "B at K_tot 3.0, Glauert tip, SRE", "B as delivered (K_tot 3.0, F^2, SRE, k_c 0.75)"):
    w("| %s | %.1f |" % (lab.replace("SRE", "radial-equilibrium swirl term").replace("Glauert", "classical"), R("CCW|" + lab)["cfm"]))
w("")
w("With closure, swirl terms and tip treatment aligned the three models give 199 / 205 / 216 CFM at K_tot 3.0 and")
w("193 / 198 / 209 CFM at K_tot 3.4. The remaining spread is the section model. That agreement is between three")
w("strip models with the same structure; it says nothing about what they share (section 9).")
w("")
w("## 7. Section-lift model")
w("")
w("- **Zero-lift angle from the camber line, cascade correction:** verified three ways (A, B, mine) and against the")
w("  audit. Correct. The interference factor is 1.00 to 1.17 (CCW) and 0.92 to 1.37 (CW); switching it off changes the")
w("  flow by less than 1.5 %.")
w("- **Viscous knock-down of the camber:** A 0.58 (fitted to circular-arc plates at Re 4e4 to 6e4; I checked the fit")
w("  arithmetic against the tabulated points, not the sources), B 0.75 (judgement). A plain flap deflected 25 to 35 deg")
w("  keeps roughly 55 to 65 % of its linear effect (textbook flap-effectiveness curves, quoted from memory), so A's")
w("  value is the better supported; the difference is 3 % of flow.")
w("- **Drag:** A's attached drag matches the plate data it quotes (half of the leading-edge suction lost). B removes")
w("  all leading-edge suction, which over-states the incidence loss for CCW, and quotes a Lieblein polynomial from")
w("  memory. Neither matters for flow (below 2 %); B's shaft power is 0.3 to 0.5 W higher because of it.")
w("- **Stall, CCW:** no section is beyond its lift limit at the ring operating point once the swirl terms are kept.")
w("  Diffusion factors of 0.42 to 0.47 at mid-span (B) are high for Re 3e4; the margin is thin.")
w("- **CW, against the camber:** A switches to a lift plateau of 0.35 with extra drag, based on one data point of a")
w("  10 %% arc at -2.4 deg; with that switch off A gives %.0f instead of %.0f CFM. B caps the lift at 0.8 and removes the" % (
    th["A"]["ring_CW_no collapse (h_full huge)"]["cfm"], th["A"]["ring_CW_base"]["cfm"]))
w("  edge suction; with a cap of 0.5 / 0.35 B gives %.0f / %.0f CFM instead of 169. Neither has data for this shape." % (
    th["B"]["K3_CW_cl_max CW 0.5"]["cfm"], th["B"]["K3_CW_cl_max CW 0.35"]["cfm"]))
w("  One physical point that neither weighs: chord / radius is 0.5 to 0.9 on this blade, and on rotating blades of")
w("  that proportion separated sections keep much more lift than in two dimensions (rotational stall delay). That")
w("  argues against a plateau as low as 0.35. In my model the CW flow without swirl credit is %.0f / %.0f / %.0f CFM for" % (
    ex["CW|CW lift cap 0.35 (A-like plateau)|K3.0|none"]["cfm"], ex["CW|base|K3.0|none"]["cfm"], ex["CW|CW lift cap 0.80 (B-like, stall delay)|K3.0|none"]["cfm"]))
w("  a cap of 0.35 / 0.55 / 0.80, and %.0f / %.0f / %.0f CFM with it." % (
    ex["CW|CW lift cap 0.35 (A-like plateau)|K3.0|sre"]["cfm"], ex["CW|base|K3.0|sre"]["cfm"], ex["CW|CW lift cap 0.80 (B-like, stall delay)|K3.0|sre"]["cfm"]))
w("")
w("## 8. Hard bounds and outside benchmarks")
w("")
w("| check | value | verdict |")
w("|---|---|---|")
w("| inviscid no-load flow, CCW / CW (audit 430 / 254 CFM) | mine %.0f / %.0f | every result of A, B and this review is below it |" % (
    rc["sections"]["CCW"]["noload_cfm"], rc["sections"]["CW"]["noload_cfm"]))
w("| A's duct-like CW value 206 CFM against the CW no-load flow 254 CFM | 81 % | allowed, but only with a lightly loaded blade; consistent |")
w("| catalogue fans in nozzles, Q / (n D^3) 0.54 to 0.79 (benchmark research) | this wheel in a nozzle-like closure without tip loss: A 0.67, mine %.2f, B 0.72 to 0.82 | the blade-force models are in the catalogue range, B at its upper edge |" % ex["nozzle|CCW"]["FN"])
w("| ring, corrected best, CCW | Q / (n D^3) = 0.48, flow coefficient 0.23 | below every nozzle-mounted catalogue fan, as it must be for a sharp-edged hole with a free tip |")
w("| benchmark agent's expectation for the ring: 0 to 15 % below the nozzle value (245 CFM) | not supported | the momentum balance puts the ring 25 to 30 % below the nozzle value; the 0 to 15 % was labelled a judgement |")
w("| shaft power 3 to 4 W per impeller against 32 W electrical per motor | 10 to 12 % | plausible for a small shaded-pole motor; no constraint |")
w("")
w("## 9. Errors and weaknesses found")
w("")
w("| # | estimate | finding | severity | effect on the result |")
w("|---|---|---|---|---|")
ERR = [
    ("A", "Ring closure sigma_d = 0.65 does not satisfy the axial momentum balance A itself sets up (needs 0.15-0.18 N of wall suction, a flat wall gives 0.04-0.09 N; A's own balance says 0.52-0.59).", "major", "ring flow 7 to 12 % too high from this alone (against K_tot 3.0 to 3.4, swirl terms off in both)"),
    ("A", "Swirl-pressure terms kept for the duct-like closure but dropped for contracting jets and for the open rotor, although the swirl is 0.8-1.0 x the axial velocity.", "major", "ring CCW -7 %, open CCW -12 %; makes the inner quarter of the blade look stalled. Cancels the first item for ring CCW (196 against corrected 200), not for open CCW (165 against 187)"),
    ("A", "Upper closure bound sigma_d = 0.84 mixes two areas (orifice jet of the whole bore over the bladed annulus) and needs 40 % of the jet momentum as wall suction.", "minor", "upper edge of A's band too high (237 CFM)"),
    ("A", "Against-camber lift plateau 0.35 rests on one data point and ignores rotational stall delay (chord / radius 0.5-0.9).", "moderate", "CW probably 10-20 % low (139 -> 155-169 CFM with the switch relaxed)"),
    ("A", "\"No operating point\" for CW with swirl terms is reported as the limit of the method; it is the uniform-contraction assumption that fails.", "moderate", "A's CW values carry no swirl credit: low end"),
    ("B", "Tip factor enters the axial balance squared (energy closure on the mean velocity, blade force on the local one).", "moderate", "+2 % ring CCW, +0.5 % CW"),
    ("B", "K_tot = 3.0 needs slightly more wall suction (0.10-0.11 N) than a flat wall can give at that flow (0.08-0.09 N at most); the balance was made for a uniform velocity profile.", "minor", "+1.5 to +3 % flow"),
    ("B", "Swirl term is the rotor-exit radial-equilibrium deficit only. Harmless for CCW (<1 %). For CW it supplies 21-31 % of the flow, partly from swirl made by losses (more drag -> more flow).", "moderate for CW", "CW at the high end"),
    ("B", "Camber effectiveness 0.75, lift caps 1.1 / 0.8 and the drag polynomial are unsourced.", "minor", "+2 % CCW from 0.75 against 0.65; shaft power +0.3-0.5 W"),
    ("A and B", "Thrust-rating side note: both add a wall suction of 0.11-0.15 N to get 0.65-0.71 N per impeller and 825-863 CFM for the pair. A flat wall gives 0.03-0.08 N.", "minor", "with 0.63-0.69 N the old formula gives 405-425 CFM per impeller, 810-850 for the pair: still in the neighbourhood of 870, but B's \"within 1 %\" is a coincidence"),
    ("A and B", "\"Thrust on the rotor\" is the blade force only; pressure forces on the hub faces are not included.", "minor", "a few hundredths of a newton either way; matters when comparing with a CFD force on the whole rotor"),
    ("A and B", "Signs, leading edge, camber sign, air direction, rpm, areas, CFM conversion.", "none", "no error found"),
]
for i, (who, what, sev, eff) in enumerate(ERR, 1):
    w("| %d | %s | %s | %s | %s |" % (i, who, what, sev, eff))
w("")
w("## 10. How the corrected values were set")
w("")
w("- **Ring CCW, best 200 CFM.** Three models at the momentum-consistent closure with swirl terms: 193 / 198 / 209")
w("  (K_tot 3.4) and 199 / 205 / 216 (K_tot 3.0); median about 202; I take three quarters of the swirl credit because")
w("  the hub wake and the decay of swirl limit it. Low 170: no swirl credit (-7 %), point-sink wall suction or a")
w("  proud ring (-5 %), back-flow through the gap (-6 %), section model (-4 %), model spread (-5 %), hub separation")
w("  (-3 %), root-sum-square -13 %, widened slightly. High 240: tip relief or forward gap flow (+10 %), Kirchhoff-limit")
w("  closure or better (+8 %), section model (+4 %), model spread (+5 %), root-sum-square +14 %, widened to 240 to")
w("  admit that the swirling jet may spread instead of contracting, which no strip model can settle.")
w("- **Open CCW, best 187 CFM.** A with swirl terms 185, mine 189, B with the classical tip factor 200; without swirl")
w("  terms 165 / 172 / 182.")
w("- **Ring CW, best 148 CFM; open CW, best 130 CFM.** Midway between no swirl credit and full credit, lift between")
w("  A's plateau and B's cap. Bands 100-190 and 85-165: these are brackets, not error bars.")
w("- Shaft power and blade thrust are the middle of the three models at the chosen closure (ring CCW: A 3.5 W /")
w("  0.55 N, mine 3.7 W / 0.60-0.63 N, B 3.9-4.1 W / 0.61-0.65 N).")
w("- 1250 rpm is taken as given. Flow scales with speed (+/-5 % in rpm is +/-5 % in flow and +/-15 % in power).")
w("")
w("## 11. Doubts that remain")
w("")
w("1. **Jet shape.** Everything rests on a uniformly contracting, loss-free jet. The swirl number is about 0.5 (CCW)")
w("   and about 1 (CW), with a bluff hub of 38 % of the diameter. A CCW jet may contract less than assumed; a CW jet")
w("   almost certainly spreads, with a recirculation zone behind the hub. Only a flow computation or a traverse one")
w("   diameter downstream can decide. If the jet does not contract at all the ring flow is 235 to 270 CFM (CCW), but")
w("   then the axial momentum has to come from somewhere, and I found no surface that supplies it.")
w("2. **Wall position along the ring** is not specified. Flush with the inlet edge: as computed. Ring proud of the")
w("   wall: toward the open-rotor value (-5 %), and possibly different for the two flow directions.")
w("3. **Tip gap.** Net flow through the 8.9 mm gap at free delivery is not computed by any of the three models.")
w("   Allowance -6 / +10 %.")
w("4. **CW section behaviour.** No data for a plate with a 30 % hook leading at 30 to 40 deg incidence, rotating, at")
w("   Re 2e4 to 5e4. Rotational stall delay could lift it above every value used here.")
w("5. **Swirl credit near the hub.** Full credit assumes the low pressure behind the hub is available to the inner")
w("   stream tubes; hub separation (closed face upstream in CCW) and the motor behind it are not modelled.")
w("6. **The three models share their structure** (cylindrical strips, Prandtl factor, no radial flow, the same")
w("   sections). Their agreement is not independent confirmation of that structure.")
w("7. **Plate polars** behind A's section model were read from figures by A's first session; I checked the model")
w("   against the tabulated points, not against the sources.")
w("8. **Camber sign and handedness** of the real part rest on the photo reconstruction (audit, section 4). If the part")
w("   were the mirror image the labels CCW and CW would swap; the magnitudes would stand.")
w("9. **1250 rpm** is a sibling listing, not a measurement.")
w("10. The product's grilles, 72 mm centre cap, motor, neighbouring impeller and real bore are outside this review.")
w("    With the blade at 60 to 85 % of its assumed maximum lift already at free delivery, they will cost flow.")
w("")
w("## 12. Files")
w("")
w("| file | content |")
w("|---|---|")
w("| `report.md` | this report (written by `make_report.py`) |")
w("| `review_calc.py`, `review_calc.json` | independent strip calculation, closure scan, momentum-consistent closure, sensitivities |")
w("| `run_theirs.py`, `theirs.json` | reruns and perturbations of A and B (read-only import) |")
w("| `reconcile.py`, `reconcile.json` | A, B and the reviewer at identical settings; B with the classical tip factor |")
w("| `extra.py`, `extra.json` | wall suction needed against available, CW lift variants, nozzle-like reference |")
w("| `corrected.json` | corrected low / best / high per case and direction, and the ring case under both closures |")
w("| `PROGRESS.md` | work log and decisions |")
open(os.path.join(HERE, "report.md"), "w").write("\n".join(out) + "\n")
print("report.md written, %d lines" % len(out))
