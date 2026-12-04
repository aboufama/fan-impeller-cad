#!/usr/bin/env python3
"""Audit step: order-of-magnitude bounds that do not use the CFD flow rate.
 (1) local pitch of the blade SURFACE of deliverables/fan.stl against radius (area-weighted slope dz/ds of the faces);
     flow at which the relative inflow is parallel to the MEAN blade surface: Q0 = integral Omega r tan(pitch) 2 pi r dr
     (a flat blade does no work there; a cambered blade still does, so this is an indicator, not a bound)
 (2) momentum theory: flow that goes with the recorded rotor thrust; thrust and minimum air power the published flow would need."""
import numpy as np, trimesh, json
OMEGA = 130.899694; RHO = 1.2; CFM = 2118.88
m = trimesh.load("/home/user/fan-impeller-cad/deliverables/fan.stl", process=False)
c = m.triangles_center; n = m.face_normals; a = m.area_faces
r = np.hypot(c[:, 0], c[:, 1])
et = np.c_[-c[:, 1], c[:, 0]] / r[:, None]; er = np.c_[c[:, 0], c[:, 1]] / r[:, None]
nt = (n[:, :2] * et).sum(axis=1); nr = (n[:, :2] * er).sum(axis=1); nz = n[:, 2]
ok = (r > 40.5) & (np.abs(nz) > 0.3) & (np.abs(nr) < 0.5)          # the two broad faces of the blades, not the edges
slope = -nt / nz                                                     # dz/ds with s = r*theta (surface z = f(s))
edges = np.arange(42.5, 107.5, 5.0)
rows = []; Q0 = 0.0; Q0med = 0.0
for lo, hi in zip(edges[:-1], edges[1:]):
    s = ok & (r >= lo) & (r < hi)
    w = a[s]; ang = np.degrees(np.arctan(slope[s]))
    mean = float((ang * w).sum() / w.sum())
    o = np.argsort(ang); med = float(ang[o][np.searchsorted(np.cumsum(w[o]) / w.sum(), 0.5)])
    # covered fraction of the circumference (blade area of ONE side projected on the plane / annulus area)
    cover = float((np.abs(nz[s]) * w).sum() / 2 / (np.pi * (hi**2 - lo**2)))
    rm = 0.5e-3 * (lo + hi)
    dQ = OMEGA * rm * np.tan(np.radians(mean)) * np.pi * ((hi * 1e-3)**2 - (lo * 1e-3)**2)
    Q0 += dQ
    rows.append(dict(r_mm=[float(lo), float(hi)], mean_pitch_deg=mean, median_pitch_deg=med, projected_coverage=cover,
                     axial_velocity_parallel_to_mean_surface_m_s=float(OMEGA * rm * np.tan(np.radians(mean)))))
    print(f"r {lo:5.1f}-{hi:5.1f} mm: surface pitch mean {mean:5.1f} deg, median {med:5.1f} deg, projected coverage {cover:4.2f}, Vax parallel to the mean surface {rows[-1]['axial_velocity_parallel_to_mean_surface_m_s']:.2f} m/s")
# tip strip 102.5..105.4
res = dict(pitch_by_radius=rows, flow_with_inflow_parallel_to_mean_blade_surface_m3s_r42p5_to_102p5=float(Q0), flow_with_inflow_parallel_to_mean_blade_surface_cfm=float(Q0 * CFM))
print(f"flow with the inflow parallel to the mean blade surface (r 42.5..102.5 mm; a flat blade would do no work there, a cambered one still does): {Q0:.4f} m3/s = {Q0*CFM:.0f} CFM")
A_disc = np.pi * 0.1054**2; A_ring = np.pi * 0.1143**2; A_ann = np.pi * (0.1054**2 - 0.040**2)
T = 0.429; P = 2.78; Q = 0.0831
vi = np.sqrt(T / (2 * RHO * A_disc))
res["momentum_theory"] = dict(
    thrust_N=T, disc_area_m2=float(A_disc), ring_area_m2=float(A_ring), annulus_area_m2=float(A_ann),
    free_propeller_Q_from_thrust_m3s=float(A_disc * vi), free_propeller_Q_cfm=float(A_disc * vi * CFM),
    filled_ring_jet_Q_from_thrust_m3s=float(np.sqrt(T * A_ring / RHO)), filled_ring_jet_Q_cfm=float(np.sqrt(T * A_ring / RHO) * CFM),
    cfd_Q_m3s=Q, cfd_mean_velocity_in_ring_m_s=float(Q / A_ring), cfd_mean_velocity_in_annulus_m_s=float(Q / A_ann),
    flow_coefficient_Q_over_Aann_Utip=float(Q / A_ann / (OMEGA * 0.1054)),
    thrust_coefficient_T_over_rho_n2_D4=float(T / (RHO * (1250 / 60)**2 * 0.2108**4)),
    ideal_induced_power_W=float(T * vi), figure_of_merit=float(T * vi / P))
Qp = 870 / 2 / CFM
res["published"] = dict(Q_per_impeller_m3s=float(Qp), mean_velocity_in_9in_ring_m_s=float(Qp / A_ring), mean_velocity_in_blade_annulus_m_s=float(Qp / A_ann),
                        flow_coefficient=float(Qp / A_ann / (OMEGA * 0.1054)),
                        thrust_needed_filled_ring_jet_N=float(RHO * Qp**2 / A_ring), thrust_needed_free_propeller_N=float(2 * RHO * Qp**2 / A_disc),
                        min_air_power_filled_ring_jet_W=float(0.5 * RHO * Qp**3 / A_ring**2),
                        rpm_needed_if_Q_scales_with_speed=float(1250 * Qp / Q))
print(json.dumps({k: res[k] for k in ("momentum_theory", "published")}, indent=1))
json.dump(res, open("a09_pitch_bounds.json", "w"), indent=1)
