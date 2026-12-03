#!/usr/bin/env python3
"""Fill the text blocks of README.md (Result, Details, Caveats) from results.json.  Run after finalize.py,
readme_judgements.py and readme_notes.py.

The numbers come from results.json (the reviewed values of the sharp ring from its key independent_review, which finalize.py
copies from analysis/review_cfd/result.json); the judgements (NOTES below) are hand-written in readme_judgements.py.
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
NOTES = json.load(open(f"{HERE}/readme_notes.json")) if os.path.exists(f"{HERE}/readme_notes.json") else {}
RVR = (R.get("independent_review") or {}).get("sharp_ring_free_delivery") or {}
CFM = 2118.88


def est(case, d, bold=True):
    e = BE.get((case, d))
    if not e:
        return None
    b = "**" if bold else ""
    # printed with the decimals that results.json stores (4 / 2 / 3): one decimal less would round a rounded number
    # (rotor thrust 0.1554 N -> 0.155 -> "0.15", duct 0.35502 N -> 0.355 -> "0.35", Q_high 0.09055 -> 0.0905 -> "0.090")
    return (f"{b}{e['Q_m3s_best']:.4f} m3/s = {e['cfm_best']} CFM{b} (low {e['Q_m3s_low']:.4f} / high {e['Q_m3s_high']:.4f} m3/s, "
            f"{e['cfm_low']} ... {e['cfm_high']} CFM), air toward {e['air_moves_toward']}, shaft power {e['shaft_power_W']:.2f} W, "
            f"axial thrust on the rotor {e['thrust_N']:.3f} N")


def rev(d):
    v = RVR.get(d)
    if not v:
        return None
    return (f"**{v['Q_m3s_best']:.4g} m3/s = {v['cfm_best']} CFM** (low {v['Q_m3s_low']:.3f} / high {v['Q_m3s_high']:.3f} m3/s, "
            f"{v['cfm_low']} ... {v['cfm_high']} CFM), air toward {v['air_moves_toward']}, shaft power {v['shaft_power_W']:.1f} W, "
            f"axial thrust on the rotor {v['thrust_N']:.2f} N")


def var(vn, d):
    v = HV.get((vn, d))
    if not v or v["Q_over_sharp_ring_same_mesh"] is None:
        return None
    return (f"{d} {v['Q_m3s']:.4f} m3/s ({v['cfm']:.0f} CFM, x {v['Q_over_sharp_ring_same_mesh']:.2f} of the sharp ring, "
            f"{v['shaft_power_W']:.2f} W{'' if v['converged'] else ', not settled'})")


res = []
res.append("All numbers are for ONE impeller at 1250 rpm, rho = 1.20 kg/m3, free delivery unless a back pressure is given.\n")
res.append("| case | rotation | best estimate |\n|---|---|---|")
for d in ("CCW", "CW"):
    if rev(d):
        res.append(f"| ring (sharp 9 in opening in a wall), **independent review: the value to quote** | {d} | {rev(d)} |")
for case, label in (("ring", "ring (sharp 9 in opening in a wall), this study: mean of the three meshes"),
                    ("open", "open (bare rotor; flow through the disc r <= 105.4 mm)"),
                    ("ringR", "ringR (9 in opening, lips rounded r = 15 mm), coarse mesh"),
                    ("ring250", "ring250 (sharp 250 mm opening), coarse mesh"),
                    ("duct", "duct (216.8 mm bore, 3 mm tip gap, 85 mm long, rounded lips), coarse mesh")):
    for d in ("CCW", "CW"):
        if est(case, d):
            res.append(f"| {label} | {d} | {est(case, d, bold=not (case == 'ring' and RVR))} |")
res.append("")
if RVR:
    res.append("The first two rows are the values of the independent review (`analysis/review_cfd/result.json`); all other rows are this study's own "
               "estimates with their error budget (`results.json`). The housing variants and the bare rotor were not reviewed.\n")
for k in ("headline", "housing", "closure", "grille", "product", "published", "closest"):
    if NOTES.get(k):
        res.append(NOTES[k] + "\n")

det = []
for k in ("mesh", "convergence", "momentum", "cw_thrust", "variants", "closure_detail", "fan_curve", "open", "review", "dropped"):
    if NOTES.get(k):
        det.append(NOTES[k] + "\n")

cav = [NOTES.get("caveats", "")]

s = open(f"{CFD}/README.md").read()
for tag, txt in (("RESULT", "\n".join(res)), ("DETAILS", "\n".join(det)), ("CAVEATS", "\n".join(cav))):
    a, b = f"<!-- {tag}-BEGIN -->", f"<!-- {tag}-END -->"
    if f"@@{tag}@@" in s:
        s = s.replace(f"@@{tag}@@", f"{a}\n{b}")
    s = s[:s.index(a) + len(a)] + "\n" + txt.strip() + "\n" + s[s.index(b):]
open(f"{CFD}/README.md", "w").write(s)
print("README.md filled;", "placeholders left:", s.count("@@"))
