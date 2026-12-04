#!/usr/bin/env python3
"""Audit step 2: the rotor, the MRF zone and the walls AS MESHED (mesh_h077 by default) + wall velocity on the rotor."""
import sys, json, numpy as np
sys.path.insert(0, "/home/user/fan-impeller-cad/analysis/cfd/audit")
from foamio import Mesh, read_field
CFD = "/home/user/fan-impeller-cad/analysis/cfd"
run = sys.argv[1] if len(sys.argv) > 1 else "ring_ccw_h077"
step = sys.argv[2] if len(sys.argv) > 2 else "500"
OMEGA = float(sys.argv[3]) if len(sys.argv) > 3 else 130.899694
BASE = sys.argv[4] if len(sys.argv) > 4 else f"{CFD}/runs"
res = {}
tot = dict(cells=0, vol=0.0, zone_cells=0, zone_vol=0.0)
acc = {}
zc = []
wallU = {}
for ip in range(4):
    pd = f"{BASE}/{run}/processor{ip}"
    m = Mesh(pd)
    inz = np.zeros(m.nC, bool); inz[m.zone] = True
    tot["cells"] += m.nC; tot["vol"] += m.V.sum(); tot["zone_cells"] += inz.sum(); tot["zone_vol"] += m.V[inz].sum()
    assert (m.V > 0).all()
    zc.append(np.c_[m.C[inz], m.V[inz]])
    U, bf = read_field(f"{pd}/{step}/U", m)
    assert len(U) == m.nC
    for p in m.bnd:
        if p["type"] == "processor" or p["nFaces"] == 0:
            continue
        s = m.patch(p["name"])
        Cf, Sf, A = m.Cf[s], m.Sf[s], m.magSf[s]
        r = np.hypot(Cf[:, 0], Cf[:, 1])
        own_in = inz[m.own[s]]
        d = acc.setdefault(p["name"], dict(n=0, area=0.0, rmin=9, rmax=0, zmin=9, zmax=-9, n_owner_in_zone=0,
                                           area_owner_in_zone=0.0, bbox=[[9]*3, [-9]*3]))
        d["n"] += len(A); d["area"] += A.sum(); d["rmin"] = min(d["rmin"], r.min()); d["rmax"] = max(d["rmax"], r.max())
        d["zmin"] = min(d["zmin"], Cf[:, 2].min()); d["zmax"] = max(d["zmax"], Cf[:, 2].max())
        d["n_owner_in_zone"] += int(own_in.sum()); d["area_owner_in_zone"] += float(A[own_in].sum())
        # point extents (true extents of the patch)
        pid = np.unique(m.lab[m.off[s.start]:m.off[s.stop]])
        P = m.pts[pid]; rp = np.hypot(P[:, 0], P[:, 1])
        d.setdefault("pt_rmax", 0); d.setdefault("pt_rmin", 9); d.setdefault("pt_zmin", 9); d.setdefault("pt_zmax", -9)
        d["pt_rmax"] = max(d["pt_rmax"], rp.max()); d["pt_rmin"] = min(d["pt_rmin"], rp.min())
        d["pt_zmin"] = min(d["pt_zmin"], P[:, 2].min()); d["pt_zmax"] = max(d["pt_zmax"], P[:, 2].max())
        val, ty = bf[p["name"]]
        d["U_type"] = ty
        if p["name"].startswith("rotor") and val is not None and len(val) == len(A):
            Uw = np.cross(np.array([0, 0, OMEGA]), Cf)
            err = np.linalg.norm(val - Uw, axis=1)
            w = wallU.setdefault(p["name"], dict(max_err=0.0, n_bad=0, n=0, max_speed=0.0, n_zero=0))
            w["max_err"] = max(w["max_err"], float(err.max())); w["n_bad"] += int((err > 0.05).sum()); w["n"] += len(err)
            w["max_speed"] = max(w["max_speed"], float(np.linalg.norm(val, axis=1).max()))
            w["n_zero"] += int((np.linalg.norm(val, axis=1) < 1e-6).sum())
zc = np.vstack(zc)
rz = np.hypot(zc[:, 0], zc[:, 1])
res["totals"] = {k: float(v) for k, v in tot.items()}
res["zone"] = dict(cells=int(len(zc)), volume_m3=float(zc[:, 3].sum()), ideal_cyl_volume_m3=float(np.pi * 0.110**2 * 0.041),
                   cc_r_max=float(rz.max()), cc_z_min=float(zc[:, 2].min()), cc_z_max=float(zc[:, 2].max()))
res["patches"] = acc
res["rotor_wall_velocity_vs_omega_x_r"] = wallU
print(json.dumps(res, indent=1, default=float))
json.dump(res, open(f"{CFD}/audit/a02_{run}.json", "w"), indent=1, default=float)
