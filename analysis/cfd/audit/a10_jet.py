#!/usr/bin/env python3
"""Audit step: what an anemometer would read in the discharge jet (ring_ccw_h077), and what 'velocity x opening area' gives.
Circumferential means of the axial velocity from the raw cell values in slabs downstream of the opening (-Z side)."""
import numpy as np, json
SCR = "/tmp/claude-0/-home-user-fan-impeller-cad/d0eb70dd-d4d9-5b2f-8575-d0557a7a997d/scratchpad"
run = "ring_ccw_h077"; H0 = 0.0768; CFM = 2118.88
d = np.load(f"{SCR}/cells_{run}.npz"); C, V, LV, U = d["C"], d["V"], d["LV"], d["U"]
r = np.hypot(C[:, 0], C[:, 1]); h = H0 / 2.0**LV
A_ring = np.pi * 0.1143**2
out = {}
for nm, (za, zb) in {"5 mm outside the exit (z -47.5..-42.5 mm)": (-0.0475, -0.0425), "50 mm outside (z -95..-85 mm)": (-0.095, -0.085),
                     "150 mm outside (z -200..-180 mm)": (-0.200, -0.180), "300 mm outside (z -350..-330 mm)": (-0.350, -0.330)}.items():
    lo = np.maximum(C[:, 2] - h / 2, za); hi = np.minimum(C[:, 2] + h / 2, zb)
    w = np.clip(hi - lo, 0, None) / h * V
    edges = np.linspace(0, 0.30, 31); prof = []
    for a, b in zip(edges[:-1], edges[1:]):
        s = (r >= a) & (r < b) & (w > 0)
        prof.append((-U[s, 2] * w[s]).sum() / w[s].sum() if s.any() else np.nan)
    prof = np.array(prof); rm = 0.5 * (edges[1:] + edges[:-1]); dA = np.pi * (edges[1:]**2 - edges[:-1]**2)
    s = (w > 0) & (r < 0.5)
    fwd = float((np.maximum(-U[s, 2], 0) * w[s]).sum() / (zb - za)); net = float((-U[s, 2] * w[s]).sum() / (zb - za))
    core = (rm > 0.05) & (rm < 0.085)
    vcore = float((prof[core] * dA[core]).sum() / dA[core].sum())
    out[nm] = dict(peak_circumferential_mean_m_s=float(np.nanmax(prof)), r_of_peak_mm=float(rm[np.nanargmax(prof)] * 1e3),
                   max_local_axial_velocity_m_s=float((-U[s, 2]).max()), mean_r50_85mm_m_s=vcore,
                   forward_flow_r_lt_0p5_m3s=fwd, forward_flow_cfm=fwd * CFM, net_flow_r_lt_0p5_m3s=net,
                   peak_times_ring_area_cfm=float(np.nanmax(prof) * A_ring * CFM), core_mean_times_ring_area_cfm=float(vcore * A_ring * CFM),
                   profile_r_mm_Uax=[[float(a * 1e3), float(b)] for a, b in zip(rm, prof)][:16])
    print(f"{nm}: peak circ.-mean {np.nanmax(prof):.2f} m/s at r={rm[np.nanargmax(prof)]*1e3:.0f} mm, mean over r 50..85 mm {vcore:.2f} m/s, local max {(-U[s,2]).max():.2f} m/s; "
          f"forward flow in the jet (with entrained air) {fwd:.4f} m3/s = {fwd*CFM:.0f} CFM; velocity x 9 in opening area: {vcore*A_ring*CFM:.0f} (core mean) / {np.nanmax(prof)*A_ring*CFM:.0f} (peak) CFM per impeller")
json.dump(out, open("a10_jet_ring_ccw_h077.json", "w"), indent=1)
