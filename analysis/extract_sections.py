#!/usr/bin/env python3
"""Cylindrical blade sections of the delivered fan for the airflow analysis -> analysis/sections.json.

Each section is the cut of the blade MID-surface with the cylinder of radius r about the fan axis, unrolled
to the plane (u = r * theta, z).  theta increases counter-clockwise seen from +Z (+Z = out of the closed hub
face; the cup opens toward -Z, which is the motor side)."""
import json, math, os, sys
import numpy as np
from shapely.geometry import Polygon
import shapely

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "model")); sys.path.insert(0, os.path.join(ROOT, "deliverables"))
import fanmodel as fm, cad, round_rim as rr, build_cad as bc

p = fm.load_params(os.path.join(ROOT, "deliverables", "fan_params.json"))
blade = fm.Blade(cad._no_azimuth(p))
rr.OUTLINE_GROW = bc.EDGE["outline_compensation"]
c, _, _ = rr.smooth_outline(blade, n=2000)                    # the outline used by the CAD (pattern x, y)
poly = Polygon(c)
xs = np.linspace(c[:, 0].min(), c[:, 0].max(), 1201)
ys = np.linspace(c[:, 1].min(), c[:, 1].max(), 1501)
X, Y = np.meshgrid(xs, ys, indexing="ij")
S, _, _, _ = blade.eval(X.ravel(), Y.ravel())
S = S.reshape(len(xs), len(ys), 3)
Rg = np.hypot(S[..., 0], S[..., 1])
inside = shapely.contains_xy(poly, X.ravel(), Y.ravel()).reshape(X.shape)
h = p["hub"]
r_hub = float(fm.hub_outer_radius(p, -0.6 * abs(h["z_bottom"])))
r_tip = float(Rg[inside].max())
out = {"units": "mm, degrees", "n_blades": int(p["global"]["n_blades"]), "r_hub_wall": r_hub, "r_tip": r_tip,
       "hub_z_top": 0.0, "hub_z_bottom": float(h["z_bottom"]), "thickness_root": p["blade"]["thickness"],
       "thickness_tip": p["blade"]["thickness_tip"],
       "conventions": {"z": "+Z out of the closed hub face; the cup opens toward -Z (motor side)",
                       "theta": "counter-clockwise seen from +Z", "u": "r * theta, so +u is the ccw direction",
                       "camber": "x_c from the LOW-z edge (0) to the HIGH-z edge (1) along the chord; "
                                 "y_c / chord = offset of the mid-surface from the chord line, positive on the "
                                 "side of the chord normal that has a +Z component",
                       "pitch_deg": "angle of the chord line above the plane of rotation"},
       "sections": []}
for r in np.linspace(r_hub + 2.0, r_tip - 1.5, 18):
    pts = []
    for i in range(len(xs)):
        row = Rg[i]
        k = np.where((row[:-1] - r) * (row[1:] - r) <= 0)[0]
        for j in k:
            t = (r - row[j]) / (row[j + 1] - row[j] + 1e-15)
            y = ys[j] + t * (ys[j + 1] - ys[j])
            if poly.contains(shapely.Point(xs[i], y)):
                pts.append(S[i, j] + t * (S[i, j + 1] - S[i, j]))
    P = np.array(pts)
    th = np.unwrap(np.arctan2(P[:, 1], P[:, 0]))
    o = np.argsort(th); th, z = th[o], P[o, 2]
    u = r * (th - th[0])
    lo_first = z[0] < z[-1]                                    # is the cw end the low-z end?
    if not lo_first:
        u, z = (u[-1] - u)[::-1], z[::-1]
    du, dz = u[-1] - u[0], z[-1] - z[0]
    chord = math.hypot(du, dz)
    t_hat = np.array([du, dz]) / chord
    n_hat = np.array([-t_hat[1], t_hat[0]])
    if n_hat[1] < 0:
        n_hat = -n_hat
    rel = np.column_stack([u - u[0], z - z[0]])
    xc = rel @ t_hat / chord
    yc = rel @ n_hat / chord
    g = np.linspace(0, 1, 41)
    ycg = np.interp(g, xc, yc)
    frac = (r - r_hub) / (r_tip - r_hub)
    thick = p["blade"]["thickness"] + (p["blade"]["thickness_tip"] - p["blade"]["thickness"]) * min(1.0, max(0.0, frac))
    out["sections"].append({
        "r": float(r), "chord": chord, "pitch_deg": math.degrees(math.atan2(abs(dz), abs(du))),
        "low_edge_is": "cw" if lo_first else "ccw", "z_low_edge": float(z[0]), "z_high_edge": float(z[-1]),
        "theta_span_deg": math.degrees(abs(th[-1] - th[0])), "solidity": out["n_blades"] * chord / (2 * math.pi * r),
        "thickness": thick, "camber_x_c": g.tolist(), "camber_y_c": ycg.tolist(),
        "max_camber_frac": float(ycg[np.argmax(np.abs(ycg))]), "max_camber_at_x_c": float(g[np.argmax(np.abs(ycg))])})
json.dump(out, open(os.path.join(ROOT, "analysis", "sections.json"), "w"), indent=1)
print("r_hub %.2f r_tip %.2f" % (r_hub, r_tip))
for s in out["sections"]:
    print("r %6.1f chord %5.1f pitch %5.1f low=%s z %6.1f..%6.1f solidity %.2f camber %+.3f at %.2f  (y_c at .1/.3/.5/.7/.9: %s)" % (
        s["r"], s["chord"], s["pitch_deg"], s["low_edge_is"], s["z_low_edge"], s["z_high_edge"], s["solidity"],
        s["max_camber_frac"], s["max_camber_at_x_c"], " ".join("%+.3f" % s["camber_y_c"][i] for i in (4, 12, 20, 28, 36))))
