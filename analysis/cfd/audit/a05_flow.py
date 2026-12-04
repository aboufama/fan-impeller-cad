#!/usr/bin/env python3
"""Audit step: flow rate recomputed from the raw fields with two independent methods, plus field sanity numbers.
  (1) sum of phi over the boundary faces of plenumMinus / plenumPlus (raw binary phi file, own reader)
  (2) slab average of Uz from the raw cell values: Q = sum(Uz * V * overlap) / thickness over slabs inside the opening
Usage: a05_flow.py <run> <step> [h0]"""
import sys, json, re, numpy as np
sys.path.insert(0, "/home/user/fan-impeller-cad/analysis/cfd/audit")
from foamio import Mesh, read_field, read_list, _hdr_end
CFD = "/home/user/fan-impeller-cad/analysis/cfd"
run, step = sys.argv[1], sys.argv[2]
base = sys.argv[4] if len(sys.argv) > 4 else f"{CFD}/runs"
H0 = float(sys.argv[3]) if len(sys.argv) > 3 else {"h077": 0.0768, "h102": 0.1024, "h060": 0.060}[re.search(r"h\d\d\d", run).group(0)]
NU = 1.5e-5
CFM = 2118.88


def read_phi(path, mesh):
    b = open(path, "rb").read()
    i = b.find(b"internalField")
    internal, e = read_list(b, i, "<f8")
    out = {}
    k = b.find(b"boundaryField", e)
    for p in mesh.bnd:
        mo = re.compile(rb"\n\s*" + p["name"].encode() + rb"\s*\{").search(b, k)
        mv = re.compile(rb"\bvalue\s+(uniform|nonuniform)\s*").search(b, mo.end())
        if p["nFaces"] == 0:
            out[p["name"]] = np.zeros(0); continue
        if mv.group(1) == b"uniform":
            s = b[mv.end():b.find(b";", mv.end())].decode()
            out[p["name"]] = np.full(p["nFaces"], float(s))
        else:
            out[p["name"]] = read_list(b, mv.end(), "<f8")[0]
        assert len(out[p["name"]]) == p["nFaces"]
    return internal, out


C, V, LV, INZ, U, P, NUT, K, OM = [], [], [], [], [], [], [], [], []
phi_patch = {}; phi_split = {}
UnA = {}                      # sum U.Sf on the plenum patches from the U boundary values (independent of phi)
yp = {}
div_max = 0.0
bfaces = {}
for ip in range(4):
    pd = f"{base}/{run}/processor{ip}"
    m = Mesh(pd)
    inz = np.zeros(m.nC, bool); inz[m.zone] = True
    u, ubf = read_field(f"{pd}/{step}/U", m)
    p, pbf = read_field(f"{pd}/{step}/p", m)
    C.append(m.C); V.append(m.V); LV.append(m.cellLevel); INZ.append(inz); U.append(u); P.append(p)
    try:
        nut, _ = read_field(f"{pd}/{step}/nut", m); k, _ = read_field(f"{pd}/{step}/k", m); om, _ = read_field(f"{pd}/{step}/omega", m)
        NUT.append(nut); K.append(k); OM.append(om)
    except FileNotFoundError:
        pass
    phi_i, phi_b = read_phi(f"{pd}/{step}/phi", m)
    assert len(phi_i) == m.nI
    # discrete continuity per cell: sum of phi over the faces of each cell
    div = np.zeros(m.nC)
    np.add.at(div, m.own[:m.nI], phi_i); np.add.at(div, m.nei, -phi_i)
    for pt in m.bnd:
        s = m.patch(pt["name"])
        if pt["nFaces"]:
            np.add.at(div, m.own[s], phi_b[pt["name"]])
    div_max = max(div_max, float(np.abs(div).max()))
    for nm in ("plenumMinus", "plenumPlus"):
        s = m.patch(nm)
        f = phi_b[nm]
        phi_patch[nm] = phi_patch.get(nm, 0.0) + f.sum()
        d = phi_split.setdefault(nm, dict(out=0.0, inn=0.0, area_out=0.0, area_in=0.0))
        d["out"] += f[f > 0].sum(); d["inn"] += f[f < 0].sum()
        d["area_out"] += m.magSf[s][f > 0].sum(); d["area_in"] += m.magSf[s][f < 0].sum()
        uv = ubf[nm][0]
        if uv is not None and len(uv) == len(f):
            UnA[nm] = UnA.get(nm, 0.0) + float((uv * m.Sf[s]).sum())
        # by face of the box
        Cf = m.Cf[s]; n = m.Sf[s] / m.magSf[s][:, None]
        kind = np.where(np.abs(n[:, 2]) > 0.9, "end", "side")
        for kd in ("end", "side"):
            bfaces[f"{nm}_{kd}"] = bfaces.get(f"{nm}_{kd}", 0.0) + f[kind == kd].sum()
    try:
        y, ybf = read_field(f"{pd}/{step}/yPlus", m)
        for nm in ("rotorBlades", "rotorHub", "baffleRing"):
            v = ybf[nm][0]
            if v is not None and len(v):
                a = m.magSf[m.patch(nm)]
                yp.setdefault(nm, []).append(np.c_[v, a])
    except Exception as e:
        print("yPlus not read:", e)
C = np.vstack(C); V = np.concatenate(V); LV = np.concatenate(LV); INZ = np.concatenate(INZ); U = np.vstack(U); P = np.concatenate(P)
r = np.hypot(C[:, 0], C[:, 1]); h = H0 / 2.0**LV
res = dict(run=run, step=step)
res["Q_phi_plenumMinus_m3s"] = float(phi_patch["plenumMinus"]); res["Q_phi_plenumPlus_m3s"] = float(phi_patch["plenumPlus"])
res["Q_phi_plenumMinus_cfm"] = float(phi_patch["plenumMinus"] * CFM)
res["phi_split"] = phi_split
res["phi_by_box_face"] = bfaces
res["Q_from_U_boundary_values_m3s"] = UnA
res["max_cell_continuity_error_m3s"] = div_max
# slab averages of Uz inside the opening (r < 0.1143): no solid in these slabs
slabs = {"z=+1.0..+4.8 mm (above the hub top, inside the wall)": (0.0010, 0.0048),
         "z=+3.2..+4.8 mm (between the MRF zone and the +Z wall face)": (0.0032, 0.0048),
         "z=-39.8..-35.0 mm (below the blades, inside the wall)": (-0.0398, -0.0350),
         "z=-39.8..-38.2 mm (between the MRF zone and the -Z wall face)": (-0.0398, -0.0382)}
res["Q_slab_m3s"] = {}
for nm, (za, zb) in slabs.items():
    lo = np.maximum(C[:, 2] - h / 2, za); hi = np.minimum(C[:, 2] + h / 2, zb)
    frac = np.clip(hi - lo, 0, None) / h
    sel = (r < 0.1143) & (frac > 0)
    q = (U[sel, 2] * V[sel] * frac[sel]).sum() / (zb - za)
    vol = (V[sel] * frac[sel]).sum(); ideal = np.pi * 0.1143**2 * (zb - za)
    res["Q_slab_m3s"][nm] = dict(Q=float(q), cfm=float(q * CFM), slab_volume_over_ideal=float(vol / ideal),
                                 Q_scaled_to_ideal_volume=float(q * ideal / vol))
# velocity limiter, turbulence
magU = np.linalg.norm(U, axis=1)
res["max_magU_m_s"] = float(magU.max()); res["n_cells_magU_gt_39.9"] = int((magU > 39.9).sum())
res["max_magU_location"] = [float(x) for x in C[magU.argmax()]]
res["p_min_max_m2s2"] = [float(P.min()), float(P.max())]
if NUT:
    NUT = np.concatenate(NUT); K = np.concatenate(K); OM = np.concatenate(OM)
    rat = NUT / NU
    z = INZ
    wq = lambda a, w, q: float(a[np.argsort(a)][np.searchsorted(np.cumsum(w[np.argsort(a)]) / w.sum(), q)])
    res["nut_over_nu"] = dict(zone_volume_mean=float((rat[z] * V[z]).sum() / V[z].sum()), zone_median_by_volume=wq(rat[z], V[z], 0.5),
                              zone_p95_by_volume=wq(rat[z], V[z], 0.95), zone_max=float(rat[z].max()),
                              domain_max=float(rat.max()), domain_volume_mean=float((rat * V).sum() / V.sum()))
    jet = (r < 0.12) & (C[:, 2] < -0.04) & (C[:, 2] > -0.34)
    res["nut_over_nu"]["jet_region_r<0.12_z-0.34..-0.04_mean"] = float((rat[jet] * V[jet]).sum() / V[jet].sum())
    res["k_zone_mean_m2s2"] = float((K[z] * V[z]).sum() / V[z].sum()); res["k_min"] = float(K.min()); res["omega_min"] = float(OM.min())
for nm, lst in yp.items():
    a = np.vstack(lst)
    res.setdefault("yPlus", {})[nm] = dict(area_mean=float((a[:, 0] * a[:, 1]).sum() / a[:, 1].sum()), median=float(np.median(a[:, 0])),
                                          p95=float(np.percentile(a[:, 0], 95)), max=float(a[:, 0].max()),
                                          frac_faces_between_5_and_30=float(((a[:, 0] > 5) & (a[:, 0] < 30)).mean()))
print(json.dumps(res, indent=1))
import os
json.dump(res, open(f"{CFD}/audit/a05_{run}.json", "w"), indent=1)
np.savez_compressed(f"/tmp/claude-0/-home-user-fan-impeller-cad/d0eb70dd-d4d9-5b2f-8575-d0557a7a997d/scratchpad/cells_{run}.npz", C=C, V=V, LV=LV, INZ=INZ, U=U, P=P)
