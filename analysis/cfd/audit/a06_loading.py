#!/usr/bin/env python3
"""Audit step: blade loading sanity from the raw cell values (saved by a05_flow.py): annular averages of the axial and
tangential velocity up- and downstream of the blade row, relative inflow angle against the chord angle of the STL section,
angular-momentum and energy balance against the recorded torque.   Usage: a06_loading.py <run> <omega> [H0]"""
import sys, json, re, numpy as np
run = sys.argv[1]; OMEGA = float(sys.argv[2])
H0 = float(sys.argv[3]) if len(sys.argv) > 3 else {"h077": 0.0768, "h102": 0.1024, "h060": 0.060}[re.search(r"h\d\d\d", run).group(0)]
SCR = "/tmp/claude-0/-home-user-fan-impeller-cad/d0eb70dd-d4d9-5b2f-8575-d0557a7a997d/scratchpad"
d = np.load(f"{SCR}/cells_{run}.npz")
C, V, LV, U, P = d["C"], d["V"], d["LV"], d["U"], d["P"]
RHO = 1.2
r = np.hypot(C[:, 0], C[:, 1]); h = H0 / 2.0**LV
ut = (-C[:, 1] * U[:, 0] + C[:, 0] * U[:, 1]) / np.maximum(r, 1e-9)        # tangential velocity, + = CCW seen from +Z
ur = (C[:, 0] * U[:, 0] + C[:, 1] * U[:, 1]) / np.maximum(r, 1e-9)
sec = json.load(open("/home/user/fan-impeller-cad/analysis/cfd/audit/a03_blade_sections.json"))
sgn = np.sign(OMEGA)
flow_sign = -1.0 if sgn > 0 else 1.0        # CCW: air toward -Z
# stations: just outside the blade row on both sides (free of solid for r > hub), 1.6 mm thick slabs
st = {"zp": (0.0010, 0.0030), "zm": (-0.0375, -0.0350)}       # +Z side (above blades/hub top), -Z side (below blades)
up, dn = ("zp", "zm") if flow_sign < 0 else ("zm", "zp")


def annulus(za, zb, ra, rb):
    lo = np.maximum(C[:, 2] - h / 2, za); hi = np.minimum(C[:, 2] + h / 2, zb)
    w = np.clip(hi - lo, 0, None) / h * V
    sel = (r >= ra) & (r < rb) & (w > 0)
    return sel, w


out = dict(run=run, omega=OMEGA, stations=st, upstream=up, downstream=dn, radial=[])
edges = np.linspace(0.040, 0.1143, 16)
tot = dict(Q_up=0.0, Q_dn=0.0, L_dn=0.0, L_up=0.0, E_dn=0.0, E_up=0.0, Mz_dn=0.0, Mz_up=0.0, Pt_dn=0.0, Pt_up=0.0, Jz_dn=0.0, Jz_up=0.0,
           Fp_dn=0.0, Fp_up=0.0, Qfwd_dn=0.0, Qback_dn=0.0)
for a, b in zip(edges[:-1], edges[1:]):
    row = dict(r_mid_mm=float(0.5e3 * (a + b)))
    for nm, key in ((up, "up"), (dn, "dn")):
        za, zb = st[nm]
        sel, w = annulus(za, zb, a, b)
        ww = w[sel]; A = ww.sum() / (zb - za)
        vz = (U[sel, 2] * ww).sum() / ww.sum(); vt = (ut[sel] * ww).sum() / ww.sum(); vr = (ur[sel] * ww).sum() / ww.sum()
        ps = (P[sel] * ww).sum() / ww.sum()
        # fluxes (per unit thickness -> multiply by 1/(zb-za))
        q = (U[sel, 2] * ww).sum() / (zb - za)
        L = RHO * (r[sel] * ut[sel] * U[sel, 2] * ww).sum() / (zb - za)                      # angular momentum flux through the plane (+z)
        pt = P[sel] + 0.5 * (U[sel] ** 2).sum(axis=1)
        E = RHO * (pt * U[sel, 2] * ww).sum() / (zb - za)                                    # total-pressure (energy) flux, W
        Jz = RHO * (U[sel, 2] ** 2 * ww).sum() / (zb - za)
        Fp = RHO * (P[sel] * ww).sum() / (zb - za)
        row.update({f"area_{key}_cm2": float(A * 1e4), f"Uz_{key}": float(vz), f"Ut_{key}": float(vt), f"Ur_{key}": float(vr), f"p_{key}_Pa": float(ps * RHO),
                    f"ptot_massavg_{key}_Pa": float(RHO * (pt * U[sel, 2] * ww).sum() / (U[sel, 2] * ww).sum())})
        tot[f"Q_{key}"] += q; tot[f"L_{key}"] += L; tot[f"E_{key}"] += E; tot[f"Jz_{key}"] += Jz; tot[f"Fp_{key}"] += Fp
        if key == "dn":
            f = U[sel, 2] * ww / (zb - za) * flow_sign
            tot["Qfwd_dn"] += f[f > 0].sum(); tot["Qback_dn"] += f[f < 0].sum()
    rm = 0.5 * (a + b); Ub = abs(OMEGA) * rm
    row["blade_speed"] = float(Ub)
    vax = abs(row["Uz_up"]); wt = Ub - sgn * row["Ut_up"]            # relative tangential speed of the air against the blade
    row["beta1_rel_inflow_from_plane_deg"] = float(np.degrees(np.arctan2(vax, wt)))
    vax2 = abs(row["Uz_dn"]); wt2 = Ub - sgn * row["Ut_dn"]
    row["beta2_rel_outflow_from_plane_deg"] = float(np.degrees(np.arctan2(vax2, wt2)))
    row["phi_local"] = float(vax / Ub)
    out["radial"].append(row)
out["totals"] = {k: float(v) for k, v in tot.items()}
out["torque_from_angular_momentum_flux_Nm"] = float(abs(tot["L_dn"] - tot["L_up"]))
out["power_from_total_pressure_flux_W"] = float(abs(tot["E_dn"] - tot["E_up"]))
print(f"run {run}: Q_up {tot['Q_up']:.4f}  Q_dn {tot['Q_dn']:.4f} m3/s (r<114.3; stations {st[up]} -> {st[dn]})")
print(f"  downstream plane: forward {tot['Qfwd_dn']:.4f}  back {tot['Qback_dn']:.4f} m3/s")
print(f"  angular momentum flux change -> torque {out['torque_from_angular_momentum_flux_Nm']:.5f} N m   power gain of the air {out['power_from_total_pressure_flux_W']:.3f} W")
print(f"  axial momentum flux (rho Uz^2): up {tot['Jz_up']:.4f} dn {tot['Jz_dn']:.4f} N; pressure force up {tot['Fp_up']:.4f} dn {tot['Fp_dn']:.4f} N")
print("  r_mm  Ublade  Uz_up  Ut_up   p_up   Uz_dn  Ut_dn   p_dn  pt_dn  beta1  beta2  phi   chord_ang  AoA")
for row in out["radial"]:
    rm = row["r_mid_mm"]
    # chord angle interpolated from the STL sections
    rs = sorted(float(k) for k in sec); ca = np.interp(rm, rs, [sec[str(k)]["chord_angle_from_plane_deg"] for k in rs]) if 50 <= rm <= 100 else np.nan
    row["chord_angle_deg"] = float(ca); row["AoA_chord_deg"] = float(ca - row["beta1_rel_inflow_from_plane_deg"]) if sgn > 0 else float(ca - row["beta1_rel_inflow_from_plane_deg"])
    print(f"  {rm:5.1f} {row['blade_speed']:6.2f} {row['Uz_up']:6.2f} {row['Ut_up']:6.2f} {row['p_up_Pa']:6.2f}  {row['Uz_dn']:6.2f} {row['Ut_dn']:6.2f} {row['p_dn_Pa']:6.2f} {row['ptot_massavg_dn_Pa']:6.2f}"
          f"  {row['beta1_rel_inflow_from_plane_deg']:5.1f}  {row['beta2_rel_outflow_from_plane_deg']:5.1f} {row['phi_local']:5.2f}  {ca:6.1f}  {row['AoA_chord_deg']:6.1f}")
json.dump(out, open(f"/home/user/fan-impeller-cad/analysis/cfd/audit/a06_{run}.json", "w"), indent=1)
