#!/usr/bin/env python3
"""Collect the headline numbers of the airflow study from the result files of each part -> analysis/airflow_summary.json.

Typed in by hand: labels, the four published values (sources in analysis/research_specs/), the flow number of the
typical catalogue fan and the two no-load flows (checked by an assert). Everything else is read from the result files.
The file feeds analysis/make_figures.py and holds the headline numbers of deliverables/AIRFLOW.md.
Usage: python3 analysis/build_summary.py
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
# results.json keeps enough decimals for a single rounding; here the copied run values are rounded once, for reading
NDEC = {"cfm": 1, "shaft_power_W": 2, "rotor_thrust_N": 3, "thrust_N": 3, "Q_m3s": 4, "Q_reference_kOmegaSST_m3s": 4,
        "Q_over_sharp_ring_same_mesh": 3, "Q_variation_last_iters_percent": 1, "Q_drift_percent": 1}
for rows in (S["housing_runs"], S["closure_runs"]):
    for row in rows:
        for k, n in NDEC.items():
            if isinstance(row.get(k), float):
                row[k] = round(row[k], n)

# ---- back pressure and grilles (CFD, sharp ring, medium mesh) ----
curve = list(csv.DictReader(open(A("cfd", "plot_data", "fan_curve.csv"))))
S["fan_curve_points"] = [{"direction": r["direction"], "back_pressure_Pa": float(r["back_pressure_Pa"]), "cfm": float(r["cfm"]), "settled": r["settled"] == "yes"} for r in curve]
S["grilles"] = {"area_m2": cfd["grille_effect"]["area_m2"], "loss_law": cfd["grille_effect"]["system_curve"],
                "share_of_free_delivery": {d: {str(o["K"]): o["Q_over_free_delivery"] for o in cfd["grille_effect"]["operating_points"][d]} for d in ("CCW", "CW")}}
# the simulation study's own combined figure for an impeller in a window-fan housing behind grilles (first pass, not reviewed)
S["with_housing_and_grilles"] = {
    "basis": "CFD study's own estimate, not reviewed: plain or rounded opening behind grilles of K = 1 as the best value; "
             "low and high stack the extremes of the housings run (the duct as the favourable end) and of K = 2 and K = 0.5; not a confidence interval",
    **{p["direction"]: {"one_impeller_cfm": {"low": p["cfm_low"], "best": p["cfm_best"], "high": p["cfm_high"]},
                        "twin_unit_cfm": dict(zip(("low", "best", "high"), p["twin_unit_cfm_low_best_high"])),
                        "published_over_twin_unit_best": p["published_over_twin_unit_best"],
                        # same formula started from the reviewed plain-opening value (for CW: the free-cone pattern)
                        "one_impeller_cfm_best_from_reviewed_value": p["best_from_reviewed_sharp_ring"]["cfm"]}
       for p in cfd["product_estimate_per_impeller_1250rpm"]}}

# ---- what limits the flow: bounds and benchmarks ----
nD3 = bench["our_fan"]["nD3"]
fn = lambda f: f["q"] / (f["rpm"] / 60.0 * f["D"] ** 3)          # flow number Q / (n D^3) of a catalogue fan
ind = [fn(f) for f in bench["reference_fans"] if f["cls"] != "lowpitch"]      # the 16 industrial fans in nozzles or plates
pc = [fn(f) for f in bench["reference_fans"] if f["cls"] == "lowpitch"]       # one low-pitch PC case fan
plain = sorted(fn(f) for f in bench["reference_fans"] if f["cls"] == "plain")
FN = {"low": min(ind), "best": 0.65, "high": max(ind)}           # 0.65 = rounded median of the eight plain sheet-metal wheels
assert abs((plain[3] + plain[4]) / 2 - 0.65) < 0.01 and len(ind) == 16 and len(pc) == 1
S["catalogue_fans_scaled"] = {"basis": "16 industrial catalogue fans of 190-300 mm in nozzles or wall plates, scaled with speed x diameter^3; "
                                       "best = typical plain sheet-metal wheel (flow number 0.65), low / high = the extremes of the 16",
                              "flow_numbers": {k: round(v, 3) for k, v in FN.items()},
                              "one_impeller_cfm": {k: round(v * nD3 * CFM) for k, v in FN.items()},
                              "twin_unit_cfm": {k: 2 * round(v * nD3 * CFM) for k, v in FN.items()},
                              "low_pitch_pc_fan_one_impeller_cfm": round(pc[0] * nD3 * CFM),
                              "flow_number_needed_for_435_cfm": round(435 / CFM / nD3, 2),
                              "flow_number_of_this_study": {"cfd": round(one["cfd_ring"]["CCW"]["cfm"] / CFM / nD3, 2),
                                                            "theory": round(one["theory_ring"]["CCW"]["cfm"] / CFM / nD3, 2)}}
S["no_load_bound"] = {"note": "flow at which the blade sections of the CAD model carry no lift (inviscid); a fan cannot deliver more than this at 1250 rpm",
                      "one_impeller_cfm": {"CCW": 430, "CW": 254}, "source": "analysis/geomcheck/result.json (summary table), confirmed by analysis/review_analytic"}
assert "430 CFM" in geo["summary"] and "254 CFM" in geo["summary"]

# ---- how a rating of 870 CFM could arise: three consistency checks (not proof) ----
A_disc = math.pi * (bench["our_fan"]["D"] / 2) ** 2
A_open = math.pi * 0.1143 ** 2
dg = cfd["momentum_diagnosis"]
runs_ccw = [dg[r] for r in ("ring_ccw_h102", "ring_ccw_h077", "ring_ccw_h060")]
jet03 = [d["jet_0p3m"]["Q_forward_m3s"] * CFM for d in runs_ccw]
all_ccw = {k: d for k, d in dg.items() if d["direction"] == "CCW"}            # every counter-clockwise run with jet planes
jet03_all = {k: round(d["jet_0p3m"]["Q_forward_m3s"] * CFM) for k, d in all_ccw.items()}
jet01 = [d["jet_0p1m"]["Q_forward_m3s"] * CFM for d in runs_ccw]
peak = dg["ring_ccw_h077"]["jet_exit_plane"]["peak_azimuthal_mean_velocity_ms"]
# the standard weighs the whole fan, so the thrust is the force on wheel AND housing: CFD total axial force of the plain
# opening (medium mesh); theory: the reviewer's whole-fan range (analysis/review_analytic/result.json, thrust-rating note)
T_cfd = round(dg["ring_ccw_h077"]["F_total_N"], 2)
T_th = [0.63, 0.69]
assert "With 0.63-0.69 N the 1999 thrust formula gives 405-425 CFM per impeller" in json.dumps(J("review_analytic", "result.json")), "theory whole-fan thrust changed"
T_wheel = {"cfd": one["cfd_ring"]["CCW"]["thrust_N"], "theory": one["theory_ring"]["CCW"]["thrust_N"]}
amca99 = lambda T: math.sqrt(2 * A_disc * T / RHO) * CFM
amca23 = lambda T: math.sqrt(A_disc * T / RHO) * CFM
S["rating_checks_ccw"] = {
    "entrained_jet": {
        "what": "air carried by the jet downstream of ONE impeller (CFD): all forward-moving air inside a circle of 1 m diameter on a plane "
                "0.1 m / 0.3 m beyond the outlet face of the opening = the fan's own flow plus room air it drags along; plain opening on three "
                "meshes unless noted. A by-product of the steady simulation; not part of the independent review",
        "at_0p1_m_cfm": [round(min(jet01)), round(max(jet01))], "at_0p3_m_cfm": [round(min(jet03)), round(max(jet03))],
        "at_0p3_m_cfm_every_ccw_run": jet03_all,
        "at_0p3_m_cfm_every_ccw_run_range": [min(jet03_all.values()), max(jet03_all.values())],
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
                "AMCA 230-12/15/23 Q = sqrt(A F / rho); A = blade-tip circle; F = thrust on the whole fan (wheel plus the pull on the wall), "
                "because the standard weighs the whole fan",
        "thrust_whole_fan_N": {"cfd": T_cfd, "theory": T_th},
        "thrust_on_wheel_alone_N": T_wheel,
        "one_impeller_cfm_1999_formula": {"cfd": round(amca99(T_cfd)), "theory": [round(amca99(t)) for t in T_th]},
        "one_impeller_cfm_current_formula": {"cfd": round(amca23(T_cfd)), "theory": [round(amca23(t)) for t in T_th]},
        "twin_unit_cfm_1999_formula": {"cfd": round(2 * amca99(T_cfd)), "theory": [round(2 * amca99(t)) for t in T_th]},
        "twin_unit_cfm_current_formula": {"cfd": round(2 * amca23(T_cfd)), "theory": [round(2 * amca23(t)) for t in T_th]},
        "thrust_needed_for_435_cfm_N": {"1999_formula": round(RHO * (435 / CFM) ** 2 / (2 * A_disc), 2), "current_formula": round(RHO * (435 / CFM) ** 2 / A_disc, 2)}}}

# ---- speed: what the published flow would need ----
S["speed_check"] = {k: {"rpm_needed": S["rpm_needed_for_published"][k]["CCW"],
                        "shaft_power_at_that_speed_W": round(one[k]["CCW"]["shaft_power_W"] * (pub / S["twin_unit_free_delivery"][k]["CCW"]["cfm"]) ** 3),
                        "electrical_input_per_motor_W": S["published"]["power_W_twin_unit"] / 2} for k in ("cfd_ring", "theory_ring")}
S["shaft_power_share_of_electrical_input"] = {k: round(one[k]["CCW"]["shaft_power_W"] / (S["published"]["power_W_twin_unit"] / 2), 2) for k in ("cfd_ring", "theory_ring")}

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
# third estimate (added later): XFOIL strip estimate, two builds, three housing assumptions (analysis/xfoil_summary/summary.json)
xf = json.load(open(A("xfoil_summary", "summary.json")))["operating_points"]
xf_cfm = {o["closure"]: (o["A"]["cfm"], o["B"]["cfm"]) for o in xf}
S["xfoil_strip_estimate_twin_unit_cfm"] = {"best": round(sum(xf_cfm["propeller in a hole"])), "low": round(2 * min(min(v) for v in xf_cfm.values())),
                                           "high": round(2 * max(max(v) for v in xf_cfm.values())),
                                           "basis": "best = mean of the two builds as a propeller in a hole, low = free rotor, high = duct-like; "
                                                    "the range is the housing assumption, not an error band"}
rows.append({"label": "XFOIL strip estimate, three housing cases", "note": "counter-clockwise; bar: propeller in a hole", "kind": "ccw",
             **{k: S["xfoil_strip_estimate_twin_unit_cfm"][k] for k in ("best", "low", "high")}})
if duct:
    rows.append({"label": "Simulation, close-fitting rounded duct", "note": "counter-clockwise; best of four housings tried", "kind": "ccw",
                 "best": 2 * round(duct["cfm"]), "low": None, "high": None})
ub = one["theory_ring_duct_like_upper_bound"]["CCW"]
rows += [
    {"label": "Blade theory, ideal duct (upper bound)", "note": "counter-clockwise; not expected of this housing", "kind": "ccw",
     "best": 2 * ub["cfm"], "low": 2 * ub["cfm_low"], "high": 2 * ub["cfm_high"]},
    {"label": "Published for the Utilitech WDF9-1", "note": "\"up to 870 CFM\", test method not stated", "kind": "outside", "best": pub, "low": None, "high": None},
    {"label": "Box test of the sibling WDF9-1S", "note": "TechGearLab; conversion to CFM not published", "kind": "outside",
     "best": S["published"]["sibling_wdf9_1s_box_test_cfm"], "low": None, "high": None},
    {"label": "One listing of the sibling WDF9-2", "note": "search snippet only; another listing says 870", "kind": "outside",
     "best": S["published"]["sibling_wdf9_2_listing_cfm"], "low": None, "high": None},
    {"label": "Catalogue fans of this size at 1250 RPM", "note": "16 industrial fans in nozzles or wall plates, scaled", "kind": "outside",
     "best": S["catalogue_fans_scaled"]["twin_unit_cfm"]["best"], "low": S["catalogue_fans_scaled"]["twin_unit_cfm"]["low"],
     "high": S["catalogue_fans_scaled"]["twin_unit_cfm"]["high"]}]
# certified wall fans of 200 mm (added later, analysis/research_windowfans/result.json): lowest, median and highest of eight ratings
kdk = json.load(open(A("research_windowfans", "result.json")))["answers"]["a_flow_numbers_of_real_fans"]["kdk_200mm_amca_certified"]["cfm_per_pair"]
S["certified_wall_fans_scaled_twin_unit_cfm"] = {"low": kdk[0], "best": kdk[1], "high": kdk[2]}
rows.append({"label": "Certified 200 mm wall fans at 1250 RPM", "note": "eight KDK ratings to AMCA rules, scaled", "kind": "outside",
             "best": kdk[1], "low": kdk[0], "high": kdk[2]})
S["compare"] = {"title": "Airflow of the twin fan at 1250 RPM: computed against published", "xmax": 1000, "rows": rows}
S["published"]["sibling_listing_note"] += "; seen in search-result snippets only, another reseller lists 870 CFM for the same model"

# ---- figure: fan curve ----
S["curve"] = {"title": "One impeller against back pressure (plain 9 in opening, medium mesh)", "xmax": 200, "ymax": 11,
              "area_m2": cfd["grille_effect"]["area_m2"], "K": [0.5, 1, 2],
              "labels": {"CCW": "counter-clockwise", "CW": "clockwise (wall-clinging pattern)"},
              "points": {d: [{"bp": p["back_pressure_Pa"], "cfm": p["cfm"], "settled": p["settled"]} for p in S["fan_curve_points"] if p["direction"] == d]
                         for d in ("CCW", "CW")}}

# ---- figure: housing variants ----
LAB = {"ring": ("Plain 9 in opening, sharp edges", "228.6 mm x 45 mm, tip gap 8.9 mm"),
       "ringR": ("Same opening, rounded edges", "edge radius 15 mm"),
       "ring250": ("Wider opening, sharp edges", "250 mm x 45 mm, tip gap 19.6 mm"),
       "duct": ("Close-fitting rounded duct", "216.8 mm x 85 mm, tip gap 3 mm"),
       "open": ("No housing (bare rotor), medium mesh", "value depends on where the flow is counted")}
full = cfd["runs_full"]["open_ccw_h077"]
LAB["open"] = (LAB["open"][0], LAB["open"][1].format(a=full["Q_disc_tip_radius_upstream_plane_m3s"] * CFM, b=full["Q_disc_tip_radius_downstream_plane_m3s"] * CFM))
S["bare_rotor_disc_flow_cfm"] = {d: {"ahead": round(cfd["runs_full"][r]["Q_disc_tip_radius_upstream_plane_m3s"] * CFM),
                                     "behind": round(cfd["runs_full"][r]["Q_disc_tip_radius_downstream_plane_m3s"] * CFM)}
                                 for d, r in (("CCW", "open_ccw_h077"), ("CW", "open_cw_h077"))}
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
S["housing"] = {"title": "One impeller in different housings (CFD, coarse mesh, 1250 RPM, no grilles)", "xmax": 260, "rows": hrows}

json.dump(S, open(A("airflow_summary.json"), "w"), indent=1)
print("wrote analysis/airflow_summary.json")
for k in ("one_impeller_free_delivery", "twin_unit_free_delivery", "ratio_to_published", "rpm_needed_for_published", "catalogue_fans_scaled",
          "rating_checks_ccw", "speed_check", "shaft_power_share_of_electrical_input", "bare_rotor_disc_flow_cfm"):
    print(k, json.dumps(S[k]))
for r in rows:
    print("compare:", r["label"], "|", r["note"], "|", r["best"], r["low"], r["high"])
for r in hrows:
    print("housing:", r)
