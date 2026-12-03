#!/usr/bin/env python3
"""Independent geometry audit of the fan impeller -> analysis/geomcheck/.

1. Cuts deliverables/fan.stl with cylinders r = const directly on the triangles (the parametric model and
   analysis/extract_sections.py are NOT used), derives chord, pitch, camber line and thickness of every
   blade section and compares them with analysis/sections.json.
2. Zero-lift direction of every section for both senses of rotation (thin-airfoil integral, and a
   lumped-vortex solution on the true camber line, isolated and as a cascade at the true blade spacing).
3. Annulus area, hub-to-tip ratio, solidity, geometric no-load axial velocity and the flow bound.

Conventions (same as the study): Z = axis, +Z out of the closed hub face, theta counter-clockwise seen
from +Z, u = r * theta.  Section coordinates: x_c from the LOW-z edge (0) to the HIGH-z edge (1) along the
chord, y_c positive on the side of the chord normal that has a +Z component.
"""
import json, math, os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):   # shared machine: one BLAS thread
    os.environ.setdefault(_v, "1")
import numpy as np
import trimesh
from scipy.spatial import ConvexHull
from scipy.spatial.distance import cdist
from scipy.interpolate import CubicSpline

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RPM = 1250.0
OMEGA = RPM * 2 * math.pi / 60.0
CFM = 2118.88
NB = 6
GRID = np.linspace(0.0, 1.0, 41)


# ----------------------------------------------------------------------------------------------- slicing
def cylinder_cut(V, F, r0):
    """Intersect a triangle mesh with the cylinder r = r0.  Returns a list of closed loops, each an (n, 3)
    array of xyz points in order.  Every loop node is the exact crossing of a mesh edge with the cylinder."""
    r = np.hypot(V[:, 0], V[:, 1])
    s = r - r0
    if np.any(s == 0.0):
        r0 = r0 + 1e-7
        s = r - r0
    sf = s[F]
    cross = (sf.min(1) < 0) & (sf.max(1) > 0)
    fc, sc = F[cross], sf[cross]
    nv = len(V)
    keys = np.full((len(fc), 3), -1, dtype=np.int64)
    for e in range(3):
        a, b = fc[:, e], fc[:, (e + 1) % 3]
        m = sc[:, e] * sc[:, (e + 1) % 3] < 0
        keys[m, e] = (np.minimum(a, b) * nv + np.maximum(a, b))[m]
    assert ((keys >= 0).sum(1) == 2).all()
    k2 = np.sort(keys, axis=1)[:, 1:]
    uniq, inv = np.unique(k2.ravel(), return_inverse=True)
    seg = inv.reshape(-1, 2)
    A = V[uniq // nv]
    D = V[uniq % nv] - A
    qa = D[:, 0] ** 2 + D[:, 1] ** 2
    qb = 2 * (A[:, 0] * D[:, 0] + A[:, 1] * D[:, 1])
    qc = A[:, 0] ** 2 + A[:, 1] ** 2 - r0 ** 2
    disc = np.sqrt(np.maximum(qb ** 2 - 4 * qa * qc, 0.0))
    t1, t2 = (-qb + disc) / (2 * qa), (-qb - disc) / (2 * qa)
    t = np.where((t1 >= 0) & (t1 <= 1), t1, t2)
    assert ((t >= 0) & (t <= 1)).all()
    P = A + t[:, None] * D
    n = len(uniq)
    nbr = -np.ones((n, 2), dtype=np.int64)
    cnt = np.zeros(n, dtype=np.int64)
    for i, j in seg:
        nbr[i, cnt[i]] = j; cnt[i] += 1
        nbr[j, cnt[j]] = i; cnt[j] += 1
    assert (cnt == 2).all(), "open section curve"
    seen = np.zeros(n, dtype=bool)
    loops = []
    for start in range(n):
        if seen[start]:
            continue
        loop = [start]; seen[start] = True
        prev, cur = start, nbr[start, 0]
        while cur != start:
            loop.append(cur); seen[cur] = True
            nxt = nbr[cur, 0] if nbr[cur, 0] != prev else nbr[cur, 1]
            prev, cur = cur, nxt
        loops.append(P[loop])
    return loops


def unroll(L, r0):
    """xyz loop on the cylinder -> (theta_ref [rad], u [mm] relative to theta_ref, z)."""
    th = np.arctan2(L[:, 1], L[:, 0])
    th0 = math.atan2(np.sin(th).mean(), np.cos(th).mean())
    d = (th - th0 + np.pi) % (2 * np.pi) - np.pi
    return th0, r0 * d, L[:, 2]


# ------------------------------------------------------------------------------------ section analysis
def analyse_section(u, z, delta=1.5, fitlen=4.0):
    """Closed section loop in the unrolled plane (u, z) -> chord, pitch, camber line, thickness.

    The camber line is the mid-line between the two faces (measured normal to the chord; the error of that
    against a true normal-thickness mid-line is of order t^2 * curvature / 8 < 0.01 mm here).  The blade rims
    are rounded, so within `delta` of either end the mid-line is continued by a quadratic fitted to the next
    `fitlen` mm, and the chord ends are where that continuation leaves the section loop."""
    P = np.column_stack([u, z])
    Pc = np.vstack([P, P[:1]])
    sl = np.hypot(*np.diff(Pc, axis=0).T)
    s = np.concatenate([[0.0], np.cumsum(sl)])
    n = max(400, int(s[-1] / 0.02))
    sg = np.linspace(0.0, s[-1], n, endpoint=False)
    Q = np.column_stack([np.interp(sg, s, Pc[:, 0]), np.interp(sg, s, Pc[:, 1])])
    H = Q[ConvexHull(Q).vertices]
    d = cdist(H, H)
    i, j = np.unravel_index(d.argmax(), d.shape)
    E0, E1 = (H[i], H[j]) if H[i][1] < H[j][1] else (H[j], H[i])      # E0 = low-z end
    far_pair = float(d.max())
    for it in range(8):
        c = float(np.linalg.norm(E1 - E0))
        e1 = (E1 - E0) / c
        e2 = np.array([-e1[1], e1[0]])
        if e2[1] < 0:
            e2 = -e2
        x = (Q - E0) @ e1
        y = (Q - E0) @ e2
        i0, i1 = int(x.argmin()), int(x.argmax())
        idx = np.arange(len(Q))
        if i0 < i1:
            ca = idx[i0:i1 + 1]
            cb = np.concatenate([idx[i1:], idx[:i0 + 1]])[::-1]
        else:
            ca = np.concatenate([idx[i0:], idx[:i1 + 1]])
            cb = idx[i1:i0 + 1][::-1]
        up, lo = (ca, cb) if y[ca].mean() > y[cb].mean() else (cb, ca)
        xg = np.arange(x.min() + delta, x.max() - delta, 0.05)

        def face(ch):
            o = np.argsort(x[ch])
            return np.interp(xg, x[ch][o], y[ch][o])
        yu, yl = face(up), face(lo)
        mid, th = 0.5 * (yu + yl), yu - yl
        ends, polys = [], []
        xn, yn = np.roll(x, -1), np.roll(y, -1)             # next point along the closed loop
        for side in (0, 1):
            m = (xg <= xg[0] + fitlen) if side == 0 else (xg >= xg[-1] - fitlen)
            pc = np.polyfit(xg[m], mid[m], 2)
            f0, f1 = y - np.polyval(pc, x), yn - np.polyval(pc, xn)
            cap = (x < x.min() + delta) if side == 0 else (x > x.max() - delta)
            k = np.where(cap & (f0 * f1 <= 0) & (f0 != f1))[0]  # the continued mid-line crosses the rim here
            assert len(k) >= 1
            k = k[np.argmin(x[k])] if side == 0 else k[np.argmax(x[k])]
            w = f0[k] / (f0[k] - f1[k])
            xe = x[k] + w * (xn[k] - x[k])
            ends.append(E0 + xe * e1 + np.polyval(pc, xe) * e2)
            polys.append(pc)
        move = max(np.linalg.norm(ends[0] - E0), np.linalg.norm(ends[1] - E1))
        E0, E1 = ends
        if move < 2e-3:
            break
    c = float(np.linalg.norm(E1 - E0))
    e1 = (E1 - E0) / c
    e2 = np.array([-e1[1], e1[0]])
    if e2[1] < 0:
        e2 = -e2
    # camber on a fine and on the 41-point grid (frame of the last iteration == final frame to < 2 um)
    def camber_at(xq):                                    # xq in mm along the chord
        yq = np.interp(xq, xg, mid)
        yq = np.where(xq < xg[0], np.polyval(polys[0], xq), yq)
        yq = np.where(xq > xg[-1], np.polyval(polys[1], xq), yq)
        return yq
    yc41 = camber_at(GRID * c) / c
    yc41[0] = 0.0; yc41[-1] = 0.0
    fine = np.linspace(0.0, 1.0, 401)
    ycf = camber_at(fine * c) / c
    ycf[0] = 0.0; ycf[-1] = 0.0
    slope = np.gradient(mid, xg)
    tn = th * np.cos(np.arctan(slope))                    # thickness normal to the mid-line, in the section
    core = (xg > 0.2 * c) & (xg < 0.8 * c)
    k = int(np.argmax(np.abs(yc41)))
    kpos = int(np.argmax(ycf))
    kneg = int(np.argmin(ycf))
    return {
        "E_low": E0, "E_high": E1, "chord": c, "far_pair": far_pair,
        "pitch_deg": math.degrees(math.atan2(E1[1] - E0[1], abs(E1[0] - E0[0]))),
        "low_edge_is": "cw" if E0[0] < E1[0] else "ccw",
        "z_low_edge": float(E0[1]), "z_high_edge": float(E1[1]), "du": float(E1[0] - E0[0]),
        "camber_y_c": yc41, "camber_fine_x": fine, "camber_fine_y": ycf,
        "max_camber_frac": float(yc41[k]), "max_camber_at_x_c": float(GRID[k]),
        "pos_max": float(ycf[kpos]), "pos_max_x": float(fine[kpos]),
        "neg_max": float(ycf[kneg]), "neg_max_x": float(fine[kneg]),
        "thickness_normal_med": float(np.median(tn[core])), "thickness_normal_min": float(tn[core].min()),
        "thickness_normal_max": float(tn[core].max()), "loop": Q, "e1": e1, "e2": e2,
    }


# -------------------------------------------------------------------------------------- aerodynamics
def glauert_alpha0(xc, yc, direction):
    """Thin-airfoil zero-lift angle [rad], measured from the chord, positive = nose up in the airfoil's own
    frame (x from the LEADING edge, y toward the SUCTION side).  CCW: high-z edge leads, suction side = +Z
    side.  CW: low-z edge leads, suction side = -Z side."""
    if direction == "CCW":
        xa, ya = (1.0 - xc)[::-1], yc[::-1]
    else:
        xa, ya = xc, -yc
    cs = CubicSpline(xa, ya)
    N = 4000
    th = (np.arange(N) + 0.5) * math.pi / N
    dydx = cs(0.5 * (1 - np.cos(th)), 1)
    return float(-(1.0 / math.pi) * np.sum(dydx * (np.cos(th) - 1.0)) * math.pi / N)


def lumped_vortex_phi0(pts, direction, spacing=None, npan=160):
    """Zero-lift flow direction of a thin cambered blade by the lumped-vortex method on the TRUE camber line.

    pts: (n, 2) camber line in the unrolled plane (u, z), ordered from the low-z edge to the high-z edge.
    direction: 'CCW' (blade moves +u, relative flow runs high edge -> low edge, air toward -Z) or 'CW'.
    spacing: blade pitch s = 2 pi r / N along u for the cascade kernel, None = isolated blade.
    Returns phi0 [rad] = angle of the zero-lift relative-flow direction above the plane of rotation."""
    P = pts[::-1] if direction == "CCW" else pts              # leading edge first
    sl = np.hypot(*np.diff(P, axis=0).T)
    s = np.concatenate([[0.0], np.cumsum(sl)])
    sn = np.linspace(0.0, s[-1], npan + 1)
    N = np.column_stack([np.interp(sn, s, P[:, 0]), np.interp(sn, s, P[:, 1])])
    t = np.diff(N, axis=0)
    ln = np.hypot(t[:, 0], t[:, 1])[:, None]
    t = t / ln
    nrm = np.column_stack([-t[:, 1], t[:, 0]])
    xv = N[:-1] + 0.25 * ln * t                              # bound vortices
    xcp = N[:-1] + 0.75 * ln * t                             # collocation points
    zv = xv[:, 0] + 1j * xv[:, 1]
    zc = xcp[:, 0] + 1j * xcp[:, 1]
    dz = zc[:, None] - zv[None, :]
    if spacing is None:
        w = 1.0 / (2j * math.pi * dz)                         # u - i v of a unit counter-clockwise vortex
    else:
        w = 1.0 / (2j * spacing) / np.tan(math.pi * dz / spacing)
    A = w.real * nrm[:, 0][:, None] + (-w.imag) * nrm[:, 1][:, None]
    ga = np.linalg.solve(A, -nrm[:, 0]).sum()                 # total circulation for onset flow (1, 0)
    gb = np.linalg.solve(A, -nrm[:, 1]).sum()                 # ... for onset flow (0, 1)
    W = np.array([gb, -ga])                                   # ga*Wu + gb*Wz = 0
    if direction == "CCW":
        if W[0] > 0:
            W = -W
        return math.atan2(-W[1], -W[0])
    if W[0] < 0:
        W = -W
    return math.atan2(W[1], W[0])


def camber_points(sec, scale=1.0, rot_deg=0.0):
    """True camber line of a section in (u, z); camber optionally scaled, section optionally re-pitched."""
    x, y = sec["camber_fine_x"], sec["camber_fine_y"] * scale
    c = sec["chord"]
    b = math.radians(sec["pitch_deg"] + rot_deg)
    e1 = np.array([math.cos(b), math.sin(b)])                 # low edge (cw, low z) -> high edge (ccw, high z)
    e2 = np.array([-math.sin(b), math.cos(b)])                # +Z side
    return c * (np.outer(x, e1) + np.outer(y, e2))


def self_test():
    """Lumped vortex against closed forms: parabolic arc alpha0 = -2 h/c (isolated); flat-plate cascade."""
    x = np.linspace(0, 1, 401)
    h = 0.02
    sec = {"camber_fine_x": x, "camber_fine_y": 4 * h * x * (1 - x), "chord": 50.0, "pitch_deg": 25.0}
    out = {}
    for d in ("CCW", "CW"):
        phi = lumped_vortex_phi0(camber_points(sec), d)
        out[d + "_lv_iso_alpha0_deg"] = 25.0 - math.degrees(phi)
        out[d + "_glauert_alpha0_deg"] = math.degrees(glauert_alpha0(x, sec["camber_fine_y"], d))
    out["closed_form_deg"] = math.degrees(2 * h)
    flat = dict(sec, camber_fine_y=0 * x)
    out["flat_cascade_phi0_deg"] = math.degrees(lumped_vortex_phi0(camber_points(flat), "CCW", spacing=40.0))
    wide = lumped_vortex_phi0(camber_points(sec), "CCW", spacing=5e4)
    out["cascade_wide_spacing_alpha0_deg"] = 25.0 - math.degrees(wide)
    return out


# ------------------------------------------------------------------------------------------------ main
def main():
    mesh = trimesh.load(os.path.join(ROOT, "deliverables", "fan.stl"))
    V, F = np.asarray(mesh.vertices, dtype=float), np.asarray(mesh.faces)
    blade = trimesh.load(os.path.join(ROOT, "deliverables", "cad_model", "blade.stl"))
    hub = trimesh.load(os.path.join(ROOT, "deliverables", "cad_model", "hub.stl"))
    ref = json.load(open(os.path.join(ROOT, "analysis", "sections.json")))
    res = {"mesh": {"triangles": int(len(F)), "watertight": bool(mesh.is_watertight),
                    "volume_mm3": float(mesh.volume)}, "self_test": self_test()}

    # hub and tip radii straight from the meshes
    rb = np.hypot(blade.vertices[:, 0], blade.vertices[:, 1])
    rf = np.hypot(V[:, 0], V[:, 1])
    r_tip = float(rf.max())
    hv = np.asarray(hub.vertices)
    rh = np.hypot(hv[:, 0], hv[:, 1])
    prof = []
    for zc in (-2.0, -4.0, -6.0, -10.0, -16.5, -20.0, -21.5, -24.0, -26.0, -26.6):
        sec = hub.section(plane_origin=[0, 0, zc], plane_normal=[0, 0, 1])
        prof.append((zc, float(np.hypot(sec.vertices[:, 0], sec.vertices[:, 1]).max())))
    r_hub = dict(prof)[-21.5]                                 # mid-height of the band where the roots attach
    res["hub_profile_z_r"] = prof
    res["r_hub"] = r_hub
    res["r_hub_max"] = float(rh.max())
    res["r_tip"] = r_tip
    res["r_tip_blade_stl"] = float(rb.max())
    res["z_blade_min"] = float(blade.vertices[:, 2].min())
    res["z_blade_max_outside_hub"] = float(blade.vertices[rb > 41.0, 2].max())
    R_RING = 114.3
    res["annulus_area_m2"] = math.pi * (r_tip ** 2 - r_hub ** 2) * 1e-6
    res["annulus_area_ring_m2"] = math.pi * (R_RING ** 2 - r_hub ** 2) * 1e-6
    res["disc_area_tip_m2"] = math.pi * r_tip ** 2 * 1e-6
    res["hub_to_tip"] = r_hub / r_tip

    th_blade = math.atan2(np.sin(np.arctan2(blade.vertices[rb > 45, 1], blade.vertices[rb > 45, 0])).mean(),
                          np.cos(np.arctan2(blade.vertices[rb > 45, 1], blade.vertices[rb > 45, 0])).mean())

    def sections_at(r0, all_six=False):
        loops = cylinder_cut(V, F, r0)
        loops.sort(key=lambda L: abs((unroll(L, r0)[0] - th_blade + np.pi) % (2 * np.pi) - np.pi))
        out = []
        for L in (loops if all_six else loops[:1]):
            th0, u, z = unroll(L, r0)
            a = analyse_section(u, z)
            a["n_loops"] = len(loops)
            a["theta0"] = th0
            a["n_nodes"] = len(L)
            a["theta_low_deg"] = math.degrees(th0 + a["E_low"][0] / r0)
            a["theta_high_deg"] = math.degrees(th0 + a["E_high"][0] / r0)
            out.append(a)
        out.sort(key=lambda a: abs((a["theta0"] - th_blade + np.pi) % (2 * np.pi) - np.pi))
        return out                                           # [0] is the blade of cad_model/blade.stl

    # ---- 1. comparison with sections.json at its own 18 radii (no interpolation) ------------------
    rows, discrepancies = [], []
    keep = {}
    for sj in ref["sections"]:
        r0 = sj["r"]
        secs = sections_at(r0, all_six=True)
        a = secs[0]
        keep[r0] = a
        yj = np.array(sj["camber_y_c"])
        dy = a["camber_y_c"] - yj
        kk = int(np.argmax(np.abs(dy)))
        spread = {q: float(max(s_[q] for s_ in secs) - min(s_[q] for s_ in secs))
                  for q in ("chord", "pitch_deg", "max_camber_frac")}
        row = {
            "r": r0, "n_loops": a["n_loops"], "n_nodes": a["n_nodes"],
            "chord_stl": a["chord"], "chord_json": sj["chord"], "d_chord": a["chord"] - sj["chord"],
            "far_pair": a["far_pair"],
            "pitch_stl": a["pitch_deg"], "pitch_json": sj["pitch_deg"], "d_pitch": a["pitch_deg"] - sj["pitch_deg"],
            "low_edge_stl": a["low_edge_is"], "low_edge_json": sj["low_edge_is"],
            "z_low_stl": a["z_low_edge"], "z_low_json": sj["z_low_edge"],
            "z_high_stl": a["z_high_edge"], "z_high_json": sj["z_high_edge"],
            "theta_span_stl": abs(a["du"]) / r0 * 180 / math.pi, "theta_span_json": sj["theta_span_deg"],
            "theta_low_deg": a["theta_low_deg"], "theta_high_deg": a["theta_high_deg"],
            "camber_max_stl": a["max_camber_frac"], "camber_max_json": sj["max_camber_frac"],
            "camber_xmax_stl": a["max_camber_at_x_c"], "camber_xmax_json": sj["max_camber_at_x_c"],
            "pos_max_stl": a["pos_max"], "pos_max_x_stl": a["pos_max_x"],
            "neg_max_stl": a["neg_max"], "neg_max_x_stl": a["neg_max_x"],
            "pos_max_json": float(yj.max()), "pos_max_x_json": float(GRID[int(yj.argmax())]),
            "neg_max_json": float(yj.min()), "neg_max_x_json": float(GRID[int(yj.argmin())]),
            "d_camber_max_abs": float(np.abs(dy).max()), "d_camber_at_x": float(GRID[kk]),
            "d_camber_max_mm": float(np.abs(dy).max() * a["chord"]),
            "d_camber_interior": float(np.abs(dy[4:-4]).max()),
            "camber_sign_agrees": bool(np.sign(a["max_camber_frac"]) == np.sign(sj["max_camber_frac"])),
            "thick_stl": a["thickness_normal_med"], "thick_stl_min": a["thickness_normal_min"],
            "thick_stl_max": a["thickness_normal_max"], "thick_json": sj["thickness"],
            "solidity_stl": NB * a["chord"] / (2 * math.pi * r0), "solidity_json": sj["solidity"],
            "six_blade_spread": spread,
        }
        rows.append(row)
        tag = "r = %.2f mm: " % r0
        if abs(row["d_chord"]) > 1.0:
            discrepancies.append(tag + "chord %.2f (STL) vs %.2f (json), difference %+.2f mm" % (
                a["chord"], sj["chord"], row["d_chord"]))
        if abs(row["d_pitch"]) > 1.0:
            discrepancies.append(tag + "pitch %.2f (STL) vs %.2f (json), difference %+.2f deg" % (
                a["pitch_deg"], sj["pitch_deg"], row["d_pitch"]))
        if row["d_camber_max_abs"] > 0.01:
            discrepancies.append(tag + "camber differs by up to %.4f chord (%.2f mm) at x_c = %.3f" % (
                row["d_camber_max_abs"], row["d_camber_max_mm"], row["d_camber_at_x"]))
        if row["low_edge_stl"] != row["low_edge_json"]:
            discrepancies.append(tag + "low edge is %s in the STL, %s in the json" % (
                row["low_edge_stl"], row["low_edge_json"]))
    res["compare_json_radii"] = rows

    # ---- 1b. round radii, json interpolated in r (checks nothing odd sits between the json stations)
    rj = np.array([s_["r"] for s_ in ref["sections"]])
    cj = CubicSpline(rj, [s_["chord"] for s_ in ref["sections"]])
    pj = CubicSpline(rj, [s_["pitch_deg"] for s_ in ref["sections"]])
    yjs = CubicSpline(rj, np.array([s_["camber_y_c"] for s_ in ref["sections"]]), axis=0)
    rows_b = []
    for r0 in (45.0, 53.0, 61.0, 69.0, 77.0, 85.0, 93.0, 99.0, 102.0):
        a = sections_at(r0)[0]
        dy = a["camber_y_c"] - yjs(r0)
        rows_b.append({"r": r0, "chord_stl": a["chord"], "chord_json": float(cj(r0)),
                       "d_chord": a["chord"] - float(cj(r0)), "pitch_stl": a["pitch_deg"],
                       "pitch_json": float(pj(r0)), "d_pitch": a["pitch_deg"] - float(pj(r0)),
                       "camber_max_stl": a["max_camber_frac"], "camber_xmax_stl": a["max_camber_at_x_c"],
                       "d_camber_max_abs": float(np.abs(dy).max()), "thick_stl": a["thickness_normal_med"],
                       "low_edge_stl": a["low_edge_is"]})
        tag = "r = %.1f mm (json interpolated): " % r0
        if abs(rows_b[-1]["d_chord"]) > 1.0:
            discrepancies.append(tag + "chord differs by %+.2f mm" % rows_b[-1]["d_chord"])
        if abs(rows_b[-1]["d_pitch"]) > 1.0:
            discrepancies.append(tag + "pitch differs by %+.2f deg" % rows_b[-1]["d_pitch"])
        if rows_b[-1]["d_camber_max_abs"] > 0.01:
            discrepancies.append(tag + "camber differs by %.4f chord" % rows_b[-1]["d_camber_max_abs"])
    res["compare_round_radii"] = rows_b
    res["discrepancies"] = discrepancies

    # ---- 3. no-load (zero-lift) axial velocity on a dense set of radii, from the STL sections -------
    rr = np.concatenate([[r_hub + 1.0], np.arange(42.0, 104.01, 2.0), [104.8]])
    dense = []
    for r0 in rr:
        a = sections_at(float(r0))[0]
        s_pitch = 2 * math.pi * r0 / NB
        U = OMEGA * r0 * 1e-3
        hmm = float(np.abs(a["camber_fine_y"]).max() * a["chord"])
        d = {"r": float(r0), "U": U, "chord": a["chord"], "pitch_deg": a["pitch_deg"],
             "solidity": NB * a["chord"] / (2 * math.pi * r0), "camber_max": a["max_camber_frac"],
             "camber_xmax": a["max_camber_at_x_c"], "camber_mm": hmm,
             "thick": a["thickness_normal_med"], "z_low": a["z_low_edge"], "z_high": a["z_high_edge"],
             "theta_low_deg": a["theta_low_deg"], "theta_high_deg": a["theta_high_deg"],
             "v_pitch": U * math.tan(math.radians(a["pitch_deg"]))}
        # local metal angles at the two edges (mean over the first / last 10 % of chord)
        xf, yf = a["camber_fine_x"], a["camber_fine_y"]
        d["metal_low_deg"] = a["pitch_deg"] + math.degrees(math.atan(np.interp(0.10, xf, yf) / 0.10))
        d["metal_high_deg"] = a["pitch_deg"] + math.degrees(math.atan(-np.interp(0.90, xf, yf) / 0.10))
        for dirn in ("CCW", "CW"):
            a0 = glauert_alpha0(xf, yf, dirn)
            phi_i = lumped_vortex_phi0(camber_points(a), dirn)
            phi_c = lumped_vortex_phi0(camber_points(a), dirn, spacing=s_pitch)
            d[dirn] = {"alpha0_glauert_deg": math.degrees(a0),
                       "alpha0_iso_deg": a["pitch_deg"] - math.degrees(phi_i),
                       "alpha0_cascade_deg": a["pitch_deg"] - math.degrees(phi_c),
                       "v_glauert": U * math.tan(math.radians(a["pitch_deg"]) - a0),
                       "v_iso": U * math.tan(phi_i), "v_cascade": U * math.tan(phi_c)}
            # sensitivity: camber +-1 mm (scaled shape), pitch +-1 deg
            for name, sc, rot in (("camber_plus", 1 + 1.0 / hmm, 0.0), ("camber_minus", 1 - 1.0 / hmm, 0.0),
                                  ("pitch_plus", 1.0, 1.0), ("pitch_minus", 1.0, -1.0)):
                ph = lumped_vortex_phi0(camber_points(a, scale=sc, rot_deg=rot), dirn, spacing=s_pitch)
                d[dirn]["v_cascade_" + name] = U * math.tan(ph)
        dense.append(d)
    res["dense"] = dense

    def integrate(key, dirn=None):
        r = np.array([d["r"] for d in dense])
        v = np.array([(d[dirn][key] if dirn else d[key]) for d in dense])
        r2 = np.concatenate([[r_hub], r, [r_tip]])            # hold the end values to the hub / tip
        v2 = np.concatenate([[v[0]], v, [v[-1]]])
        return float(np.trapezoid(v2 * 2 * math.pi * r2 * 1e-3, r2 * 1e-3))
    A = res["annulus_area_m2"]
    flows = {"pitch_only": {"Q": integrate("v_pitch")}}
    for dirn in ("CCW", "CW"):
        flows[dirn] = {k: {"Q": integrate(k, dirn)} for k in (
            "v_glauert", "v_iso", "v_cascade", "v_cascade_camber_plus", "v_cascade_camber_minus",
            "v_cascade_pitch_plus", "v_cascade_pitch_minus")}
    for grp in [flows["pitch_only"]] + [x for dn in ("CCW", "CW") for x in flows[dn].values()]:
        grp["CFM"] = grp["Q"] * CFM
        grp["v_mean"] = grp["Q"] / A
    for dirn in ("CCW", "CW"):
        f = flows[dirn]
        q0 = f["v_cascade"]["Q"]
        dc = 0.5 * abs(f["v_cascade_camber_plus"]["Q"] - f["v_cascade_camber_minus"]["Q"])
        dp = 0.5 * abs(f["v_cascade_pitch_plus"]["Q"] - f["v_cascade_pitch_minus"]["Q"])
        f["bound"] = {"best_Q": q0, "low_Q": q0 - math.hypot(dc, dp), "high_Q": q0 + math.hypot(dc, dp),
                      "dQ_camber_1mm": dc, "dQ_pitch_1deg": dp}
        for k in ("best", "low", "high"):
            f["bound"][k + "_CFM"] = f["bound"][k + "_Q"] * CFM
    res["flows"] = flows

    # ---- blade.stl against fan.stl (same blade?) -----------------------------------------------------
    Vb, Fb = np.asarray(blade.vertices, dtype=float), np.asarray(blade.faces)
    chk = []
    for r0 in (60.0, 90.0):
        lb = cylinder_cut(Vb, Fb, r0)
        th0, u, z = unroll(lb[0], r0)
        ab = analyse_section(u, z)
        af = sections_at(r0)[0]
        chk.append({"r": r0, "n_loops_blade_stl": len(lb), "d_chord": ab["chord"] - af["chord"],
                    "d_pitch": ab["pitch_deg"] - af["pitch_deg"],
                    "d_camber": float(np.abs(ab["camber_y_c"] - af["camber_y_c"]).max())})
    res["blade_stl_vs_fan_stl"] = chk

    # ---- true wall thickness along the surface normal (the cylinder cut is oblique to the blade) -----
    T = np.asarray(blade.triangles, dtype=float)
    FN = np.asarray(blade.face_normals, dtype=float)
    cen = T.mean(1)
    rc, thc = np.hypot(cen[:, 0], cen[:, 1]), np.degrees(np.arctan2(cen[:, 1], cen[:, 0]))
    E1, E2, T0 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0], T[:, 0]

    def first_hit(o, d):                                      # Moeller-Trumbore against every blade triangle
        h = np.cross(d, E2)
        a = np.einsum("ij,ij->i", E1, h)
        f = 1.0 / np.where(np.abs(a) < 1e-12, 1e-12, a)
        s_ = o - T0
        u = f * np.einsum("ij,ij->i", s_, h)
        q = np.cross(s_, E1)
        v = f * (q @ d)
        tt = f * np.einsum("ij,ij->i", E2, q)
        ok = (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 1e-6) & (np.abs(a) > 1e-12)
        return float(tt[ok].min()) if ok.any() else float("nan")
    thick = []
    for r0, a in keep.items():
        lo, hi = sorted((a["theta_low_deg"], a["theta_high_deg"]))
        m = (np.abs(rc - r0) < 0.5) & (FN[:, 2] > 0.3) & (thc > lo + 0.3 * (hi - lo)) & (thc < lo + 0.7 * (hi - lo))
        idx = np.where(m)[0][:: max(1, m.sum() // 12)]
        tn = [first_hit(cen[i] - 1e-4 * FN[i], -FN[i]) for i in idx]
        if len(tn):
            thick.append({"r": r0, "n": len(tn), "t_normal": float(np.nanmedian(tn)),
                          "t_cyl_section": a["thickness_normal_med"],
                          "normal_radial_component": float(np.median(np.abs(
                              (FN[idx, 0] * cen[idx, 0] + FN[idx, 1] * cen[idx, 1]) / rc[idx])))})
    res["true_thickness"] = thick

    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items() if k not in ("loop",)}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, (np.floating, np.integer)):
            return o.item()
        return o
    json.dump(clean(res), open(os.path.join(HERE, "geomcheck_results.json"), "w"), indent=1)
    secs_out = [{"r": r0, **{k: clean(v) for k, v in a.items() if k in (
        "chord", "pitch_deg", "low_edge_is", "z_low_edge", "z_high_edge", "camber_y_c", "max_camber_frac",
        "max_camber_at_x_c", "thickness_normal_med", "theta_low_deg", "theta_high_deg")}}
        for r0, a in keep.items()]
    json.dump({"note": "blade sections cut from deliverables/fan.stl by analysis/geomcheck/geomcheck.py; "
                       "same conventions as analysis/sections.json", "camber_x_c": GRID.tolist(),
               "sections": secs_out}, open(os.path.join(HERE, "sections_from_stl.json"), "w"), indent=1)
    return res, keep, ref


if __name__ == "__main__":
    res, keep, ref = main()
    import tables_plots
    tables_plots.run(res, keep, ref, HERE)
