#!/usr/bin/env python3
"""Collect the numbers of the audit (a01..a12 outputs) into result.json."""
import json
J = lambda f: json.load(open(f))
a02 = {r: J(f"a02_{r}.json") for r in ("ring_ccw_h102", "ring_ccw_h077", "ring_ccw_h060", "ring_cw_h077", "mrfz_ccw_h077")}
a04 = J("a04_mesh_h077.json"); a05 = {r: J(f"a05_{r}.json") for r in ("ring_ccw_h102", "ring_ccw_h077", "ring_ccw_h060", "ring_cw_h077", "mrfz_ccw_h077")}
a06 = J("a06_ring_ccw_h077.json"); a07 = {r: J(f"a07_{r}.json") for r in ("ring_ccw_h077", "ring_cw_h077")}
a08 = J("a08_mesh_h077.json"); dist = J("a08_distance_to_stl.json"); a09 = J("a09_pitch_bounds.json"); a10 = J("a10_jet_ring_ccw_h077.json")
a11 = J("a11_runs.json"); a12 = J("a12_blade_count.json"); sec = J("a03_blade_sections.json")
CFM = 2118.88
summ = {r: json.load(open(f"../runs/{r}/summary.json")) for r in ("ring_ccw_h102", "ring_ccw_h077", "ring_ccw_h060", "ring_cw_h077")}
mid = [x for x in a06["radial"] if 60 < x["r_mid_mm"] < 80]
res = {
 "verdict": "No error found in the setup, the mesh or the post-processing that changes the flow rate by more than a few percent. "
            "The computed 0.082-0.083 m3/s (174-176 CFM) per impeller at 1250 rpm in the sharp 228.6 mm ring is reproduced from the raw fields.",
 "units": "SI unless stated; CFM = m3/s x 2118.88; all flows per impeller",
 "1_geometry_as_meshed": {
  "tip_radius_mm": a02["ring_ccw_h077"]["patches"]["rotorBlades"]["pt_rmax"] * 1e3, "stl_tip_radius_mm": 105.4026,
  "hub_radius_mm (rotorHub max r)": a02["ring_ccw_h077"]["patches"]["rotorHub"]["pt_rmax"] * 1e3,
  "blade_axial_extent_mm": [a02["ring_ccw_h077"]["patches"]["rotorBlades"]["pt_zmin"] * 1e3, a02["ring_ccw_h077"]["patches"]["rotorBlades"]["pt_zmax"] * 1e3],
  "stl_blade_axial_extent_mm": [-34.403, -1.401],
  "blade_count_meshed": a12["mesh_h077"]["blade_count"],
  "blade_patch_area_m2": {m: a02[r]["patches"]["rotorBlades"]["area"] for m, r in (("h102", "ring_ccw_h102"), ("h077", "ring_ccw_h077"), ("h060", "ring_ccw_h060"))},
  "stl_blade_area_m2": 0.042473,
  "distance_blade_faces_to_stl_mm": dist,
  "handedness": "same hand as deliverables/fan.stl (median distance 0.05 mm; to the mirrored STL 5 mm)",
  "rotor_wall_closed_surface": a08,
  "blade_thickness_mm": {"meshed_median": a04["meshed_blade_thickness_mm"]["median"], "stl_median": a04["stl_blade_thickness_mm"]["median"]},
  "blade_face_size_mm": {"h102": 0.80, "h077": a04["blade_face_edge_mm"]["median"], "h060": 0.47},
  "faces_along_chord_at_r70 (chord 55.8 mm)": {"h102": 70, "h077": 93, "h060": 119},
  "tip_gap_mm": 8.9, "tip_gap_cells_h077": a04["tip_gap_cells"],
  "opening_radius_mm": a02["ring_ccw_h077"]["patches"]["baffleRing"]["pt_rmin"] * 1e3,
  "wall_z_mm": [a02["ring_ccw_h077"]["patches"]["baffleRing"]["pt_zmin"] * 1e3, a02["ring_ccw_h077"]["patches"]["baffleRing"]["pt_zmax"] * 1e3]},
 "2_rotation": {
  "omega_rad_s": 130.899694, "rpm": 130.899694 * 60 / (2 * 3.141592653589793), "axis": [0, 0, 1], "origin": [0, 0, 0],
  "CCW_is_positive_omega_about_plusZ": True,
  "rotor_wall_velocity_equals_omega_x_r (max error m/s, faces with zero velocity, max speed m/s)":
      {r: {k: [v["max_err"], v["n_zero"], v["max_speed"]] for k, v in a02[r]["rotor_wall_velocity_vs_omega_x_r"].items()} for r in a02},
  "rotor_faces_whose_cell_is_outside_the_zone": {r: sum(a02[r]["patches"][k]["n"] - a02[r]["patches"][k]["n_owner_in_zone"] for k in ("rotorBlades", "rotorHub", "rotorCap")) for r in a02},
  "stationary_wall_faces_inside_the_zone": {r: a02[r]["patches"]["baffleRing"]["n_owner_in_zone"] + a02[r]["patches"]["baffleWall"]["n_owner_in_zone"] for r in a02},
  "zone_h077": a02["ring_ccw_h077"]["zone"], "zone_interface_h077": a04["mrf_interface"],
  "margins_mm": {"radial (110 - 105.4)": 4.6, "axial +Z (3.0 - (-1.4))": 4.4, "axial -Z (-34.4 - (-38.0))": 3.6},
  "extended_zone_run (stored by the earlier review, z -120..+85 mm; raw phi re-read here)":
      {"Q_phi_plenumMinus_m3s": a05["mrfz_ccw_h077"]["Q_phi_plenumMinus_m3s"], "Q_phi_plenumPlus_m3s": a05["mrfz_ccw_h077"]["Q_phi_plenumPlus_m3s"],
       "zone_volume_m3": a02["mrfz_ccw_h077"]["zone"]["volume_m3"]}},
 "3_boundaries_domain": {
  "plenum_patches": "p totalPressure p0 = 0 (inflow: p = -0.5|U|^2, outflow: p = 0), U pressureInletOutletVelocity, k/omega inletOutlet; no fixed velocity, no porous or resistance element",
  "box_half_width_m (h077)": 0.6542, "plenum_depth_m (h077)": [0.6687, 0.6687],
  "in_fan_diameters (D = 0.2108 m)": {"half_width": 0.6542 / 0.2108, "depth": 0.6687 / 0.2108},
  "mean_inflow_speed_on_upstream_boundary_m_s": 0.0832 / 5.197,
  "domain_doubling_run": a11["audit_ring_ccw_big_h102 (box 2x wide, 2x deep, fresh, 700 it)"], "domain_doubling_ratios": a11["ratios_big_over_baseline"]},
 "4_numerics": {
  "div(phi,U)": "bounded Gauss linearUpwind grad(U) (second order); grad(U) cellLimited Gauss linear 1; k, omega upwind",
  "max_magU_m_s": {r: a05[r]["max_magU_m_s"] for r in a05}, "cells_at_the_40_m_s_limit": {r: a05[r]["n_cells_magU_gt_39.9"] for r in a05},
  "nut_over_nu": {r: a05[r].get("nut_over_nu") for r in ("ring_ccw_h102", "ring_ccw_h077", "ring_ccw_h060", "ring_cw_h077")},
  "yPlus": {r: a05[r].get("yPlus") for r in ("ring_ccw_h102", "ring_ccw_h077", "ring_ccw_h060", "ring_cw_h077")},
  "residuals_last_iteration_h077": summ["ring_ccw_h077"]["residuals_initial_last_iter"],
  "mass_balance_last_iteration (out - in)/in": {r: (abs(a05[r]["Q_phi_plenumMinus_m3s"]) - abs(a05[r]["Q_phi_plenumPlus_m3s"])) / abs(a05[r]["Q_phi_plenumPlus_m3s"]) for r in a05},
  "note_h077_start_phase": "ring_ccw_h077: the 60 first-order start iterations were not written and the main phase restarted from rest (log: 'Time = 1' twice, 560 steps); stored field = 500 second-order iterations. No effect on the result."},
 "5_flow_rate": {
  r: {"summary_json_Q_m3s": summ[r]["Q_m3s"], "summary_cfm": summ[r]["cfm"], "air_moves_toward": summ[r]["air_moves_toward"],
      "raw_phi_sum_plenumMinus_m3s": a05[r]["Q_phi_plenumMinus_m3s"], "raw_phi_sum_plenumPlus_m3s": a05[r]["Q_phi_plenumPlus_m3s"],
      "U_dot_Sf_on_plenum_patches_m3s": a05[r]["Q_from_U_boundary_values_m3s"],
      "slab_average_of_Uz_inside_the_opening_m3s": {k: v["Q"] for k, v in a05[r]["Q_slab_m3s"].items()},
      **({"vtk_reader_plane_sampling_m3s": {k: v["Q_m3s"] for k, v in a07[r]["planes"].items()}} if r in a07 else {})}
  for r in ("ring_ccw_h102", "ring_ccw_h077", "ring_ccw_h060", "ring_cw_h077")},
 "6_blade_loading_ring_ccw_h077": {
  "stl_section_r70": {k: sec["70.0"][k] for k in ("chord_mm", "chord_angle_from_plane_deg", "lowTheta_end_s_z", "highTheta_end_s_z", "max_camber_mm",
                                                   "max_camber_at_chord_frac", "median_thickness_mm", "solidity", "metal_angle_lowTheta_deg", "metal_angle_highTheta_deg")},
  "leading_edge_for_CCW": "the high-theta end (z = -3.8 mm at r = 70 mm, toward +Z = upstream): it leads in the rotation and meets the air first; concave side faces -Z (pressure side)",
  "midspan_rows (r 62..77 mm)": mid,
  "totals": a06["totals"], "torque_from_angular_momentum_flux_Nm": a06["torque_from_angular_momentum_flux_Nm"],
  "recorded_torque_Nm": summ["ring_ccw_h077"]["torque_Nm"], "power_gain_of_the_air_W": a06["power_from_total_pressure_flux_W"],
  "shaft_power_W": summ["ring_ccw_h077"]["shaft_power_W"], "radial_table": a06["radial"]},
 "7_speed_scaling": {"baseline": a11["baseline_ring_ccw_h102 (stored run, 1250 rpm)"], "omega_doubled": a11["audit_ring_ccw_h102_w2 (omega x 2 = 2500 rpm, restart, 400 it)"],
                     "ratios": a11["ratios_w2_over_baseline"], "solver_time_s": {"omega_doubled": 241.5, "big_domain": 23.1 + 331.6, "total_min": (241.5 + 354.7) / 60}},
 "own_checks": {"momentum_theory": a09["momentum_theory"], "published_870_cfm_twin": a09["published"],
                "blade_surface_pitch_by_radius": a09["pitch_by_radius"], "jet_ring_ccw_h077": {k: {kk: vv for kk, vv in v.items() if kk != "profile_r_mm_Uax"} for k, v in a10.items()}},
 "classification": {
  "a_errors_in_the_simulation": [],
  "b_modelling_choices_that_differ_from_the_product": [
   "speed fixed at 1250 rpm (Q scales x2.05 for speed x2; 435 CFM per impeller would need about 3050-3100 rpm in this housing)",
   "plain sharp-edged ring, 8.9 mm tip gap, no grilles, no motor, one impeller alone",
   "how the published 870 CFM was obtained is unknown: jet velocity x 9 in opening area gives 450-530 CFM per impeller from this same field, the jet with entrained air 0.3 m downstream carries 406 CFM"],
  "c_no_issue": ["scale", "handedness", "blade snapping/closure/thickness", "omega value, sign, axis, origin", "MRF zone extent and wall treatment", "boundary conditions",
                 "domain size", "convection scheme", "velocity limiter", "eddy viscosity", "flow-rate post-processing and unit conversion"]},
 "not_written": "notes.md was not written (the harness of this step forbids report .md files); all numbers are in this file and in a0x_*.json",
}
json.dump(res, open("result.json", "w"), indent=1)
print("result.json written;", len(json.dumps(res)), "bytes")
print(json.dumps(res["5_flow_rate"]["ring_ccw_h077"], indent=1))
print(json.dumps(res["6_blade_loading_ring_ccw_h077"]["stl_section_r70"], indent=1))
print(json.dumps(res["4_numerics"]["mass_balance_last_iteration (out - in)/in"], indent=1))
