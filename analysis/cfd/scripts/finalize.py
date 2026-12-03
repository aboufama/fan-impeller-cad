#!/usr/bin/env python3
"""results_raw.json (scripts/collect.py) -> results.json (numbers + interpretation) and the result tables of README.md."""
import json, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CFD = os.path.abspath(os.path.join(HERE, ".."))
raw = json.load(open(f"{CFD}/results_raw.json"))
R, M, DG = raw["runs"], raw["meshes"], raw.get("diagnosis", {})
RHO = 1.20
sys.path.insert(0, HERE)
from variants import VARIANTS, R_HUB
CFM = 2118.88
PUBLISHED_CFM_UNIT = 870.0
REVIEW = os.path.abspath(f"{CFD}/../review_cfd")          # independent review of the baseline runs (read only, optional)
for n_, m_ in M.items():        # the 3 mm tip gap of the duct is refined to level 6 (make_case.py, refGap6), all others to level 5
    if n_.split("_")[1] == "duct":
        m_["tip_gap_cell_mm"] = round(m_["background_cell_m"] / 2 ** 6 * 1e3, 3)


def row(n):
    # The values are kept with two or three decimals more than any table or sentence prints, so that a print with fewer
    # decimals is a single rounding of the value of summary.json.  (With Q at 5 decimals the bare rotor, 0.0849505 m3/s,
    # was stored as 0.08495 and printed as 0.0849; a band of 0.446 % was stored as 0.45 and printed as 0.5.)
    s = R[n]
    return {"name": n, "case": s["case"], "model": s.get("model", "kOmegaSST"), "case_dir": s["case_dir"],
            "finished": s.get("finished", True), "limit_cycle": s.get("limit_cycle"),
            "torque_Nm_": round(s["torque_Nm"], 7), "thrust_N": round(s["thrust_N"], 6),
            "mesh": s["mesh"], "cells": M.get(s["mesh"], {}).get("cells"),
            "direction": s["direction"], "back_pressure_Pa": s.get("back_pressure_Pa") or 0.0,
            # cfm from the unrounded Q: 175.48 -> 175.5 would be printed as 176
            "Q_m3s": round(s["Q_m3s"], 7), "cfm": round(s["Q_m3s"] * CFM, 4), "air_moves_toward": s["air_moves_toward"],
            "shaft_power_W": round(s["shaft_power_W"], 5), "torque_Nm": round(s["torque_Nm"], 7),
            "thrust_Fz_on_rotor_N": round(s["thrust_Fz_on_rotor_N"], 6),
            "iterations": s["iterations"], "Q_variation_last_iters_percent": round(s["Q_variation_last_iters_percent"], 4),
            "Q_drift_percent": round(s["Q_drift_between_halves_percent"], 4), "converged": s["converged"],
            "mass_balance_defect_percent": round(s["mass_balance_defect_percent"], 3),
            "yPlus_blades_avg": round(s["yPlus"].get("rotorBlades", {}).get("average", float("nan")), 1),
            "yPlus_blades_max": round(s["yPlus"].get("rotorBlades", {}).get("max", float("nan")), 1)}


unfinished = [n for n in R if not R[n].get("finished", True)]          # still running when collect.py ran: left out
rows = [row(n) for n in R if n not in unfinished]
base = lambda r: r["case"] == "ring" and r["model"] == "kOmegaSST"          # the baseline: sharp 9 in ring, k-omega SST
free = {d: {r["mesh"]: r for r in rows if base(r) and r["direction"] == d and r["back_pressure_Pa"] == 0}
        for d in ("CCW", "CW")}
curve = {d: sorted([r for r in rows if base(r) and r["direction"] == d and r["mesh"] == "mesh_h077"],
                   key=lambda r: r["back_pressure_Pa"]) for d in ("CCW", "CW")}
sens = {}
for d in ("CCW", "CW"):
    q = [free[d][m]["Q_m3s"] for m in ("mesh_h102", "mesh_h077", "mesh_h060") if m in free[d]]
    pw = [free[d][m]["shaft_power_W"] for m in ("mesh_h102", "mesh_h077", "mesh_h060") if m in free[d]]
    sens[d] = {"Q_m3s_coarse_medium_fine": q, "shaft_power_W_coarse_medium_fine": pw,
               "Q_spread_percent_of_mean": round(100 * (max(q) - min(q)) / np.mean(q), 4) if q else None,
               "power_spread_percent_of_mean": round(100 * (max(pw) - min(pw)) / np.mean(pw), 4) if pw else None}
slopes = {}
for d in ("CCW", "CW"):
    c = curve[d]
    if len(c) >= 2:
        slopes[d] = [{"from_Pa": c[i]["back_pressure_Pa"], "to_Pa": c[i + 1]["back_pressure_Pa"],
                      "dQ_dp_m3s_per_Pa": round((c[i + 1]["Q_m3s"] - c[i]["Q_m3s"]) / (c[i + 1]["back_pressure_Pa"] - c[i]["back_pressure_Pa"]), 6),
                      "dCFM_dp_per_Pa": round((c[i + 1]["cfm"] - c[i]["cfm"]) / (c[i + 1]["back_pressure_Pa"] - c[i]["back_pressure_Pa"]), 2)}
                     for i in range(len(c) - 1)]
# ---- housing variants (free delivery, k-omega SST), closure check, momentum diagnosis, grille effect ----
def ref_q(r):                     # the sharp-ring baseline on the same background mesh size and direction
    size = r["mesh"].split("_")[-1]
    b = free[r["direction"]].get("mesh_" + size)
    return b["Q_m3s"] if b else None


variants = []
for r in rows:
    if r["model"] != "kOmegaSST" or r["back_pressure_Pa"] != 0 or (r["case"] == "ring" and r["mesh"] != "mesh_h077"):
        continue
    dg = DG.get(r["name"], {})
    q0 = ref_q(r)
    v = VARIANTS.get(r["case"])
    variants.append({"variant": r["case"], "run": r["name"], "direction": r["direction"], "mesh": r["mesh"],
                     "opening_diameter_mm": round(2e3 * v["R"], 1) if v else None,
                     "opening_length_mm": round(1e3 * (v["z_hi"] - v["z_lo"]), 1) if v else None,
                     "lip_radius_mm": 1e3 * v["rf"] if v else None,
                     "tip_gap_mm": round(1e3 * (v["R"] - 0.1054), 1) if v else None,
                     "Q_m3s": r["Q_m3s"], "cfm": r["cfm"], "air_moves_toward": r["air_moves_toward"],
                     "Q_over_sharp_ring_same_mesh": round(r["Q_m3s"] / q0, 4) if q0 else None,
                     "shaft_power_W": r["shaft_power_W"], "rotor_thrust_N": r["thrust_N"],
                     "total_thrust_N": round(dg["F_total_N"], 6) if dg else None,
                     "rotor_share_of_total_thrust": round(dg["F_rotor_over_F_total"], 4) if dg and dg["F_rotor_over_F_total"] is not None else None,
                     "behaves_as": dg.get("behaves_as"), "converged": r["converged"], "iterations": r["iterations"],
                     "Q_variation_last_iters_percent": r["Q_variation_last_iters_percent"]})
order = {"ring": 0, "ringR": 1, "ring250": 2, "duct": 3, "open": 4}
variants.sort(key=lambda x: (order.get(x["variant"], 9), x["direction"]))

closure = []
for r in rows:
    if r["model"] == "kOmegaSST":
        continue
    b = R.get(r["name"].rsplit("_", 1)[0])
    closure.append({"run": r["name"], "model": r["model"], "direction": r["direction"], "started_from": r["name"].rsplit("_", 1)[0],
                    "Q_m3s": r["Q_m3s"], "Q_reference_kOmegaSST_m3s": round(b["Q_m3s"], 7) if b else None,
                    "Q_change_percent": round(100 * (r["Q_m3s"] / b["Q_m3s"] - 1), 1) if b else None,
                    "shaft_power_W": r["shaft_power_W"],
                    "power_change_percent": round(100 * (r["shaft_power_W"] / b["shaft_power_W"] - 1), 1) if b else None,
                    "thrust_N": r["thrust_N"], "thrust_change_percent": round(100 * (r["thrust_N"] / b["thrust_N"] - 1), 1) if b else None,
                    "iterations": r["iterations"], "Q_variation_last_iters_percent": r["Q_variation_last_iters_percent"],
                    "Q_drift_percent": r["Q_drift_percent"], "converged": r["converged"], "limit_cycle": r["limit_cycle"]})

# ---- independent review (analysis/review_cfd): corrected values of the sharp ring, run with a longer MRF zone ----
def load_review():
    """the numbers of analysis/review_cfd/result.json that README.md quotes; None if the review is not there"""
    if not os.path.exists(f"{REVIEW}/result.json"):
        return None
    rv = json.load(open(f"{REVIEW}/result.json"))
    pc = lambda a, b: round(100 * (a / b - 1), 1)

    def entry(c):
        e = {k: c.get(k) for k in ("Q_m3s_low", "Q_m3s_best", "Q_m3s_high", "air_moves_toward", "shaft_power_W", "thrust_N", "basis")}
        e.update({"cfm_low": round(c["Q_m3s_low"] * CFM), "cfm_best": round(c["cfm_best"]), "cfm_high": round(c["Q_m3s_high"] * CFM),
                  "low_percent_of_best": pc(c["Q_m3s_low"], c["Q_m3s_best"]), "high_percent_of_best": pc(c["Q_m3s_high"], c["Q_m3s_best"])})
        return e
    o = {"source": "analysis/review_cfd/result.json", "verdict": rv.get("verdict"), "sharp_ring_free_delivery": {}, "cw_flow_states": {}}
    for c in rv.get("corrected_results", []):
        if c["case"] == "ring":
            o["sharp_ring_free_delivery"][c["direction"]] = entry(c)
        elif "wall-attached" in c["case"]:
            o["cw_flow_states"]["wall_attached"] = entry(c)
        elif "free" in c["case"]:
            o["cw_flow_states"]["free_jet"] = entry(c)
    # the reviewer's runs with the MRF zone extended axially, against the baseline run on the same background cell size
    o["longer_mrf_zone"] = {}
    for d, name in (("CCW", "mrfz_ccw_h077"), ("CW", "mrfz_cw_h077")):
        f = f"{REVIEW}/runs/{name}/summary.json"
        b = R.get(name.replace("mrfz", "ring"))
        if os.path.exists(f) and b:
            s = json.load(open(f))
            o["longer_mrf_zone"][d] = {
                "run": f"analysis/review_cfd/runs/{name}", "compared_with": name.replace("mrfz", "ring"), "iterations": s["iterations"],
                "Q_m3s": round(s["Q_m3s"], 7), "cfm": round(s["Q_m3s"] * CFM, 4), "Q_baseline_m3s": round(b["Q_m3s"], 7),
                "Q_change_percent": pc(s["Q_m3s"], b["Q_m3s"]),
                "shaft_power_W": round(s["shaft_power_W"], 5), "power_change_percent": pc(s["shaft_power_W"], b["shaft_power_W"]),
                "thrust_N": round(s["thrust_N"], 6), "thrust_change_percent": pc(s["thrust_N"], b["thrust_N"]),
                "Q_variation_last_iters_percent": round(s["Q_variation_last_iters_percent"], 4),
                "Q_drift_percent": round(s["Q_drift_between_halves_percent"], 4), "converged": s["converged"]}
    # statements that exist only as text in the review: taken from the text, not retyped
    txt = " ".join(e.get("what", "") + " " + e.get("effect_on_result", "") for e in rv.get("errors_found", [])) + " " + rv.get("summary", "")
    grab = lambda pat: (re.search(pat, txt).groups() if re.search(pat, txt) else None)
    g = grab(r"CCW reaches ([0-9.]+) m/s; CW h077 reaches ([0-9.]+) m/s")
    o["max_velocity_in_saved_fields_ms"] = {"CCW": float(g[0]), "CW_mesh_h077": float(g[1])} if g else None
    g = grab(r"more likely (\d+)-(\d+) % too high than too low")
    o["ccw_flow_more_likely_too_high_by_percent"] = [int(g[0]), int(g[1])] if g else None
    g = grab(r"from z = (-?\d+)\.\.\.\+?(-?\d+) mm to (-?\d+)\.\.\.\+?(-?\d+) mm")
    o["mrf_zone_z_mm"] = {"baseline": [int(g[0]), int(g[1])], "review": [int(g[2]), int(g[3])]} if g else None
    g = grab(r"y\+ (\d+)-(\d+)")
    o["yplus_blades_all_meshes"] = [int(g[0]), int(g[1])] if g else None
    g = grab(r"matches every summary within ([0-9.]+) %")
    o["Q_recomputed_from_face_fluxes_within_percent"] = float(g[0]) if g else None
    g = grab(r"eddy-viscosity ratio of about ([0-9.]+)")
    o["median_eddy_viscosity_ratio_rotor_zone"] = float(g[0]) if g else None
    g = re.search(r"(-[0-9.]+) N on the cap disc", " ".join(c.get("basis", "") for c in rv.get("corrected_results", [])))
    o["force_on_cap_disc_in_ccw_rotor_thrust_N"] = float(g.group(1)) if g else None
    g = grab(r"50-iteration means are ([0-9.]+)-([0-9.]+) m3/s from iteration (\d+) to (\d+)")
    o["ring_cw_h060_50_iteration_means_m3s"] = {"min": float(g[0]), "max": float(g[1]), "from_iteration": int(g[2]), "to_iteration": int(g[3])} if g else None
    return o


review = load_review()

A_NET = np.pi * (VARIANTS["ring"]["R"] ** 2 - R_HUB ** 2)          # opening area minus hub area, 0.03602 m2


def operating_point(pts, K):
    """intersection of the fan curve (piecewise linear through pts = [(dp, Q), ...]) with dp = K rho/2 (Q/A)^2"""
    dp = np.array([p[0] for p in pts]); q = np.array([p[1] for p in pts])

    def Qf(x):                                       # linear extrapolation with the last segment beyond the last point
        if x <= dp[-1]:
            return float(np.interp(x, dp, q))
        return float(q[-1] + (q[-1] - q[-2]) / (dp[-1] - dp[-2]) * (x - dp[-1]))
    f = lambda x: x - K * 0.5 * RHO * (max(Qf(x), 0.0) / A_NET) ** 2
    lo, hi = 0.0, 3 * dp[-1] + 1.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
    x = 0.5 * (lo + hi)
    return {"K": K, "dp_Pa": round(x, 2), "Q_m3s": round(Qf(x), 4), "cfm": round(Qf(x) * CFM), "Q_over_free_delivery": round(Qf(x) / q[0], 3),
            "extrapolated_beyond_last_point": bool(x > dp[-1])}


grille = {"area_m2": round(float(A_NET), 5), "area_definition": "opening area (228.6 mm) minus hub area (80 mm)",
          "system_curve": "dp = K * 0.5 * rho * (Q / A)^2", "fan_curve": "piecewise linear through the CFD points of mesh_h077",
          "dynamic_pressure_at_free_delivery_Pa": {}, "operating_points": {}}
for d in ("CCW", "CW"):
    pts = [(r["back_pressure_Pa"], r["Q_m3s"]) for r in curve[d]]
    if len(pts) >= 2:
        grille["operating_points"][d] = [operating_point(pts, K) for K in (0.5, 1.0, 2.0)]
        grille["dynamic_pressure_at_free_delivery_Pa"][d] = round(0.5 * RHO * (pts[0][1] / A_NET) ** 2, 2)

# plot data for the study lead
os.makedirs(f"{CFD}/plot_data", exist_ok=True)
with open(f"{CFD}/plot_data/fan_curve.csv", "w") as fh:
    fh.write("direction,back_pressure_Pa,Q_m3s,cfm,shaft_power_W,rotor_thrust_N,settled,iterations,Q_band_percent,run\n")
    for d in ("CCW", "CW"):
        for r in curve[d]:
            fh.write(f"{d},{r['back_pressure_Pa']:.1f},{r['Q_m3s']:.5f},{r['cfm']:.1f},{r['shaft_power_W']:.3f},{r['thrust_N']:.4f},"
                     f"{'yes' if r['converged'] else 'no'},{r['iterations']},{r['Q_variation_last_iters_percent']:.2f},{r['name']}\n")
with open(f"{CFD}/plot_data/housing_variants.csv", "w") as fh:
    fh.write("variant,direction,Q_m3s,cfm,shaft_power_W,rotor_thrust_N,total_thrust_N,air_moves_toward,opening_diameter_mm,"
             "opening_length_mm,lip_radius_mm,tip_gap_mm,mesh,settled,run\n")
    for v in variants:
        tt = "" if v["total_thrust_N"] is None else f"{v['total_thrust_N']:.4f}"
        g = lambda k: "" if v[k] is None else v[k]
        fh.write(f"{v['variant']},{v['direction']},{v['Q_m3s']:.5f},{v['cfm']:.1f},{v['shaft_power_W']:.3f},{v['rotor_thrust_N']:.4f},{tt},"
                 f"{v['air_moves_toward']},{g('opening_diameter_mm')},{g('opening_length_mm')},{g('lip_radius_mm')},{g('tip_gap_mm')},"
                 f"{v['mesh']},{'yes' if v['converged'] else 'no'},{v['run']}\n")

# ---- low / best / high per case and direction ----
# Error budget in % of Q (combined in quadrature, symmetric):
#   mesh       half the spread of the meshes that exist for the case (1.5 % assumed where there is one mesh only)
#   iteration  half the band of the least settled run that enters
#   closure    largest |change of Q| in the closure restarts of that direction (CCW value if none; 5 % if none at all), at least 3 %
#   frozen     frozen-rotor (MRF) approximation, assumed 5 %.  The reviewer's run with a longer MRF zone leaves the CCW flow
#              unchanged and gives the free-jet state for CW (independent_review.longer_mrf_zone); the 5 % stay for the
#              steady frozen-rotor treatment as a whole
#   geometry   camber +-1 mm and scale +-2 % of the reverse-engineered blade: 8 % (geometry audit)
def closure_pct(d):
    c = [abs(x["Q_change_percent"]) for x in closure if x["direction"] == d and x["Q_change_percent"] is not None]
    c = c or [abs(x["Q_change_percent"]) for x in closure if x["Q_change_percent"] is not None]
    return max(max(c), 3.0) if c else 5.0          # floor of 3 %: the restarts share the coarse mesh and its near-wall resolution


def estimate(case, d, runs_, basis, extra=None):
    q = [r["Q_m3s"] for r in runs_]; pw = [r["shaft_power_W"] for r in runs_]; th = [r["thrust_N"] for r in runs_]
    qb = float(np.mean(q))
    comp = {"mesh": 50 * (max(q) - min(q)) / qb if len(q) > 1 else 1.5,
            "iteration": max(r["Q_variation_last_iters_percent"] for r in runs_) / 2,
            "closure": closure_pct(d), "frozen_rotor": 5.0, "geometry": 8.0}
    if extra:
        comp.update(extra)
    tot = float(np.sqrt(sum(v * v for v in comp.values())))          # from the unrounded terms; they are stored with one decimal
    comp = {k: round(v, 1) for k, v in comp.items()}
    dg = DG.get(runs_[len(runs_) // 2]["name"], {})
    return {"case": case, "direction": d, "air_moves_toward": runs_[0]["air_moves_toward"], "basis": basis,
            "runs": [r["name"] for r in runs_], "error_budget_percent": comp, "band_percent": round(tot, 1),
            "Q_m3s_low": round(qb * (1 - tot / 100), 4), "Q_m3s_best": round(qb, 4), "Q_m3s_high": round(qb * (1 + tot / 100), 4),
            "cfm_low": round(qb * (1 - tot / 100) * CFM), "cfm_best": round(qb * CFM), "cfm_high": round(qb * (1 + tot / 100) * CFM),
            "shaft_power_W": round(float(np.mean(pw)), 2), "shaft_power_W_low": round(float(np.mean(pw)) * (1 - 1.5 * tot / 100), 2),
            "shaft_power_W_high": round(float(np.mean(pw)) * (1 + 1.5 * tot / 100), 2),
            "thrust_N": round(float(np.mean(th)), 3), "total_axial_force_on_air_N": round(dg["F_total_N"], 3) if dg else None,
            "twin_unit_cfm_best": round(2 * qb * CFM), "published_over_twin_unit": round(PUBLISHED_CFM_UNIT / (2 * qb * CFM), 2)}


best = []
for d in ("CCW", "CW"):
    fr = [free[d][m] for m in ("mesh_h102", "mesh_h077", "mesh_h060") if m in free[d]]
    if fr:
        best.append(estimate("ring", d, fr, f"mean of the {len(fr)} meshes (0.31 / 0.55 / 0.86 million cells), k-omega SST"))
for vn in ("ringR", "ring250", "duct", "open"):
    for d in ("CCW", "CW"):
        rr = [r for r in rows if r["case"] == vn and r["direction"] == d and r["model"] == "kOmegaSST" and r["back_pressure_Pa"] == 0]
        if rr:
            ex = None
            if vn == "open":        # the flux through the disc differs between the plane ahead of and behind the rotor (radial inflow at the tip)
                f_ = R[rr[0]["name"]]
                qu, qd = f_.get("Q_disc_tip_radius_upstream_plane_m3s"), f_.get("Q_disc_tip_radius_downstream_plane_m3s")
                ex = {"disc_flux_definition": 50 * abs(qd - qu) / rr[0]["Q_m3s"] if qu and qd else 10.0}
            best.append(estimate(vn, d, rr, f"one run on {rr[0]['mesh']} ({(rr[0]['cells'] or 0) / 1e3:.0f} k cells), k-omega SST", ex))
# ---- the product: 9 in bore whose lips are between sharp and rounded, bore possibly as wide as 250 mm, grilles K = 0.5 ... 2 ----
# CAND = the housings the product may have.  The duct (3 mm tip gap over 85 mm) is the favourable bound for a good housing, not
# an expected one: it never enters the best value and can only raise the high end, with its best value.
#   best = Q_best(ring) x mean(1, ringR ratio on the same mesh) x grille factor(K = 1)
#   low  = lowest Q_low of the candidates x grille factor(K = 2)
#   high = highest Q_high of the candidates x grille factor(K = 0.5), raised to Q_best(duct) x grille factor(K = 0.5) if that is more
# Q_low / Q_high of a candidate are those of its own error budget above; for the sharp ring the reviewed band
# (analysis/review_cfd/result.json) is a candidate as well, so that the product band is not narrower than the reviewed band of
# its baseline.  The grille factors are those of the fan curve of the sharp ring (mesh_h077) for every housing.
# The arithmetic uses the tabulated values (Q of the candidates with 4 decimals, grille factors with 3), so that README.md can
# print "A x B = C" with numbers that multiply out.  An evaluation with unrounded flows can differ in the last digit.
# Until the ring250 and duct runs existed, low / high were Q_low / Q_high(ring) x the extreme housing ratio x the grille factor.
# With ring250 that drives the CW low end to 0.042 m3/s, because its CW ratio (0.77) is taken against the wall-attached
# baseline while the band of the ring already contains the spread between the two CW states: the change of state is counted
# twice.  The old values are kept in the entry ("previous_definition") for comparison.
CAND = ("ring", "ringR", "ring250")
product = []
for d in ("CCW", "CW"):
    es = {x["case"]: x for x in best if x["direction"] == d}
    e = es.get("ring")
    ops = {o["K"]: o["Q_over_free_delivery"] for o in grille["operating_points"].get(d, [])}
    if not e or len(ops) < 3:
        continue
    rt = {v["variant"]: v["Q_over_sharp_ring_same_mesh"] for v in variants
          if v["direction"] == d and v["variant"] in ("ringR", "ring250", "duct") and v["Q_over_sharp_ring_same_mesh"]}
    rr = rt.get("ringR", 1.0)
    qb = e["Q_m3s_best"] * 0.5 * (1 + rr) * ops[1.0]
    lows = {c: es[c]["Q_m3s_low"] for c in CAND if c in es}
    highs = {c: es[c]["Q_m3s_high"] for c in CAND if c in es}
    own_lo, own_hi = min(lows, key=lows.get), max(highs, key=highs.get)
    rv = ((review or {}).get("sharp_ring_free_delivery") or {}).get(d)
    if rv:
        lows["ring (reviewed band)"] = rv["Q_m3s_low"]; highs["ring (reviewed band)"] = rv["Q_m3s_high"]
    lo_by, hi_by = min(lows, key=lows.get), max(highs, key=highs.get)
    ql, qh = lows[lo_by] * ops[2.0], highs[hi_by] * ops[0.5]
    qd = es["duct"]["Q_m3s_best"] * ops[0.5] if "duct" in es else None
    qh_cand = qh
    if qd and qd > qh:
        qh, hi_by = qd, "duct (best value)"
    # every housing that was run, at its best value behind a K = 1 grille, must lie inside the band
    inside = {c: round(es[c]["Q_m3s_best"] * ops[1.0], 4) for c in ("ring", "ringR", "ring250", "duct") if c in es}
    assert all(ql <= q <= qh for q in inside.values()), (d, ql, qh, inside)
    old = [e["Q_m3s_low"] * min([1.0] + [rt[k] for k in ("ringR", "ring250") if k in rt]) * ops[2.0], qb,
           e["Q_m3s_high"] * max([1.0] + [rt[k] for k in ("ringR", "ring250") if k in rt]) * ops[0.5]]
    c3 = lambda q: [round(x * CFM) for x in q]
    entry = {"case": "product (one impeller in the housing with grilles)", "direction": d, "air_moves_toward": e["air_moves_toward"],
             "Q_m3s_low": round(ql, 4), "Q_m3s_best": round(qb, 4), "Q_m3s_high": round(qh, 4),
             "cfm_low": round(ql * CFM), "cfm_best": round(qb * CFM), "cfm_high": round(qh * CFM),
             "housing_ratios_same_mesh": rt, "lip_factor_best": round(0.5 * (1 + rr), 3),
             "grille_factors_K0p5_K1_K2": [ops[0.5], ops[1.0], ops[2.0]],
             "basis": "best = Q_best(ring, this study) x mean(1, ringR ratio on the same mesh) x grille factor K = 1; "
                      "low = lowest Q_low of the housings the product may have (ring, ringR, ring250, each with its own error budget; "
                      "for the sharp ring also the reviewed band of analysis/review_cfd) x grille factor K = 2; "
                      "high = highest Q_high of the same housings x grille factor K = 0.5, raised to Q_best(duct) x grille factor K = 0.5 "
                      "if that is more. The duct is the favourable bound for a good housing: it is not part of the best value. "
                      "Grille factors: fan curve of the sharp ring (mesh_h077) for every housing. Extremes stacked, not a confidence interval. "
                      "Computed from the tabulated values (Q with 4 decimals, grille factors with 3): an evaluation with unrounded "
                      "flows can differ in the last digit",
             "candidates_Q_low_m3s": lows, "candidates_Q_high_m3s": highs, "low_set_by": lo_by, "high_set_by": hi_by,
             "Q_m3s_high_of_candidates": round(qh_cand, 4), "cfm_high_of_candidates": round(qh_cand * CFM),
             "duct_best_with_grille_K0p5": {"Q_m3s": round(qd, 4), "cfm": round(qd * CFM)} if qd else None,
             "this_study_alone": {"low_set_by": own_lo, "Q_m3s_low": round(lows[own_lo] * ops[2.0], 4), "cfm_low": round(lows[own_lo] * ops[2.0] * CFM),
                                  "high_set_by": own_hi, "Q_m3s_high": round(highs[own_hi] * ops[0.5], 4), "cfm_high": round(highs[own_hi] * ops[0.5] * CFM)},
             "housings_at_best_with_grille_K1_m3s": inside,
             "previous_definition": {"what": "Q_low / Q_high(ring) x extreme housing ratio of ringR and ring250 x grille factor (K = 2 / K = 0.5); "
                                             "used before the ring250 and duct runs existed",
                                     "Q_m3s_low_best_high": [round(x, 4) for x in old], "cfm_low_best_high": c3(old)},
             "variants_missing": [v for v in ("ringR", "ring250", "duct") if v not in rt],
             "twin_unit_cfm_low_best_high": [round(2 * ql * CFM), round(2 * qb * CFM), round(2 * qh * CFM)],
             "published_over_twin_unit_best": round(PUBLISHED_CFM_UNIT / (2 * qb * CFM), 2)}
    if rv:      # the same best-value formula started from the reviewed sharp-ring value (for comparison only)
        qr = rv["Q_m3s_best"] * 0.5 * (1 + rr) * ops[1.0]
        entry["best_from_reviewed_sharp_ring"] = {"Q_m3s": round(qr, 4), "cfm": round(qr * CFM), "twin_unit_cfm": round(2 * qr * CFM)}
    product.append(entry)

out = {
    "what": "OpenFOAM v1912 steady RANS (simpleFoam, k-omega SST, MRF) of ONE impeller at 1250 rpm; all flows per impeller",
    "definitions": {"rho_kg_m3": 1.20, "nu_m2_s": 1.5e-5, "rpm": 1250, "omega_rad_s": 130.90, "cfm_per_m3s": CFM,
                    "CCW": "impeller turns counter-clockwise seen from +Z (MRF omega about +Z = +130.90 rad/s)",
                    "CW": "clockwise seen from +Z", "ring": "impeller centred in a 228.6 mm opening, 45 mm long (z = +5 ... -40 mm), in a wall between two half-spaces",
                    "open": "bare rotor in free air",
                    "Q": "ring: volume flux through the opening (monitored on the upstream plenum boundary); open: flux through the disc r <= 105.4 mm at the rotor",
                    "shaft_power": "|torque of the fluid on the rotor about Z| * omega (pressure + viscous, aerodynamic only)",
                    "thrust_Fz_on_rotor": "axial force of the fluid on the rotor, sign in the +Z frame (positive = rotor pushed toward +Z)",
                    "back_pressure": "total pressure of the downstream plenum boundary minus that of the upstream one"},
    "meshes": M, "runs": rows, "runs_full": R,
    "free_delivery_ring": free, "mesh_sensitivity": sens,
    "fan_curve_ring_mesh_h077": curve, "fan_curve_slopes": slopes,
    "best_estimates_per_impeller_free_delivery_1250rpm": best, "product_estimate_per_impeller_1250rpm": product, "runs_left_out_because_unfinished": unfinished,
    "housing_variants_free_delivery": variants, "closure_sensitivity": closure,
    "momentum_diagnosis": DG, "grille_effect": grille, "independent_review": review,
    "published": {"cfm_whole_unit": PUBLISHED_CFM_UNIT, "cfm_per_impeller_if_split_evenly": PUBLISHED_CFM_UNIT / 2},
}
if os.path.exists(f"{CFD}/scripts/notes.json"):
    out.update(json.load(open(f"{CFD}/scripts/notes.json")))
json.dump(out, open(f"{CFD}/results.json", "w"), indent=1)

# ---- markdown tables (pasted into README.md between the markers) ----
L = []
L.append("| run | case | mesh (cells) | rot. | back pr. Pa | Q m3/s | CFM | air to | shaft W | thrust on rotor N | iters | Q band % | conv. |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    L.append(f"| `{r['name']}` | {r['case']} | {r['mesh'].replace('mesh_', '')} ({(r['cells'] or 0) / 1e3:.0f} k) | {r['direction']} | {r['back_pressure_Pa']:.1f} | "
             f"{r['Q_m3s']:.4f} | {r['cfm']:.0f} | {r['air_moves_toward']} | {r['shaft_power_W']:.2f} | {r['thrust_Fz_on_rotor_N']:+.3f} | "
             f"{r['iterations']} | {r['Q_variation_last_iters_percent']:.2f} | {'yes' if r['converged'] else 'no'} |")
L.append("")
L.append("| mesh | background cell mm | cells | blade-surface cell mm | tip-gap cell mm | max non-orth. deg | max skewness | max aspect | checkMesh |")
L.append("|---|---|---|---|---|---|---|---|---|")
for n, m in M.items():
    L.append(f"| `{n}` | {m['background_cell_m'] * 1e3:.1f} | {m['cells']} | {m['blade_surface_cell_mm']:.2f} | {m['tip_gap_cell_mm']:.2f} | "
             f"{m['max_non_orthogonality_deg']:.1f} | {m['max_skewness']:.2f} | {m['max_aspect_ratio']:.1f} | {m['checkMesh_verdict']} |")
f3 = lambda x, n=3: "-" if x is None else f"{x:.{n}f}"
L += ["", "Housing variants, free delivery, k-omega SST (\"Q / ring\" = relative to the sharp 9 in ring on the same mesh size):", "",
      "| variant | opening mm | length mm | lips | tip gap mm | rot. | Q m3/s | CFM | Q / ring | shaft W | rotor thrust N | total thrust N | rotor share | behaves as | settled |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for v in variants:
    lips = "-" if v["lip_radius_mm"] is None else ("sharp" if v["lip_radius_mm"] == 0 else f"r = {v['lip_radius_mm']:.0f} mm")
    L.append(f"| {v['variant']} (`{v['run']}`) | {f3(v['opening_diameter_mm'], 1)} | {f3(v['opening_length_mm'], 0)} | {lips} | {f3(v['tip_gap_mm'], 1)} | "
             f"{v['direction']} | {v['Q_m3s']:.4f} | {v['cfm']:.0f} | {f3(v['Q_over_sharp_ring_same_mesh'], 2)} | {v['shaft_power_W']:.2f} | "
             f"{v['rotor_thrust_N']:.3f} | {f3(v['total_thrust_N'])} | {f3(v['rotor_share_of_total_thrust'], 2)} | {v['behaves_as'] or '-'} | {'yes' if v['converged'] else 'no'} |")
if closure:
    L += ["", "Closure check (restart of the converged k-omega SST field):", "",
          "| run | closure | rot. | Q m3/s | change of Q % | shaft W | change % | rotor thrust N | change % | iters | Q band % | settled |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in closure:
        L.append(f"| `{c['run']}` | {c['model']} | {c['direction']} | {c['Q_m3s']:.4f} | {c['Q_change_percent']:+.1f} | {c['shaft_power_W']:.2f} | "
                 f"{c['power_change_percent']:+.1f} | {c['thrust_N']:.3f} | {c['thrust_change_percent']:+.1f} | {c['iterations']} | "
                 f"{c['Q_variation_last_iters_percent']:.2f} | {'yes' if c['converged'] else 'no'} |")
if DG:
    L += ["", "Momentum diagnosis (forces of the bodies ON THE AIR in the flow direction; J = axial momentum flux, I = J + pressure integral; "
          "exit = plane 1 mm outside the downstream end of the opening; D = diameter of the top-hat jet with the same forward flow and momentum flux; "
          "for the open rotor the reference area is the rotor disc):", "",
          "| run | Q m3/s | U mean in opening m/s | F rotor N (p / visc.) | F ring N | F wall N | F total N | rotor share | J exit N | I exit N | D exit mm | jet area / opening | I 0.1 m N | I 0.3 m N | D 0.1 m mm | D 0.3 m mm | Q duct limit | Q propeller limit | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in sorted(DG, key=lambda n: (order.get(DG[n]["variant"], 9), n)):
        g = DG[n]; p_ = g["force_on_air_in_flow_direction_N"]; t = lambda k: p_.get(k, {}).get("total")
        j1, j3, je = g.get("jet_0p1m") or {}, g.get("jet_0p3m") or {}, g.get("jet_exit_plane") or {}
        L.append(f"| `{n}` | {g['Q_m3s']:.4f} | {f3(g['mean_axial_velocity_in_opening_ms'], 2)} | {t('rotor'):.3f} ({p_['rotor']['pressure']:.3f} / {p_['rotor']['viscous']:.3f}) | "
                 f"{f3(t('ring'))} | {f3(t('wall'))} | {g['F_total_N']:.3f} | {f3(g['F_rotor_over_F_total'], 2)} | {f3(je.get('momentum_flux_N'))} | {f3(je.get('impulse_N'))} | "
                 f"{f3(je.get('top_hat_equivalent_diameter_mm'), 0)} | {f3(g.get('jet_area_at_exit_over_opening_area'), 2)} | {f3(j1.get('impulse_N'))} | "
                 f"{f3(j3.get('impulse_N'))} | {f3(j1.get('top_hat_equivalent_diameter_mm'), 0)} | {f3(j3.get('top_hat_equivalent_diameter_mm'), 0)} | "
                 f"{f3(g['Q_duct_limit_m3s'], 4)} | {g['Q_propeller_limit_m3s']:.4f} | {g.get('behaves_as', '-')} |")
if grille["operating_points"]:
    L += ["", f"Grille effect: fan curve of the sharp ring (mesh_h077) against dp = K rho/2 (Q/A)^2, A = {A_NET:.5f} m2:", "",
          "| rot. | K | operating dp Pa | Q m3/s | CFM | Q / free delivery | beyond the last CFD point |", "|---|---|---|---|---|---|---|"]
    for d, ops in grille["operating_points"].items():
        for o in ops:
            L.append(f"| {d} | {o['K']:.1f} | {o['dp_Pa']:.2f} | {o['Q_m3s']:.4f} | {o['cfm']} | {o['Q_over_free_delivery']:.2f} | {'yes' if o['extrapolated_beyond_last_point'] else 'no'} |")
if best:
    L += ["", "Low / best / high per impeller, free delivery, 1250 rpm: this study's own estimates (error budget in results.json). "
          "For the sharp ring the reviewed values in the Result section are the ones to quote:", "",
          "| case | rot. | air to | Q low | Q best | Q high (m3/s) | CFM low | CFM best | CFM high | band % | shaft W | rotor thrust N | twin unit CFM | 870 / twin |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for e in best:
        L.append(f"| {e['case']} | {e['direction']} | {e['air_moves_toward']} | {e['Q_m3s_low']:.4f} | {e['Q_m3s_best']:.4f} | {e['Q_m3s_high']:.4f} | "
                 f"{e['cfm_low']} | {e['cfm_best']} | {e['cfm_high']} | {e['band_percent']:.0f} | {e['shaft_power_W']:.2f} | {e['thrust_N']:.3f} | "
                 f"{e['twin_unit_cfm_best']} | {e['published_over_twin_unit']:.2f} |")
if product:
    L += ["", "Product estimate per impeller, with grilles (best: sharp ring x mean of sharp and rounded lips x grille K = 1; low / high: lowest low / "
          "highest high of ring, ringR, ring250 x grille K = 2 / K = 0.5, the duct at its best value as the favourable bound; "
          "see `product_estimate_per_impeller_1250rpm` in results.json):", "",
          "| rot. | air to | Q low | Q best | Q high (m3/s) | CFM low | CFM best | CFM high | low set by | high set by | twin unit CFM low / best / high | 870 / twin best |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for e in product:
        t = e["twin_unit_cfm_low_best_high"]
        L.append(f"| {e['direction']} | {e['air_moves_toward']} | {e['Q_m3s_low']:.4f} | {e['Q_m3s_best']:.4f} | {e['Q_m3s_high']:.4f} | {e['cfm_low']} | {e['cfm_best']} | "
                 f"{e['cfm_high']} | {e['low_set_by']} | {e['high_set_by']} | {t[0]} / {t[1]} / {t[2]} | {e['published_over_twin_unit_best']:.1f} |")
tables = "\n".join(L)
open(f"{CFD}/results_tables.md", "w").write(tables + "\n")
readme = f"{CFD}/README.md"
if os.path.exists(readme):
    s = open(readme).read()
    a, b = "<!-- TABLES-BEGIN -->", "<!-- TABLES-END -->"
    if a in s and b in s:
        s = s[:s.index(a) + len(a)] + "\n" + tables + "\n" + s[s.index(b):]
        open(readme, "w").write(s)
print(tables)
print(json.dumps({"sens": sens, "slopes": slopes, "best": best, "grille": grille, "closure": closure, "product": product,
                  "independent_review": review}, indent=1))
