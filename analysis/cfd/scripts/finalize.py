#!/usr/bin/env python3
"""results_raw.json (scripts/collect.py) -> results.json (numbers + interpretation) and the result tables of README.md."""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CFD = os.path.abspath(os.path.join(HERE, ".."))
raw = json.load(open(f"{CFD}/results_raw.json"))
R, M = raw["runs"], raw["meshes"]
CFM = 2118.88
PUBLISHED_CFM_UNIT = 870.0


def row(n):
    s = R[n]
    return {"name": n, "case": s["case"], "mesh": s["mesh"], "cells": M.get(s["mesh"], {}).get("cells"),
            "direction": s["direction"], "back_pressure_Pa": s.get("back_pressure_Pa") or 0.0,
            "Q_m3s": round(s["Q_m3s"], 5), "cfm": round(s["cfm"], 1), "air_moves_toward": s["air_moves_toward"],
            "shaft_power_W": round(s["shaft_power_W"], 3), "torque_Nm": round(s["torque_Nm"], 5),
            "thrust_Fz_on_rotor_N": round(s["thrust_Fz_on_rotor_N"], 4),
            "iterations": s["iterations"], "Q_variation_last_iters_percent": round(s["Q_variation_last_iters_percent"], 2),
            "Q_drift_percent": round(s["Q_drift_between_halves_percent"], 2), "converged": s["converged"],
            "mass_balance_defect_percent": round(s["mass_balance_defect_percent"], 3),
            "yPlus_blades_avg": round(s["yPlus"].get("rotorBlades", {}).get("average", float("nan")), 1),
            "yPlus_blades_max": round(s["yPlus"].get("rotorBlades", {}).get("max", float("nan")), 1)}


rows = [row(n) for n in R]
free = {d: {r["mesh"]: r for r in rows if r["case"] == "ring" and r["direction"] == d and r["back_pressure_Pa"] == 0}
        for d in ("CCW", "CW")}
curve = {d: sorted([r for r in rows if r["case"] == "ring" and r["direction"] == d and r["mesh"] == "mesh_h077"],
                   key=lambda r: r["back_pressure_Pa"]) for d in ("CCW", "CW")}
sens = {}
for d in ("CCW", "CW"):
    q = [free[d][m]["Q_m3s"] for m in ("mesh_h102", "mesh_h077", "mesh_h060") if m in free[d]]
    pw = [free[d][m]["shaft_power_W"] for m in ("mesh_h102", "mesh_h077", "mesh_h060") if m in free[d]]
    sens[d] = {"Q_m3s_coarse_medium_fine": q, "shaft_power_W_coarse_medium_fine": pw,
               "Q_spread_percent_of_mean": round(100 * (max(q) - min(q)) / np.mean(q), 2) if q else None,
               "power_spread_percent_of_mean": round(100 * (max(pw) - min(pw)) / np.mean(pw), 2) if pw else None}
slopes = {}
for d in ("CCW", "CW"):
    c = curve[d]
    if len(c) >= 2:
        slopes[d] = [{"from_Pa": c[i]["back_pressure_Pa"], "to_Pa": c[i + 1]["back_pressure_Pa"],
                      "dQ_dp_m3s_per_Pa": round((c[i + 1]["Q_m3s"] - c[i]["Q_m3s"]) / (c[i + 1]["back_pressure_Pa"] - c[i]["back_pressure_Pa"]), 6),
                      "dCFM_dp_per_Pa": round((c[i + 1]["cfm"] - c[i]["cfm"]) / (c[i + 1]["back_pressure_Pa"] - c[i]["back_pressure_Pa"]), 2)}
                     for i in range(len(c) - 1)]
best = {}
for d in ("CCW", "CW"):
    fr = [free[d][m] for m in ("mesh_h102", "mesh_h077", "mesh_h060") if m in free[d]]
    if not fr:
        continue
    q = [f["Q_m3s"] for f in fr]; pw = [f["shaft_power_W"] for f in fr]
    spread = (max(q) - min(q)) / np.mean(q)
    if spread < 0.03:        # mesh-independent: take the finest mesh
        qb, pb, basis = fr[-1]["Q_m3s"], fr[-1]["shaft_power_W"], f"finest mesh ({fr[-1]['mesh']}); the three meshes agree within {100 * spread:.1f} %"
    else:                    # meshes disagree: mid-range, and the range enters low / high
        qb, pb, basis = 0.5 * (max(q) + min(q)), 0.5 * (max(pw) + min(pw)), f"middle of the range of the three meshes (they differ by {100 * spread:.0f} %)"
    # +-12 % on top of the mesh range: turbulence model / wall treatment / frozen rotor (~ +-8 %), camber +-1 mm and
    # scale +-2 % (~ +-8 %), iteration (~ +-2 %), combined in quadrature and rounded
    best[d] = {"basis": basis,
               "Q_m3s": {"low": round(0.88 * min(q), 4), "best": round(qb, 4), "high": round(1.12 * max(q), 4)},
               "cfm": {"low": round(0.88 * min(q) * CFM), "best": round(qb * CFM), "high": round(1.12 * max(q) * CFM)},
               "shaft_power_W": {"low": round(0.85 * min(pw), 2), "best": round(pb, 2), "high": round(1.15 * max(pw), 2)},
               "thrust_on_rotor_N": fr[-1]["thrust_Fz_on_rotor_N"], "air_moves_toward": fr[-1]["air_moves_toward"]}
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
    "estimate_per_impeller_ring_free_delivery_1250rpm": best,
    "published": {"cfm_whole_unit": PUBLISHED_CFM_UNIT, "cfm_per_impeller_if_split_evenly": PUBLISHED_CFM_UNIT / 2},
}
for d, b in best.items():
    q = b["cfm"]["best"]
    b["twin_unit_cfm_best"] = 2 * q
    b["ratio_published_to_cfd"] = round(PUBLISHED_CFM_UNIT / (2 * q), 2)
    b["rpm_needed_for_published_cfm_if_Q_scales_with_rpm"] = round(1250 * PUBLISHED_CFM_UNIT / (2 * q))
    b["shaft_power_per_impeller_at_that_rpm_W"] = round(b["shaft_power_W"]["best"] * (PUBLISHED_CFM_UNIT / (2 * q)) ** 3, 1)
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
print(json.dumps({"sens": sens, "slopes": slopes, "best": best}, indent=1))
