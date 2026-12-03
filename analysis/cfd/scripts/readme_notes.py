#!/usr/bin/env python3
"""Text blocks of README.md with the numbers taken from results.json -> scripts/readme_notes.json (read by readme_fill.py).

JUDGE holds the hand-written judgements (what the numbers mean, scripts/readme_judgements.py); everything else is generated.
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
FC = R["fan_curve_ring_mesh_h077"]
JUDGE = json.load(open(f"{HERE}/readme_judgements.json")) if os.path.exists(f"{HERE}/readme_judgements.json") else {}
N = {}


def q(name, key="Q_m3s", fmt=".4f"):
    return format(RUN[name][key], fmt) if name in RUN else "n/a"


def dgline(n):
    g = DG[n]; p = g["force_on_air_in_flow_direction_N"]; je = g.get("jet_exit_plane") or {}; j1 = g.get("jet_0p1m") or {}; j3 = g.get("jet_0p3m") or {}
    t = lambda k: (f"{p[k]['total']:+.3f}" if k in p else "n/a")
    f = lambda x, n_=3: "n/a" if x is None else f"{x:.{n_}f}"
    return (f"`{n}`: rotor {t('rotor')} N (blades {t('blades')}, hub {t('hub')}), ring {t('ring')} N, wall {t('wall')} N, total {g['F_total_N']:+.3f} N; "
            f"exit plane: J = {f(je.get('momentum_flux_N'))} N, I = {f(je.get('impulse_N'))} N, forward flow {f(je.get('Q_forward_m3s'), 4)} m3/s, "
            f"D = {f(je.get('top_hat_equivalent_diameter_mm'), 0)} mm; 0.1 m: I = {f(j1.get('impulse_N'))} N, D = {f(j1.get('top_hat_equivalent_diameter_mm'), 0)} mm, "
            f"forward flow {f(j1.get('Q_forward_m3s'), 4)} m3/s; 0.3 m: I = {f(j3.get('impulse_N'))} N, D = {f(j3.get('top_hat_equivalent_diameter_mm'), 0)} mm. "
            f"{g.get('discharge', '')}")


# ---- mesh ----
ms = R["mesh_sensitivity"]
N["mesh"] = ("**Mesh sensitivity (sharp ring, 0.31 / 0.55 / 0.86 million cells).** CCW: Q = "
             + " / ".join(f"{x:.4f}" for x in ms["CCW"]["Q_m3s_coarse_medium_fine"]) + f" m3/s (spread {ms['CCW']['Q_spread_percent_of_mean']:.1f} %), shaft power "
             + " / ".join(f"{x:.2f}" for x in ms["CCW"]["shaft_power_W_coarse_medium_fine"]) + " W. CW: Q = "
             + " / ".join(f"{x:.4f}" for x in ms["CW"]["Q_m3s_coarse_medium_fine"]) + f" m3/s (spread {ms['CW']['Q_spread_percent_of_mean']:.1f} %), shaft power "
             + " / ".join(f"{x:.2f}" for x in ms["CW"]["shaft_power_W_coarse_medium_fine"]) + " W. " + JUDGE.get("mesh", ""))

# ---- convergence ----
uns = [r for r in R["runs"] if not r["converged"]]
lines = []
for r in uns:
    lc = r.get("limit_cycle")
    lines.append(f"`{r['name']}` ({r['iterations']} iterations): band {r['Q_variation_last_iters_percent']:.1f} %, drift {r['Q_drift_percent']:+.1f} %"
                 + (f", limit cycle of about {lc['period_iterations']} iterations, mean over {lc['cycles_averaged']} whole cycles" if lc
                    else ", not tested for a cycle (bare rotor)" if r["case"] == "open"      # post.py tests only runs with a wall
                    else ", no regular cycle"))
N["convergence"] = ("**Convergence.** " + str(len(R["runs"]) - len(uns)) + f" of {len(R['runs'])} runs meet the 'settled' criterion (band of Q over the averaging window under 2 %, "
                    "drift under 1 %). Outside it: " + ("; ".join(lines) if lines else "none") + ". " + JUDGE.get("convergence", ""))

# ---- momentum ----
order = ["ring_ccw_h077", "ring_cw_h077", "ring_ccw_h102", "ring_cw_h102", "ring_ccw_h060", "ring_cw_h060"]
rest = [n for n in DG if n not in order]
N["momentum"] = ("**Momentum diagnosis** (forces of the bodies on the air in the flow direction; full table above, everything in `results.json`).\n\n"
                 + "\n".join("- " + dgline(n) for n in order + sorted(rest) if n in DG) + "\n\n" + JUDGE.get("momentum", ""))
N["cw_thrust"] = JUDGE.get("cw_thrust", "")

# ---- variants ----
vl = []
for (vn, d), v in HV.items():
    if vn in ("ring", "open"):
        continue
    vl.append(f"- {vn} {d} (`{v['run']}`): Q = {v['Q_m3s']:.4f} m3/s = {v['cfm']:.0f} CFM, x {v['Q_over_sharp_ring_same_mesh']:.2f} of the sharp ring on the same mesh; "
              f"shaft {v['shaft_power_W']:.2f} W; rotor thrust {v['rotor_thrust_N']:.3f} N of {'%.3f' % v['total_thrust_N'] if v['total_thrust_N'] is not None else 'n/a'} N total; "
              f"{v['behaves_as'] or ''}; {v['iterations']} iterations, "
              f"{'settled' if v['converged'] else 'outside the settled criterion (band %.1f %%)' % v['Q_variation_last_iters_percent']}")
N["variants"] = ("**Housing variants** (coarse mesh settings, free delivery, one run per variant and direction).\n\n" + "\n".join(vl) + "\n\n"
                 + JUDGE.get("variants", ""))

# ---- closure ----
cl = []
for c in CL:
    cl.append(f"- `{c['run']}` ({c['model']}, {c['iterations']} iterations from `{c['started_from']}`): Q = {c['Q_m3s']:.4f} m3/s ({c['Q_change_percent']:+.1f} %), "
              f"shaft power {c['shaft_power_W']:.2f} W ({c['power_change_percent']:+.1f} %), rotor thrust {c['thrust_N']:.3f} N ({c['thrust_change_percent']:+.1f} %); "
              f"band of Q {c['Q_variation_last_iters_percent']:.1f} %, drift {c['Q_drift_percent']:+.1f} %")
N["closure_detail"] = ("**Closure check** (restarts of the converged k-omega SST field on the coarse mesh).\n\n"
                       + ("\n".join(cl) if cl else "- no closure run was finished") + "\n\n" + JUDGE.get("closure_detail", ""))

# ---- fan curve ----
fl = []
for d in ("CCW", "CW"):
    fl.append(f"- {d}: " + "; ".join(f"{r['back_pressure_Pa']:.1f} Pa: {r['Q_m3s']:.4f} m3/s, {r['shaft_power_W']:.2f} W{'' if r['converged'] else ' (not settled)'}" for r in FC[d]))
gl = []
for d, ops in GR.items():
    gl.append(f"- {d}: " + "; ".join(f"K = {o['K']:.1f}: {o['Q_m3s']:.4f} m3/s = {o['cfm']} CFM at {o['dp_Pa']:.1f} Pa ({100 * o['Q_over_free_delivery']:.0f} % of free delivery)"
                                     + (" [beyond the last CFD point]" if o["extrapolated_beyond_last_point"] else "") for o in ops))
N["fan_curve"] = ("**Fan curve and grille effect** (sharp ring, medium mesh; back pressure = total pressure of the downstream plenum).\n\n" + "\n".join(fl)
                  + f"\n\nSystem curve dp = K rho/2 (Q/A)^2 with A = {R['grille_effect']['area_m2']:.4f} m2 (opening minus hub):\n\n" + "\n".join(gl)
                  + "\n\n" + JUDGE.get("fan_curve", ""))
for k in ("open", "review", "dropped", "headline", "housing", "closure", "grille", "product", "published", "closest", "caveats"):
    N[k] = JUDGE.get(k, "")
json.dump(N, open(f"{HERE}/readme_notes.json", "w"), indent=1)
print("readme_notes.json written:", ", ".join(k for k, v in N.items() if v))
