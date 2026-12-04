#!/usr/bin/env python3
"""Audit step: meshed rotor patch against deliverables/fan.stl: distance (same hand vs mirrored), thickness kept,
cell sizes on the blade and in the tip gap, MRF interface shape.  Usage: a04_mesh_vs_stl.py [mesh_h077]"""
import sys, json, numpy as np, trimesh
from scipy.spatial import cKDTree
sys.path.insert(0, "/home/user/fan-impeller-cad/analysis/cfd/audit")
from foamio import Mesh
CFD = "/home/user/fan-impeller-cad/analysis/cfd"
mesh = sys.argv[1] if len(sys.argv) > 1 else "mesh_h077"
H0 = {"mesh_h077": 0.0768, "mesh_h102": 0.1024, "mesh_h060": 0.060}[mesh]
stl = trimesh.load("/home/user/fan-impeller-cad/deliverables/fan.stl", process=False)
# dense sample of the STL surface (mm -> m): vertices + centroids
S = np.vstack([stl.vertices, stl.triangles_center]) * 1e-3
Sn = np.vstack([np.zeros_like(stl.vertices), stl.face_normals])
tree = cKDTree(S)
treeM = cKDTree(S * np.array([-1, 1, 1]))          # mirrored hand (x -> -x)
bc, bn, ba, blev = [], [], [], []
iface = []
gap = []
lev_hist = {}
for ip in range(4):
    m = Mesh(f"{CFD}/{mesh}/processor{ip}")
    s = m.patch("rotorBlades")
    bc.append(m.Cf[s]); bn.append(m.Sf[s] / m.magSf[s][:, None]); ba.append(m.magSf[s]); blev.append(m.cellLevel[m.own[s]])
    inz = np.zeros(m.nC, bool); inz[m.zone] = True
    o, n = m.own[:m.nI], m.nei
    I = inz[o] != inz[n]
    Cf = m.Cf[:m.nI][I]; Sf = m.Sf[:m.nI][I]; A = m.magSf[:m.nI][I]
    r = np.hypot(Cf[:, 0], Cf[:, 1])
    eth = np.c_[-Cf[:, 1], Cf[:, 0]] / r[:, None]
    nth = np.abs((Sf[:, :2] * eth).sum(axis=1)) / A          # |n . e_theta|: 0 for a body of revolution
    urel = 130.9 * r * nth * A                                # |(Omega x r) . Sf|
    iface.append(np.c_[r, Cf[:, 2], A, nth, urel])
    # cells in the tip gap: 0.1055 < r < 0.1142, -0.034 < z < -0.002
    rc = np.hypot(m.C[:, 0], m.C[:, 1])
    g = (rc > 0.1056) & (rc < 0.1141) & (m.C[:, 2] > -0.030) & (m.C[:, 2] < -0.006)
    gap.append(np.c_[rc[g], m.cellLevel[g], m.V[g]])
    # level histogram in the rotor zone
    for L in np.unique(m.cellLevel[inz]):
        lev_hist[int(L)] = lev_hist.get(int(L), 0) + int((m.cellLevel[inz] == L).sum())
bc = np.vstack(bc); bn = np.vstack(bn); ba = np.concatenate(ba); blev = np.concatenate(blev)
d, _ = tree.query(bc); dM, _ = treeM.query(bc)
res = dict(mesh=mesh, n_blade_faces=int(len(bc)), blade_patch_area_m2=float(ba.sum()),
           stl_blade_area_m2=0.042473,
           dist_to_stl_mm=dict(median=float(np.median(d) * 1e3), p99=float(np.percentile(d, 99) * 1e3), max=float(d.max() * 1e3)),
           dist_to_MIRRORED_stl_mm=dict(median=float(np.median(dM) * 1e3), p99=float(np.percentile(dM, 99) * 1e3), max=float(dM.max() * 1e3)),
           blade_face_owner_level_hist={int(L): int((blev == L).sum()) for L in np.unique(blev)},
           blade_face_edge_mm=dict(median=float(np.sqrt(np.median(ba)) * 1e3), mean=float(np.sqrt(ba.mean()) * 1e3)),
           zone_cell_level_hist=lev_hist)
# net area vector of the blade patch (closed surface apart from the hub junction -> small)
res["blade_patch_sum_Sf_m2"] = [float(x) for x in (bn * ba[:, None]).sum(axis=0)]
# thickness of the MESHED blade: for face centres at r 60..95 mm find the opposite face along the normal
t2 = cKDTree(bc)
rb = np.hypot(bc[:, 0], bc[:, 1])
idx = np.where((rb > 0.06) & (rb < 0.095))[0]
rng = np.random.default_rng(0); idx = rng.choice(idx, 6000, replace=False)
th = []
for i in idx:
    nb = t2.query_ball_point(bc[i], 0.004)
    nb = np.array(nb); dv = bc[nb] - bc[i]
    along = dv @ bn[i]                                # normal points OUT of the fluid = into the blade
    lat = np.linalg.norm(dv - along[:, None] * bn[i], axis=1)
    ok = (bn[nb] @ bn[i] < -0.7) & (lat < 0.0005) & (along > 0)
    th.append(along[ok].min() if ok.any() else np.nan)
th = np.array(th)
res["meshed_blade_thickness_mm"] = dict(median=float(np.nanmedian(th) * 1e3), p05=float(np.nanpercentile(th, 5) * 1e3),
                                        p95=float(np.nanpercentile(th, 95) * 1e3), frac_no_opposite_face=float(np.isnan(th).mean()))
# the same on the STL
sc = stl.triangles_center * 1e-3; sn = -stl.face_normals       # flip: into the solid
rs = np.hypot(sc[:, 0], sc[:, 1])
t3 = cKDTree(sc)
idx = np.where((rs > 0.06) & (rs < 0.095))[0]; idx = rng.choice(idx, 6000, replace=False)
ths = []
for i in idx:
    nb = np.array(t3.query_ball_point(sc[i], 0.004)); dv = sc[nb] - sc[i]
    along = dv @ sn[i]; lat = np.linalg.norm(dv - along[:, None] * sn[i], axis=1)
    ok = (sn[nb] @ sn[i] < -0.7) & (lat < 0.0005) & (along > 0)
    ths.append(along[ok].min() if ok.any() else np.nan)
ths = np.array(ths)
res["stl_blade_thickness_mm"] = dict(median=float(np.nanmedian(ths) * 1e3), p05=float(np.nanpercentile(ths, 5) * 1e3),
                                     p95=float(np.nanpercentile(ths, 95) * 1e3), frac_no_opposite_face=float(np.isnan(ths).mean()))
iface = np.vstack(iface)
res["mrf_interface"] = dict(n_faces=int(len(iface)), area_m2=float(iface[:, 2].sum()),
                            ideal_area_m2=float(2 * np.pi * 0.11 * 0.041 + 2 * np.pi * 0.11**2),
                            r_max=float(iface[:, 0].max()), z_min=float(iface[:, 1].min()), z_max=float(iface[:, 1].max()),
                            area_weighted_abs_n_dot_etheta=float((iface[:, 3] * iface[:, 2]).sum() / iface[:, 2].sum()),
                            max_abs_n_dot_etheta=float(iface[:, 3].max()),
                            sum_abs_OmegaXr_dot_Sf_m3s=float(iface[:, 4].sum()))
gap = np.vstack(gap)
res["tip_gap_cells"] = dict(n=int(len(gap)), level_hist={int(L): int((gap[:, 1] == L).sum()) for L in np.unique(gap[:, 1])},
                            cell_size_mm_by_level={int(L): H0 / 2**int(L) * 1e3 for L in np.unique(gap[:, 1])},
                            gap_mm=8.9)
print(json.dumps(res, indent=1))
json.dump(res, open(f"{CFD}/audit/a04_{mesh}.json", "w"), indent=1)
