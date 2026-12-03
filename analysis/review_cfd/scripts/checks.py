#!/usr/bin/env python3
"""Independent checks of one reconstructed run (reads the binary mesh and fields directly, no OpenFOAM utilities).

    checks.py recon/ring_ccw_h077 [--geom]      -> checks/<run>.json and a printed digest

Conventions: n = +Z for all plane quantities.  Q_z(z0) = volume flux in +Z direction through the staircase of internal
faces that separates the cells with centre below z0 from those above (exact sum of the solver's face fluxes phi).
M_z(z0) = rho * sum(phi * Uz_face) + rho * sum(p_face * Sf_z) over the same faces (momentum + pressure "thrust function").
Forces: pressure only, rho * sum(p_owner * Sf) = force of the FLUID on the patch (patch normals point out of the fluid).
"""
import json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from foamread import Mesh

RHO, OMEGA = 1.20, 1250.0 * 2 * np.pi / 60
R_RING, R_TIP, Z_HI, Z_LO = 0.1143, 0.1054, 0.005, -0.040
case = sys.argv[1].rstrip("/")
GEOM = "--geom" in sys.argv
run = os.path.basename(case)
times = sorted((float(t), t) for t in os.listdir(case) if re.fullmatch(r"[0-9.]+", t) and float(t) > 0)
T = times[-1][1]
m = Mesh(case)
p, pb = m.vol_scalar(T, "p"); U, Ub = m.vol_vector(T, "U"); phi, phib = m.surface_scalar(T, "phi")
mrf = open(os.path.join(case, "constant", "MRFProperties")).read()
omega = float(re.search(r"omega\s+([-0-9.eE+]+)", mrf).group(1))
C, V, own, nei, nif = m.C, m.V, m.owner, m.neigh, m.nif
rc = np.hypot(C[:, 0], C[:, 1])
out = {"run": run, "time": T, "omega": omega, "cells": int(m.nc)}

# ---------------- boundary fluxes (last iteration) ----------------
out["phi_patch_sum_m3s"] = {k: float(np.sum(v[1])) for k, v in phib.items() if v[1] is not None}
for k in ("plenumMinus", "plenumPlus"):
    v = phib[k][1]
    out[f"{k}_outflow_m3s"] = float(v[v > 0].sum()); out[f"{k}_inflow_m3s"] = float(v[v < 0].sum())
# continuity error of the saved flux field
div = np.bincount(own[:nif], phi, m.nc) - np.bincount(nei, phi, m.nc)
for k, (s, n) in m.patches.items():
    if phib[k][1] is not None:
        div += np.bincount(own[s:s + n], phib[k][1], m.nc)
out["continuity_sum_abs_div_m3s"] = float(np.abs(div).sum()); out["continuity_max_abs_div_m3s"] = float(np.abs(div).max())

# ---------------- wall closed? ----------------
inslab = (C[:, 2] > Z_LO + 0.002) & (C[:, 2] < Z_HI - 0.002) & (rc > R_RING + 0.002)
out["cells_inside_wall_slab_outside_ring"] = int(inslab.sum())
s, n = m.patches["baffleWall"]
zw = m.Cf[s:s + n, 2]
out["baffleWall_face_z_values_mm"] = {"near_+5": int((np.abs(zw - Z_HI) < 0.001).sum()), "near_-40": int((np.abs(zw - Z_LO) < 0.001).sum()),
                                      "elsewhere": int(((np.abs(zw - Z_HI) >= 0.001) & (np.abs(zw - Z_LO) >= 0.001)).sum()),
                                      "min": float(zw.min() * 1e3), "max": float(zw.max() * 1e3)}

Uf_i = 0.5 * (U[own[:nif]] + U[nei]); pf_i = 0.5 * (p[own[:nif]] + p[nei])
rf_i = np.hypot(m.Cf[:nif, 0], m.Cf[:nif, 1])
zo, zn = C[own[:nif], 2], C[nei, 2]
tors_i = m.Cf[:nif, 0] * Uf_i[:, 1] - m.Cf[:nif, 1] * Uf_i[:, 0]           # r * U_theta


def plane(z0, rmax=None):
    sel = (zo - z0) * (zn - z0) < 0
    if rmax is not None:
        sel &= rf_i < rmax
    sg = np.where(zn[sel] > zo[sel], 1.0, -1.0)
    f = sg * phi[sel]; r = rf_i[sel]
    d = {"z_mm": z0 * 1e3, "Q": float(f.sum()), "Q_pos": float(f[f > 0].sum()), "Q_neg": float(f[f < 0].sum()),
         "Q_r_gt_ring": float(f[r > R_RING + 1e-4].sum()), "n_faces_r_gt_ring": int((r > R_RING + 1e-4).sum()),
         "mom": float(RHO * (f * Uf_i[sel, 2]).sum()), "pres": float(RHO * (pf_i[sel] * sg * m.Sf[:nif][sel, 2]).sum()),
         "ang": float(RHO * (f * tors_i[sel]).sum()),
         "Ptot_flux_W": float(RHO * (f * (pf_i[sel] + 0.5 * (Uf_i[sel] ** 2).sum(1))).sum()),
         "KEax_flux_W": float(RHO * (f * 0.5 * Uf_i[sel, 2] ** 2).sum())}
    d["M"] = d["mom"] + d["pres"]
    # radius that contains 50 % / 90 % of the dominant-direction flux; area-mean radial velocity sign of that flux
    main = f if abs(d["Q_pos"]) >= abs(d["Q_neg"]) else -f
    k = np.argsort(r); cs = np.cumsum(np.clip(main[k], 0, None))
    if cs[-1] > 0:
        d["r50_mm"] = float(r[k][np.searchsorted(cs, 0.5 * cs[-1])] * 1e3); d["r90_mm"] = float(r[k][np.searchsorted(cs, 0.9 * cs[-1])] * 1e3)
    return d, sel, sg


out["planes"] = []
zlist = [0.60, 0.40, 0.305, 0.205, 0.105, 0.055, 0.030, 0.012, 0.0041, -0.0005, -0.010, -0.018, -0.026, -0.0345,
         -0.0391, -0.047, -0.065, -0.090, -0.140, -0.240, -0.340, -0.440, -0.640]
for z0 in zlist:
    d, sel, sg = plane(z0)
    out["planes"].append(d)

# radial profile of the exact face flux at the two ends of the ring and at mid rotor
prof = {}
for z0 in (0.0041, -0.018, -0.0391):
    d, sel, sg = plane(z0)
    f = sg * phi[sel]; r = rf_i[sel]
    edges = np.array([0, 0.040, 0.050, 0.060, 0.070, 0.080, 0.090, 0.100, 0.1054, 0.110, 0.1143, 0.2])
    h = np.histogram(r, edges, weights=f)[0]
    prof[f"{z0*1e3:.1f}"] = {"r_edges_mm": (edges * 1e3).tolist(), "Q_bins": h.tolist()}
out["ring_flux_profile"] = prof

# ---------------- pressure forces on the patches ----------------
F = {}
for k, (s, n) in m.patches.items():
    if not k.startswith(("rotor", "baffle")):
        continue
    Sf = m.Sf[s:s + n]; pw = p[own[s:s + n]]; cf = m.Cf[s:s + n]
    f = RHO * pw[:, None] * Sf
    F[k] = {"Fz": float(f[:, 2].sum()), "Mz": float((cf[:, 0] * f[:, 1] - cf[:, 1] * f[:, 0]).sum()),
            "area": float(np.linalg.norm(Sf, axis=1).sum()), "nfaces": int(n)}
    if k.startswith("baffle"):
        nz = Sf[:, 2] / np.linalg.norm(Sf, axis=1)
        rr = np.hypot(cf[:, 0], cf[:, 1])
        # patch normal points out of the fluid: the +Z face of the wall (fluid above) has normal -Z
        up = nz < -0.7; dn = nz > 0.7; bore = ~up & ~dn
        F[k].update({"Fz_face_at_z+5": float(f[up, 2].sum()), "Fz_face_at_z-40": float(f[dn, 2].sum()), "Fz_bore": float(f[bore, 2].sum()),
                     "p_mean_face_z+5_Pa": float(RHO * (pw[up] * np.abs(Sf[up, 2])).sum() / max(np.abs(Sf[up, 2]).sum(), 1e-30)),
                     "p_mean_face_z-40_Pa": float(RHO * (pw[dn] * np.abs(Sf[dn, 2])).sum() / max(np.abs(Sf[dn, 2]).sum(), 1e-30)),
                     "area_face_z+5": float(np.abs(Sf[up, 2]).sum()), "area_face_z-40": float(np.abs(Sf[dn, 2]).sum())})
        if k == "baffleRing":
            F[k]["p_mean_bore_Pa"] = float(RHO * (pw[bore] * np.linalg.norm(Sf[bore], axis=1)).sum() / np.linalg.norm(Sf[bore], axis=1).sum())
            F[k]["bore_area"] = float(np.linalg.norm(Sf[bore], axis=1).sum())
out["pressure_forces"] = F
out["Fz_rotor_pressure_N"] = sum(v["Fz"] for k, v in F.items() if k.startswith("rotor"))
out["Mz_rotor_pressure_Nm"] = sum(v["Mz"] for k, v in F.items() if k.startswith("rotor"))
out["Fz_baffle_pressure_N"] = sum(v["Fz"] for k, v in F.items() if k.startswith("baffle"))
out["shaft_power_pressure_W"] = -out["Mz_rotor_pressure_Nm"] * omega

# ---------------- rotor wall velocity, MRF zone ----------------
zone = np.zeros(m.nc, bool); zone[m.zones["rotorZone"]] = True
out["mrf_zone"] = {"cells": int(zone.sum()), "r_max_cell_centre_mm": float(rc[zone].max() * 1e3),
                   "z_min_mm": float(C[zone, 2].min() * 1e3), "z_max_mm": float(C[zone, 2].max() * 1e3), "volume_m3": float(V[zone].sum())}
for k, (s, n) in m.patches.items():
    if k.startswith(("rotor", "baffle")):
        out["mrf_zone"][f"{k}_faces_with_owner_in_zone"] = [int(zone[own[s:s + n]].sum()), int(n)]
    if k.startswith("rotor") and Ub[k][1] is not None:
        cf = m.Cf[s:s + n]; ub = Ub[k][1]
        ue = omega * np.c_[-cf[:, 1], cf[:, 0], 0 * cf[:, 0]]
        out["mrf_zone"][f"{k}_wall_velocity_max_dev_from_omega_x_r_ms"] = float(np.abs(ub - ue).max())
        out["mrf_zone"][f"{k}_wall_speed_max_ms"] = float(np.linalg.norm(ub, axis=1).max())

# ---------------- geometry fidelity ----------------
if GEOM:
    from scipy.spatial import cKDTree
    g = {}
    s, n = m.patches["rotorBlades"]
    fl = np.concatenate([m.f_lab[m.f_off[i]:m.f_off[i + 1]] for i in range(s, s + n)])
    pts = m.points[np.unique(fl)]
    rp = np.hypot(pts[:, 0], pts[:, 1])
    g["blade_patch_r_max_mm"] = float(rp.max() * 1e3); g["blade_patch_r_min_mm"] = float(rp.min() * 1e3)
    g["blade_patch_z_min_mm"] = float(pts[:, 2].min() * 1e3); g["blade_patch_z_max_mm"] = float(pts[:, 2].max() * 1e3)
    g["blade_patch_area_m2"] = float(m.magSf[s:s + n].sum())
    a = np.sqrt(m.magSf[s:s + n]); g["blade_face_size_mm_p5_p50_p95"] = [float(x * 1e3) for x in np.percentile(a, [5, 50, 95])]
    cf = m.Cf[s:s + n]; nn = m.Sf[s:s + n] / m.magSf[s:s + n, None]          # normal: out of the fluid = into the blade
    tree = cKDTree(cf)
    best = np.full(n, np.nan)
    for t in (0.0012, 0.0018, 0.0024):
        dd, j = tree.query(cf + nn * t, k=1)
        th = np.einsum("ij,ij->i", cf[j] - cf, nn)
        lat = np.linalg.norm((cf[j] - cf) - th[:, None] * nn, axis=1)
        ok = (np.einsum("ij,ij->i", nn[j], nn) < -0.7) & (lat < 0.0007) & (th > 0.0003)
        best = np.where(np.isnan(best) & ok, th, best)
    rf = np.hypot(cf[:, 0], cf[:, 1])
    # only faces of the two broad sides (normal mostly axial/tangential), away from edges
    g["blade_thickness_mm_p5_p50_p95"] = [float(x * 1e3) for x in np.nanpercentile(best, [5, 50, 95])]
    g["blade_faces_without_opposite_face_percent"] = float(100 * np.isnan(best).mean())
    for lo, hi in ((0.045, 0.060), (0.070, 0.085), (0.095, 0.104)):
        sel = (rf > lo) & (rf < hi)
        g[f"blade_thickness_median_mm_r{int(lo*1e3)}-{int(hi*1e3)}"] = float(np.nanmedian(best[sel]) * 1e3)
    # closedness of the rotor surface in the mesh, and the solid volume it encloses
    Ssum = np.zeros(3); vol = 0.0; area = 0.0
    for k in ("rotorBlades", "rotorHub", "rotorCap"):
        s2, n2 = m.patches[k]
        Ssum += m.Sf[s2:s2 + n2].sum(0); vol += float(np.einsum("ij,ij->", m.Cf[s2:s2 + n2], m.Sf[s2:s2 + n2])) / 3.0
        area += float(m.magSf[s2:s2 + n2].sum())
    g["rotor_surface_sum_of_area_vectors_m2"] = Ssum.tolist(); g["rotor_surface_area_m2"] = area
    g["rotor_solid_volume_enclosed_m3"] = vol               # normals point into the solid -> positive
    # tip gap resolution: cells between tip radius and ring, in the blade z range
    sel = (rc > R_TIP + 0.0005) & (rc < R_RING - 0.0005) & (C[:, 2] > -0.034) & (C[:, 2] < -0.002)
    g["tip_gap_cell_size_mm_p5_p50_p95"] = [float(x * 1e3) for x in np.percentile(V[sel] ** (1 / 3), [5, 50, 95])]
    g["tip_gap_cells"] = int(sel.sum())
    out["geometry"] = g

os.makedirs("checks", exist_ok=True)
json.dump(out, open(f"checks/{run}.json", "w"), indent=1)

# ---------------- digest ----------------
print(f"== {run}  t={T}  omega={omega:.3f}  cells={m.nc}")
print("  phi patch sums:", {k: round(v, 6) for k, v in out["phi_patch_sum_m3s"].items() if abs(v) > 0})
print(f"  plenumMinus out/in {out['plenumMinus_outflow_m3s']:.5f}/{out['plenumMinus_inflow_m3s']:.5f}   plenumPlus out/in {out['plenumPlus_outflow_m3s']:.5f}/{out['plenumPlus_inflow_m3s']:.5f}")
print(f"  continuity: sum|div| {out['continuity_sum_abs_div_m3s']:.3e}  max {out['continuity_max_abs_div_m3s']:.3e}")
print(f"  cells inside wall slab outside ring: {out['cells_inside_wall_slab_outside_ring']}   baffleWall faces z: {out['baffleWall_face_z_values_mm']}")
print("  z_mm      Q        Q_pos     Q_neg    Q(r>ring)  mom_N    pres_N   M_N      ang_Nm    Ptot_W   r50   r90")
for d in out["planes"]:
    print(f"  {d['z_mm']:7.1f} {d['Q']:9.5f} {d['Q_pos']:9.5f} {d['Q_neg']:9.5f} {d['Q_r_gt_ring']:9.5f} {d['mom']:8.4f} {d['pres']:8.4f} {d['M']:8.4f} {d['ang']:9.5f} {d['Ptot_flux_W']:8.4f} {d.get('r50_mm', float('nan')):5.0f} {d.get('r90_mm', float('nan')):5.0f}")
for z, pr in prof.items():
    print(f"  flux by radius bins at z={z} mm (edges {pr['r_edges_mm']}):\n     " + " ".join(f"{x:8.5f}" for x in pr["Q_bins"]))
for k, v in F.items():
    print(f"  F[{k}] " + " ".join(f"{a}={b:.5g}" for a, b in v.items()))
print(f"  rotor pressure Fz {out['Fz_rotor_pressure_N']:.4f} N, Mz {out['Mz_rotor_pressure_Nm']:.5f} Nm, power(p) {out['shaft_power_pressure_W']:.3f} W; baffle Fz {out['Fz_baffle_pressure_N']:.4f} N")
print("  mrf:", out["mrf_zone"])
if GEOM:
    print("  geometry:", json.dumps(out["geometry"]))
