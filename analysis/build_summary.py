#!/usr/bin/env python3
"""Collect the headline numbers of the airflow study from the result files of each part -> analysis/airflow_summary.json.

Nothing is typed in by hand here except labels and the three published figures (with their sources in
analysis/research_specs/). The file feeds analysis/make_figures.py and is the source of the numbers in
deliverables/AIRFLOW.md.   Usage: python3 analysis/build_summary.py
"""
import csv, json, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda *p: os.path.join(ROOT, "analysis", *p)
J = lambda *p: json.load(open(A(*p)))
CFM = 2118.88                      # CFM per m3/s
RHO = 1.20
RPM = 1250.0

cfd = J("cfd", "results.json")
rev_cfd = J("review_cfd", "result.json")["corrected_results"]
rev_ana = J("review_analytic", "result.json")["corrected_results"]
bench = J("research_benchmarks", "benchmarks.json")
geo = J("geomcheck", "result.json")


def pick(rows, case, direction):
    return next(r for r in rows if r["case"] == case and r["direction"] == direction)


def est(r):                         # low / best / high of one impeller in CFM, plus power and thrust
    return {"cfm": round(r["Q_m3s_best"] * CFM), "cfm_low": round(r["Q_m3s_low"] * CFM), "cfm_high": round(r["Q_m3s_high"] * CFM),
            "Q_m3s": r["Q_m3s_best"], "air_moves_toward": r["air_moves_toward"],
            "shaft_power_W": r["shaft_power_W"], "thrust_N": r["thrust_N"]}


S = {"what": "Airflow of the fan impeller at 1250 rpm: headline numbers collected from the parts of the study (analysis/build_summary.py)",
     "definitions": {
         "rpm": RPM, "rho_kg_m3": RHO, "cfm_per_m3s": CFM,
         "tip_diameter_mm": round(bench["our_fan"]["D"] * 1e3, 1), "hub_diameter_mm": round(bench["our_fan"]["hub"] * 1e3, 1),
         "CCW": "counter-clockwise seen from the closed hub face (+Z); air moves toward the open, motor side of the hub (-Z)",
         "CW": "clockwise seen from the closed hub face; air moves toward the closed hub face (+Z)",
         "ring": "one impeller centred in a sharp-edged 228.6 mm (9 in) opening, 45 mm long, in a large flat wall; no grilles, no motor",
         "free_delivery": "no pressure difference between the two sides"}}

# ---- published and measured by others (sources: analysis/research_specs/notes.md, result.json) ----
S["published"] = {
    "utilitech_wdf9_1_cfm": 870.0, "utilitech_note": "Lowe's listing: '3 speed options up to 870 CFM'; no test method, taken as the twin unit on high",
    "sibling_wdf9_1s_box_test_cfm": 754.5, "sibling_box_test_note": "TechGearLab, Amazon Basics WDF9-1S, home-made box and one anemometer",
    "sibling_wdf9_2_listing_cfm": 363.8, "sibling_listing_note": "Hampton Bay WDF9-2 listing (mirrors of the Home Depot page); basis unknown",
    "power_W_twin_unit": 65.0}

# ---- one impeller, free delivery ----
one = {
    "cfd_ring": {d: est(pick(rev_cfd, "ring", d)) for d in ("CCW", "CW")},                 # values after the independent review
    "theory_ring": {d: est(pick(rev_ana, "ring", d)) for d in ("CCW", "CW")},
    "theory_open": {d: est(pick(rev_ana, "open", d)) for d in ("CCW", "CW")},
    "theory_ring_duct_like_upper_bound": {d: est(pick(rev_ana, "ring_closure_duct_like", d)) for d in ("CCW", "CW")}}
be = {(b["case"].split(" ")[0], b["direction"]): b for b in cfd["best_estimates_per_impeller_free_delivery_1250rpm"]}
one["cfd_open"] = {d: {"cfm": round(be[("open", d)]["cfm_best"]), "cfm_low": round(be[("open", d)]["cfm_low"]), "cfm_high": round(be[("open", d)]["cfm_high"]),
                       "Q_m3s": be[("open", d)]["Q_m3s_best"], "air_moves_toward": be[("open", d)]["air_moves_toward"],
                       "shaft_power_W": round(be[("open", d)]["shaft_power_W"], 2), "thrust_N": round(be[("open", d)]["thrust_N"], 3)} for d in ("CCW", "CW")}
S["one_impeller_free_delivery"] = one
S["twin_unit_free_delivery"] = {k: {d: {q: 2 * v[d][q] for q in ("cfm", "cfm_low", "cfm_high")} for d in ("CCW", "CW")}
                                for k, v in one.items() if k in ("cfd_ring", "theory_ring")}
pub = S["published"]["utilitech_wdf9_1_cfm"]
S["ratio_to_published"] = {k: {d: round(v[d]["cfm"] / pub, 2) for d in ("CCW", "CW")} for k, v in S["twin_unit_free_delivery"].items()}
S["rpm_needed_for_published"] = {k: {d: round(RPM * pub / v[d]["cfm"] / 10) * 10 for d in ("CCW", "CW")} for k, v in S["twin_unit_free_delivery"].items()}

# ---- housing variants (CFD) ----
hv = cfd["housing_variants_free_delivery"]
S["housing_runs"] = [{k: v[k] for k in ("variant", "run", "direction", "mesh", "opening_diameter_mm", "opening_length_mm", "lip_radius_mm", "tip_gap_mm",
                                        "cfm", "Q_over_sharp_ring_same_mesh", "shaft_power_W", "rotor_thrust_N", "converged", "iterations",
                                        "Q_variation_last_iters_percent") if k in v} for v in hv]
S["closure_runs"] = cfd["closure_sensitivity"]

# ---- back pressure and grilles (CFD, sharp ring, medium mesh) ----
curve = list(csv.DictReader(open(A("cfd", "plot_data", "fan_curve.csv"))))
S["fan_curve_points"] = [{"direction": r["direction"], "back_pressure_Pa": float(r["back_pressure_Pa"]), "cfm": float(r["cfm"]), "settled": r["settled"] == "yes"} for r in curve]
S["grilles"] = {"area_m2": cfd["grille_effect"]["area_m2"], "loss_law": cfd["grille_effect"]["system_curve"],
                "share_of_free_delivery": {d: {str(o["K"]): o["Q_over_free_delivery"] for o in cfd["grille_effect"]["operating_points"][d]} for d in ("CCW", "CW")}}

# ---- what limits the flow: bounds and benchmarks ----
nD3 = bench["our_fan"]["nD3"]
FN = {"low": 0.45, "best": 0.65, "high": 0.80}      # flow numbers Q / (n D^3) of 17 catalogue fans (analysis/research_benchmarks)
S["catalogue_fans_scaled"] = {"basis": "17 catalogue fans of 190-300 mm in proper nozzles, scaled with speed x diameter^3; flow numbers 0.45 / 0.65 / 0.80",
                              "one_impeller_cfm": {k: round(v * nD3 * CFM) for k, v in FN.items()},
                              "twin_unit_cfm": {k: 2 * round(v * nD3 * CFM) for k, v in FN.items()}}
S["no_load_bound"] = {"note": "flow at which the blade sections of the CAD model carry no lift (inviscid); a fan cannot deliver more than this at 1250 rpm",
                      "one_impeller_cfm": {"CCW": 430, "CW": 254}, "source": "analysis/geomcheck/result.json (summary table), confirmed by analysis/review_analytic"}
assert "430 CFM" in geo["summary"] and "254 CFM" in geo["summary"]

# ---- how a rating of 870 CFM could arise: three consistency checks (not proof) ----
A_disc = math.pi * (bench["our_fan"]["D"] / 2) ** 2
A_open = math.pi * 0.1143 ** 2
dg = cfd["momentum_diagnosis"]
runs_ccw = [dg[r] for r in ("ring_ccw_h102", "ring_ccw_h077", "ring_ccw_h060")]
jet03 = [d["jet_0p3m"]["Q_forward_m3s"] * CFM for d in runs_ccw]
jet01 = [d["jet_0p1m"]["Q_forward_m3s"] * CFM for d in runs_ccw]
peak = dg["ring_ccw_h077"]["jet_exit_plane"]["peak_azimuthal_mean_velocity_ms"]
T_cfd = one["cfd_ring"]["CCW"]["thrust_N"]
T_th = one["theory_ring"]["CCW"]["thrust_N"]
amca99 = lambda T: math.sqrt(2 * A_disc * T / RHO) * CFM
amca23 = lambda T: math.sqrt(A_disc * T / RHO) * CFM
S["rating_checks_ccw"] = {
    "entrained_jet": {
        "what": "air carried by the jet downstream of ONE impeller (CFD, sharp ring, three meshes): the fan's own flow plus room air it drags along",
        "at_0p1_m_cfm": [round(min(jet01)), round(max(jet01))], "at_0p3_m_cfm": [round(min(jet03)), round(max(jet03))],
        "at_0p3_m_twin_unit_cfm": [2 * round(min(jet03)), 2 * round(max(jet03))],
        "ratio_to_fan_flow_at_0p3_m": [round(min(d["jet_0p3m"]["Q_forward_m3s"] / d["Q_m3s"] for d in runs_ccw), 2),
                                       round(max(d["jet_0p3m"]["Q_forward_m3s"] / d["Q_m3s"] for d in runs_ccw), 2)]},
    "velocity_times_area": {
        "what": "peak axial velocity at the outlet (azimuthal mean, CFD) times the full opening area",
        "peak_velocity_ms": round(peak, 2), "radius_of_peak_mm": round(dg["ring_ccw_h077"]["jet_exit_plane"]["radius_of_peak_mm"]),
        "mean_velocity_in_opening_ms": round(dg["ring_ccw_h077"]["mean_axial_velocity_in_opening_ms"], 2),
        "one_impeller_cfm_9in_opening": round(peak * A_open * CFM), "twin_unit_cfm_9in_opening": 2 * round(peak * A_open * CFM),
        "mean_velocity_needed_for_435_cfm_ms": round(435 / CFM / A_open, 1)},
    "thrust_formula": {
        "what": "airflow CALCULATED from thrust as circulating-fan standards do: AMCA 230-99 Q = sqrt(2 A F / rho) (withdrawn, 41 % too high), "
                "AMCA 230-12/15/23 Q = sqrt(A F / rho); A = blade-tip circle",
        "thrust_N": {"cfd": T_cfd, "theory": T_th},
        "one_impeller_cfm_1999_formula": {"cfd": round(amca99(T_cfd)), "theory": round(amca99(T_th))},
        "one_impeller_cfm_current_formula": {"cfd": round(amca23(T_cfd)), "theory": round(amca23(T_th))},
        "thrust_needed_for_435_cfm_N": {"1999_formula": round(RHO * (435 / CFM) ** 2 / (2 * A_disc), 2), "current_formula": round(RHO * (435 / CFM) ** 2 / A_disc, 2)}}}

# ---- figure: comparison for the twin unit ----
tw = S["twin_unit_free_delivery"]
duct = next((v for v in hv if v["variant"] == "duct" and v["direction"] == "CCW"), None)
rows = [
    {"label": "Simulation (CFD), plain 9 in opening", "note": "counter-clockwise: air toward the motor side", "kind": "ccw",
     "best": tw["cfd_ring"]["CCW"]["cfm"], "low": tw["cfd_ring"]["CCW"]["cfm_low"], "high": tw["cfd_ring"]["CCW"]["cfm_high"]},
    {"label": "Simulation (CFD), plain 9 in opening", "note": "clockwise: air toward the closed hub face", "kind": "cw",
     "best": tw["cfd_ring"]["CW"]["cfm"], "low": tw["cfd_ring"]["CW"]["cfm_low"], "high": tw["cfd_ring"]["CW"]["cfm_high"]},
    {"label": "Blade-element theory, same opening", "note": "counter-clockwise", "kind": "ccw",
     "best": tw["theory_ring"]["CCW"]["cfm"], "low": tw["theory_ring"]["CCW"]["cfm_low"], "high": tw["theory_ring"]["CCW"]["cfm_high"]}]
if duct:
    rows.append({"label": "Simulation, close-fitting rounded duct", "note": "counter-clockwise; best housing tried", "kind": "ccw",
                 "best": 2 * round(duct["cfm"]), "low": None, "high": None})
rows += [
    {"label": "Air in the jet 0.3 m downstream", "note": "counter-clockwise: fan flow plus entrained room air", "kind": "ccw",
     "best": round(2 * sum(jet03) / len(jet03)), "low": 2 * round(min(jet03)), "high": 2 * round(max(jet03))},
    {"label": "Published for the Utilitech WDF9-1", "note": "\"up to 870 CFM\", test method not stated", "kind": "outside", "best": pub, "low": None, "high": None},
    {"label": "Box test of the sibling WDF9-1S", "note": "TechGearLab, home-made box and anemometer", "kind": "outside",
     "best": S["published"]["sibling_wdf9_1s_box_test_cfm"], "low": None, "high": None},
    {"label": "Listing of the sibling WDF9-2", "note": "Hampton Bay, basis unknown", "kind": "outside",
     "best": S["published"]["sibling_wdf9_2_listing_cfm"], "low": None, "high": None},
    {"label": "Catalogue fans of this size at 1250 RPM", "note": "17 fans in proper nozzles, scaled; no grilles", "kind": "outside",
     "best": S["catalogue_fans_scaled"]["twin_unit_cfm"]["best"], "low": S["catalogue_fans_scaled"]["twin_unit_cfm"]["low"],
     "high": S["catalogue_fans_scaled"]["twin_unit_cfm"]["high"]}]
S["compare"] = {"title": "Airflow of the twin fan at 1250 RPM: computed against published", "xmax": 1000, "rows": rows}

# ---- figure: fan curve ----
S["curve"] = {"title": "One impeller against back pressure (plain 9 in opening)", "xmax": 200, "ymax": 11, "area_m2": cfd["grille_effect"]["area_m2"],
              "K": [0.5, 1, 2],
              "points": {d: [{"bp": p["back_pressure_Pa"], "cfm": p["cfm"], "settled": p["settled"]} for p in S["fan_curve_points"] if p["direction"] == d]
                         for d in ("CCW", "CW")}}

# ---- figure: housing variants ----
LAB = {"ring": ("Plain 9 in opening, sharp edges", "228.6 mm x 45 mm, tip gap 8.9 mm"),
       "ringR": ("Same opening, rounded edges", "edge radius 15 mm"),
       "ring250": ("Wider opening, sharp edges", "250 mm x 45 mm, tip gap 19.6 mm"),
       "duct": ("Close-fitting rounded duct", "216.8 mm x 85 mm, tip gap 3 mm"),
       "open": ("No housing (bare rotor)", "flow through the blade-tip circle")}
coarse = {(r["name"].split("_")[0], r["direction"]): r["cfm"] for r in cfd["runs"]
          if r["name"] in ("ring_ccw_h102", "ring_cw_h102")}            # sharp ring on the same (coarse) mesh as the variants
hrows = []
for var in ("ring", "ringR", "ring250", "duct", "open"):
    row = {"label": LAB[var][0], "note": LAB[var][1]}
    for d in ("CCW", "CW"):
        v = next((x for x in hv if x["variant"] == var and x["direction"] == d), None)
        val = coarse.get((var, d)) if var == "ring" else (v["cfm"] if v else None)
        row[d.lower()] = round(val) if val is not None else None
        row[d.lower() + "_settled"] = (True if var == "ring" else bool(v["converged"])) if val is not None else None
    hrows.append(row)
S["housing"] = {"title": "One impeller in different housings (CFD, 1250 RPM, no grilles)", "xmax": 260, "rows": hrows}

json.dump(S, open(A("airflow_summary.json"), "w"), indent=1)
print("wrote analysis/airflow_summary.json")
for k in ("one_impeller_free_delivery", "twin_unit_free_delivery", "ratio_to_published", "rpm_needed_for_published", "catalogue_fans_scaled", "rating_checks_ccw"):
    print(k, json.dumps(S[k]))
for r in rows:
    print("compare:", r["label"], "|", r["note"], "|", r["best"], r["low"], r["high"])
for r in hrows:
    print("housing:", r)
