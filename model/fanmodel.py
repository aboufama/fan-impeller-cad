#!/usr/bin/env python3
"""fanmodel.py - parametric geometry kernel of the six-blade axial fan impeller.

One JSON parameter set -> (a) fast numpy triangle meshes, (b) characteristic
curves (rim, sections, root, flat pattern), (c) the data cad.py needs to build
the SAME geometry as a B-rep.  Pure numpy, no CAD imports.

Conventions (see README.md)
  fan frame (mm, right-handed): Z = rotation axis, +Z out of the closed hub face,
  origin on the axis in the plane of the flat annular top face of the hub.
  blade-pattern frame (x, y) mm: origin at the midpoint of the root cut, +y toward
  the tip, +x toward the RIGHT edge when looking at the +Z face with the tip up
  (= the clockwise side seen from +Z; by default the x < 0 edge is the raised one).
  blade k = blade 0 rotated by azimuth_deg + k*360/n_blades about +Z (CCW).
"""
import copy
import json
import math
import os
import struct
import sys

import numpy as np

__all__ = [
    "default_params", "default_design", "load_params", "save_params", "pack", "unpack",
    "hub_profile", "hub_profile_segments", "hub_mesh", "hub_features", "hub_outer_radius",
    "Blade", "blade_eval", "blade_basis", "blade_mesh", "blade_cut_mesh", "blade_rim_curves",
    "section_curve", "flat_pattern", "root_curve", "fan_mesh", "lowest_point", "axial_extent",
    "design_to_surface", "design_grid", "fit_control_net", "apply_design", "outline_from_polygon",
    "outline_polygon", "hub_underside_primitives", "hub_mesh_parts", "points_in_primitive",
    "points_in_hub_body", "mesh_volume", "save_json",
    "export_model_dir", "write_stl", "bspline_basis", "clamped_uniform_knots",
    "periodic_cubic_basis", "rotz", "check_params",
]

DEFAULT_RES = (96, 12)          # (samples around the outline, radial rings)


# ----------------------------------------------------------------------------
# B-spline utilities
# ----------------------------------------------------------------------------
def clamped_uniform_knots(n, degree, lo, hi):
    """Clamped uniform knot vector for n control points on [lo, hi]."""
    n = int(n); degree = int(degree)
    if n < degree + 1:
        raise ValueError("need at least degree+1 control points")
    inner = np.linspace(lo, hi, n - degree + 1)[1:-1]
    return np.concatenate([np.full(degree + 1, float(lo)), inner, np.full(degree + 1, float(hi))])


def bspline_basis(knots, degree, x, deriv=0):
    """Dense (len(x), n) matrix of B-spline basis functions (or their deriv-th
    derivative).  x is clamped to the knot range."""
    t = np.asarray(knots, float); p = int(degree)
    n = len(t) - p - 1
    xc = np.clip(np.atleast_1d(np.asarray(x, float)), t[p], t[n])
    span = np.clip(np.searchsorted(t, xc, side="right") - 1, p, n - 1)
    N = np.zeros((len(xc), len(t) - 1))
    N[np.arange(len(xc)), span] = 1.0
    if deriv > p:
        return np.zeros((len(xc), n))
    for q in range(1, p + 1):
        cnt = len(t) - q - 1
        i = np.arange(cnt)
        d1 = t[i + q] - t[i]
        d2 = t[i + q + 1] - t[i + 1]
        inv1 = np.where(d1 > 0, 1.0 / np.where(d1 > 0, d1, 1.0), 0.0)
        inv2 = np.where(d2 > 0, 1.0 / np.where(d2 > 0, d2, 1.0), 0.0)
        if q <= p - deriv:
            N = (xc[:, None] - t[i]) * inv1 * N[:, :cnt] + (t[i + q + 1] - xc[:, None]) * inv2 * N[:, 1:cnt + 1]
        else:
            N = q * (inv1 * N[:, :cnt] - inv2 * N[:, 1:cnt + 1])
    return N


def periodic_cubic_basis(K, s, deriv=0):
    """Dense (len(s), K) basis of the uniform periodic cubic B-spline with K control
    points; curve parameter s in [0, K) (wrapped).  Span j uses poles j..j+3 (mod K)."""
    s = np.mod(np.atleast_1d(np.asarray(s, float)), K)
    j = np.minimum(np.floor(s).astype(int), K - 1)
    u = s - j
    if deriv == 0:
        w = [(1 - u) ** 3, 3 * u ** 3 - 6 * u ** 2 + 4, -3 * u ** 3 + 3 * u ** 2 + 3 * u + 1, u ** 3]
    elif deriv == 1:
        w = [-3 * (1 - u) ** 2, 9 * u ** 2 - 12 * u, -9 * u ** 2 + 6 * u + 3, 3 * u ** 2]
    elif deriv == 2:
        w = [6 * (1 - u), 18 * u - 12, -18 * u + 6, 6 * u]
    else:
        raise ValueError("deriv must be 0, 1 or 2")
    B = np.zeros((len(s), K))
    rows = np.arange(len(s))
    for m in range(4):
        np.add.at(B, (rows, (j + m) % K), w[m] / 6.0)
    return B


def rotz(angle_rad):
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _points_in_polygon(pts, poly):
    """Vectorised even-odd test.  pts (N,2), poly (M,2) closed implicitly."""
    x, y = pts[:, 0][:, None], pts[:, 1][:, None]
    x0, y0 = poly[:, 0][None, :], poly[:, 1][None, :]
    x1, y1 = np.roll(poly[:, 0], -1)[None, :], np.roll(poly[:, 1], -1)[None, :]
    cond = (y0 > y) != (y1 > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
    return (np.sum(cond & (x < xi), axis=1) % 2) == 1


def _polygon_area(poly):
    x, y = poly[:, 0], poly[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


# ----------------------------------------------------------------------------
# Parameters
# ----------------------------------------------------------------------------
def default_design():
    """Intuitive per-station description of the blade mid-surface (see design_to_surface)."""
    ys = [0.0, 11.0, 22.0, 33.0, 44.0, 55.0, 66.0]
    return {
        "stations_y": ys,
        "r": [round(39.25 + y * (106.0 - 39.25) / 66.0, 4) for y in ys],   # chord mid-point radius, mm
        "theta_deg": [0.0] * 7,                                          # chord mid-point azimuth
        "z": [-13.0, -13.5, -14.0, -14.5, -14.5, -14.0, -13.5],          # chord mid-point height
        "pitch_deg": [36.0, 33.0, 30.0, 28.0, 26.0, 24.0, 22.0],         # chord vs rotor plane; >0: CCW edge raised
        "yaw_deg": [0.0] * 7,                                            # sweep of the chord line in the rotor plane
        "lean_deg": [0.0] * 7,                                           # tilt of the camber direction about the chord
        "half_chord": [19.0, 24.0, 28.0, 30.5, 30.0, 26.0, 19.0],        # normalising half chord for the camber, mm
        "camber": [[0.03, 0.012, 0.0]] * 7,                              # h/(2w) = (1-xi^2) * sum c_k xi^k
    }


_DEFAULT_HALF_WIDTH = [  # (y, half width) of the default flat pattern, mm
    (-7.0, 18.5), (0.0, 19.0), (10.0, 23.5), (20.0, 27.5), (33.0, 30.5), (45.0, 30.0),
    (55.0, 26.0), (61.0, 17.0), (64.0, 10.5), (65.5, 5.0), (66.0, 0.0),
]

_DEFAULT_CACHE = {}


def default_params():
    """Default parameter set (rough dimensions from the briefing; fitted values replace them)."""
    if "p" in _DEFAULT_CACHE:
        return copy.deepcopy(_DEFAULT_CACHE["p"])
    p = {
        "meta": {"units": "mm", "schema": "fanmodel-1", "note": "defaults, not fitted"},
        "global": {"n_blades": 6, "azimuth_deg": 0.0},
        "hub": {
            "r_outer": 39.25,            # wall radius at the virtual sharp top corner (z = 0)
            "z_bottom": -26.0,           # bottom rim
            "draft_deg": 0.0,            # > 0: wall gets wider toward the bottom rim
            "shoulder_fillet": 3.5,
            "recess_r_top": 27.0, "recess_r_floor": 26.0, "recess_depth": 2.5,
            "recess_top_fillet": 0.0, "recess_floor_fillet": 0.0,
            "boss_r_base": 14.75, "boss_r_top": 12.2, "boss_height": 1.2,   # top of boss ABOVE z = 0
            "boss_top_fillet": 0.0, "boss_base_fillet": 0.0,
            "bore_d": 5.0, "bore_across_flat": 4.4, "bore_flat_angle_deg": 0.0,
            "bore_depth": None,          # None = through
            "n_dimples": 3, "dimple_r": 21.0, "dimple_d": 2.0, "dimple_depth": 0.3, "dimple_angle_deg": 30.0,
            # underside (video-informed guess)
            "wall_t": 2.0, "top_t": 2.0,
            "sleeve_d": 11.8, "sleeve_z_end": -16.0,
            "n_ribs": 6, "rib_t": 1.2, "rib_z_end": -9.0, "rib_angle_deg": 0.0,
            "post_circle_r": 29.8, "post_d": 2.75, "post_z_end": -14.0,
            "ring_r": 13.5, "ring_t": 1.2, "ring_z_end": -9.0,   # ring_t = 0 -> no ring
        },
        "blade": {
            "thickness": 1.5,            # t0 at y <= 0
            "thickness_tip": None,       # None = constant; else smooth-step from t0 (y=0) to this at y = thickness_y_tip
            "thickness_y_tip": 66.0,
            "rim_round": 0.0,            # 0 = square rim; else corner radius (<= 0.49 t)
            "y_cut": 0.0,                # saw cut for blade_cut.stl
            "surface": {"degree": 3, "x_range": [-38.0, 38.0], "y_range": [-12.0, 72.0], "ctrl": None},
            "outline": {"ctrl": None, "center": None},
        },
        "design": default_design(),
    }
    # outline: periodic cubic B-spline fitted to the default paddle polygon
    hw = np.array(_DEFAULT_HALF_WIDTH)
    yy = np.linspace(hw[0, 0], hw[-1, 0], 400)
    # smooth half-width via monotone-ish interpolation + elliptical tip cap
    w = np.interp(yy, hw[:, 0], hw[:, 1])
    right = np.column_stack([w, yy])
    left = np.column_stack([-w[::-1], yy[::-1]])
    xb = np.linspace(0.0, w[0], 40)[:-1]
    # start at the bottom centre so that the fitted control polygon is mirror-symmetric
    poly = np.vstack([np.column_stack([xb, np.full(len(xb), yy[0])]), right, left[1:],
                      np.column_stack([-xb[:0:-1], np.full(len(xb) - 1, yy[0])])])
    p["blade"]["outline"]["ctrl"] = outline_from_polygon(poly, 20)["ctrl"]
    ctrl, _ = design_to_surface(p["design"], p["blade"]["surface"], nu=6, nv=7)
    p["blade"]["surface"]["ctrl"] = ctrl
    _DEFAULT_CACHE["p"] = p
    return copy.deepcopy(p)


def load_params(path):
    with open(path) as f:
        return json.load(f)


def _jsonable(o):
    if isinstance(o, dict):
        return {k: _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def save_json(path, obj):
    """Atomic JSON write (temporary file + os.replace)."""
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w") as f:
        json.dump(_jsonable(obj), f, indent=1)
    os.replace(tmp, path)


def save_params(params, path):
    save_json(path, params)


def _walk(params, path):
    node = params
    keys = path.split(".")
    for k in keys[:-1]:
        node = node[int(k)] if isinstance(node, list) else node[k]
    last = keys[-1]
    return node, (int(last) if isinstance(node, list) else last)


def _get(params, path):
    node, k = _walk(params, path)
    return node[k]


def _set(params, path, value):
    node, k = _walk(params, path)
    node[k] = value


def _spec_entries(spec):
    for e in spec:
        if isinstance(e, str):
            e = {"path": e}
        yield e


def pack(params, spec):
    """Flatten a chosen subset of parameters into a vector.

    spec: list of entries, each a path string ("hub.r_outer", "blade.surface.ctrl")
    or a dict {"path", "idx" (flat indices into the leaf array, default all),
    "lo", "hi" (absolute bounds, scalar or per element), "delta" (bounds = x0 +- delta),
    "scale" (vector value = parameter / scale)}.
    Returns (x0, lo, hi, names)."""
    xs, los, his, names = [], [], [], []
    for e in _spec_entries(spec):
        v = np.asarray(_get(params, e["path"]), float)
        flat = v.reshape(-1)
        idx = np.arange(flat.size) if e.get("idx") is None else np.asarray(e["idx"], int)
        sc = float(e.get("scale", 1.0))
        x = flat[idx]
        lo = np.full(x.shape, -np.inf); hi = np.full(x.shape, np.inf)
        if e.get("delta") is not None:
            d = np.broadcast_to(np.asarray(e["delta"], float), x.shape)
            lo, hi = x - d, x + d
        if e.get("lo") is not None:
            lo = np.maximum(lo, np.broadcast_to(np.asarray(e["lo"], float), x.shape))
        if e.get("hi") is not None:
            hi = np.minimum(hi, np.broadcast_to(np.asarray(e["hi"], float), x.shape))
        xs.append(x / sc); los.append(lo / sc); his.append(hi / sc)
        names += [f"{e['path']}[{int(i)}]" if flat.size > 1 else e["path"] for i in idx]
    if not xs:
        return np.zeros(0), np.zeros(0), np.zeros(0), []
    return np.concatenate(xs), np.concatenate(los), np.concatenate(his), names


def unpack(vector, params, spec, copy_params=True):
    """Inverse of pack: returns a (deep-copied) params dict with the vector written back."""
    p = copy.deepcopy(params) if copy_params else params
    vector = np.asarray(vector, float)
    pos = 0
    for e in _spec_entries(spec):
        v = np.array(_get(p, e["path"]), float)
        flat = v.reshape(-1).copy()
        idx = np.arange(flat.size) if e.get("idx") is None else np.asarray(e["idx"], int)
        sc = float(e.get("scale", 1.0))
        flat[idx] = vector[pos:pos + len(idx)] * sc
        pos += len(idx)
        _set(p, e["path"], float(flat[0]) if v.ndim == 0 else flat.reshape(v.shape).tolist())
    if pos != len(vector):
        raise ValueError("vector length does not match spec")
    return p


# ----------------------------------------------------------------------------
# Hub
# ----------------------------------------------------------------------------
def _resolve_fillets(verts, n_arc=10):
    """verts: list of (r, z, fillet_radius) of an open polyline.  Returns
    (segments, polyline): segments = [("line", p0, p1) | ("arc", p0, pm, p1, centre, R)],
    polyline = (N,2) sampled points (arcs sampled with n_arc intervals), and a dict
    index -> (t_in, t_out) tangent points of every filleted vertex."""
    V = np.array([[v[0], v[1]] for v in verts], float)
    R = [float(v[2]) for v in verts]
    n = len(V)
    segs, tang = [], {}
    cur = V[0].copy()
    pts = [cur.copy()]
    for i in range(1, n - 1):
        r = R[i]
        d1 = V[i - 1] - V[i]; l1 = np.linalg.norm(d1)
        d2 = V[i + 1] - V[i]; l2 = np.linalg.norm(d2)
        if r <= 1e-9 or l1 < 1e-9 or l2 < 1e-9:
            if np.linalg.norm(V[i] - cur) > 1e-9:
                segs.append(("line", cur.copy(), V[i].copy())); pts.append(V[i].copy())
            cur = V[i].copy()
            continue
        d1 /= l1; d2 /= l2
        cosang = float(np.clip(np.dot(d1, d2), -1, 1))
        half = 0.5 * math.acos(cosang)
        if half < 1e-6 or abs(half - math.pi / 2) < 1e-6:
            if np.linalg.norm(V[i] - cur) > 1e-9:
                segs.append(("line", cur.copy(), V[i].copy())); pts.append(V[i].copy())
            cur = V[i].copy()
            continue
        L = r / math.tan(half)
        Lmax = 0.98 * min(np.linalg.norm(V[i] - cur), l2 * (0.5 if R[i + 1] > 1e-9 else 1.0))
        if L > Lmax:
            L = Lmax; r = L * math.tan(half)
        t1 = V[i] + d1 * L; t2 = V[i] + d2 * L
        bis = d1 + d2; bis /= np.linalg.norm(bis)
        c = V[i] + bis * (r / math.sin(half))
        a1 = math.atan2(t1[1] - c[1], t1[0] - c[0]); a2 = math.atan2(t2[1] - c[1], t2[0] - c[0])
        da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
        if np.linalg.norm(t1 - cur) > 1e-9:
            segs.append(("line", cur.copy(), t1.copy())); pts.append(t1.copy())
        am = a1 + 0.5 * da
        pm = c + r * np.array([math.cos(am), math.sin(am)])
        segs.append(("arc", t1.copy(), pm, t2.copy(), c.copy(), r))
        for k in range(1, n_arc + 1):
            a = a1 + da * k / n_arc
            pts.append(c + r * np.array([math.cos(a), math.sin(a)]))
        tang[i] = (t1.copy(), t2.copy())
        cur = t2.copy()
    if np.linalg.norm(V[-1] - cur) > 1e-9:
        segs.append(("line", cur.copy(), V[-1].copy())); pts.append(V[-1].copy())
    return segs, np.array(pts), tang


def _hub_dims(h):
    d = {}
    d["tan"] = math.tan(math.radians(h.get("draft_deg", 0.0)))
    d["rb"] = 0.5 * h["bore_d"]
    d["zbt"] = float(h["boss_height"])
    d["zb"] = float(h["z_bottom"])
    d["ro"] = float(h["r_outer"])
    d["rbot"] = d["ro"] + (-d["zb"]) * d["tan"]
    d["dep"] = float(h["recess_depth"])
    d["tt"] = float(h.get("top_t", 2.0)); d["wt"] = float(h.get("wall_t", 2.0))
    d["rsl"] = 0.5 * float(h.get("sleeve_d", 11.8))
    d["zse"] = float(h.get("sleeve_z_end", -16.0))
    d["z_in"] = -d["dep"] - d["tt"]                 # inner (recess) ceiling
    d["z_out"] = -d["tt"]                           # ceiling under the annular face
    d["rin_top"] = d["ro"] + d["tt"] * d["tan"] - d["wt"]
    d["rin_bot"] = d["rbot"] - d["wt"]
    d["fil_in"] = max(float(h.get("shoulder_fillet", 0.0)) - d["wt"], 0.0)
    d["r_step_out"] = float(h["recess_r_top"]) + d["tt"]
    d["r_step_in"] = float(h["recess_r_floor"]) + d["tt"]
    d["stepped"] = d["r_step_out"] < d["rin_top"] - d["fil_in"] - 0.2
    return d


def _hub_vertices(h, underside):
    """Ordered (r, z, fillet) vertices from the bore edge on the boss top, outward over the
    top, down the wall and (underside) back up inside to the bore edge at the sleeve end.
    Travelling along it, the material is on the right-hand side."""
    d = _hub_dims(h)
    through = h.get("bore_depth") is None
    V = [
        (d["rb"], d["zbt"], 0.0),
        (h["boss_r_top"], d["zbt"], h.get("boss_top_fillet", 0.0)),
        (h["boss_r_base"], -d["dep"], h.get("boss_base_fillet", 0.0)),
        (h["recess_r_floor"], -d["dep"], h.get("recess_floor_fillet", 0.0)),
        (h["recess_r_top"], 0.0, h.get("recess_top_fillet", 0.0)),
        (d["ro"], 0.0, h.get("shoulder_fillet", 0.0)),
        (d["rbot"], d["zb"], 0.0),
    ]
    idx = {"boss_top": 1, "boss_base": 2, "recess_floor": 3, "recess_top": 4, "shoulder": 5, "bottom": 6}
    r_end = d["rb"] if through else 0.0
    if not underside:
        V.append((r_end, d["zb"], 0.0))
        z_end = d["zb"]
    else:
        V.append((d["rin_bot"], d["zb"], 0.0))
        if d["stepped"]:
            V += [(d["rin_top"], d["z_out"], d["fil_in"]), (d["r_step_out"], d["z_out"], 0.0),
                  (d["r_step_in"], d["z_in"], 0.0)]
        else:
            V += [(d["ro"] + (-d["z_in"]) * d["tan"] - d["wt"], d["z_in"], d["fil_in"])]
        V += [(d["rsl"], d["z_in"], 0.0), (d["rsl"], d["zse"], 0.0), (r_end, d["zse"], 0.0)]
        z_end = d["zse"]
    return V, idx, d, through, z_end


def hub_profile_segments(params, underside=False):
    """Exact profile (lines + arcs) for the CAD revolve, plus bookkeeping."""
    V, idx, d, through, z_end = _hub_vertices(params["hub"], underside)
    segs, poly, tang = _resolve_fillets(V)
    return {"segments": segs, "polyline": poly, "tangents": tang, "index": idx, "dims": d,
            "through": through, "z_end": z_end, "vertices": V}


def hub_profile(params, underside=False, outer_only=True):
    """Resolved (r, z) polyline of the hub profile (fillets sampled as arcs).
    outer_only: from the bore edge on the boss top to the bottom rim; otherwise the whole
    loop (closed bottom cap, or the cup interior when underside=True)."""
    prof = hub_profile_segments(params, underside)
    poly = prof["polyline"]
    if outer_only:
        zb = prof["dims"]["zb"]; rbot = prof["dims"]["rbot"]
        k = int(np.argmin(np.hypot(poly[:, 0] - rbot, poly[:, 1] - zb)))
        poly = poly[:k + 1]
    return poly


def hub_outer_radius(params, z):
    """Radius of the hub's outer surface (shoulder fillet + wall) at height(s) z.
    Above the shoulder the top-tangent radius is returned, below the rim the rim radius."""
    poly = hub_profile(params)
    h = params["hub"]
    k0 = int(np.argmin(np.hypot(poly[:, 0] - h["recess_r_top"], poly[:, 1])))
    seg = poly[k0 + 1:]                       # from the shoulder top tangent to the bottom rim
    zz = seg[::-1, 1]; rr = seg[::-1, 0]
    return np.interp(np.asarray(z, float), zz, rr)


def _bore_radius(h, phi):
    """Radius of the D-shaped bore outline at fan-frame angle(s) phi."""
    R = 0.5 * h["bore_d"]
    af = h.get("bore_across_flat")
    if af is None or af >= 2 * R - 1e-9:
        return np.full(np.shape(phi), R)
    f = max(af - R, 0.05 * R)
    c = np.cos(np.asarray(phi) - math.radians(h.get("bore_flat_angle_deg", 0.0)))
    return np.where(c * R > f, f / np.maximum(c, 1e-9), R)


def _bore_angles(h, n_seg):
    """n_seg angles; the two samples nearest the D corners are snapped onto them."""
    phi = np.arange(n_seg) * (2 * math.pi / n_seg)
    R = 0.5 * h["bore_d"]; af = h.get("bore_across_flat")
    if af is not None and af < 2 * R - 1e-9:
        f = max(af - R, 0.05 * R)
        a0 = math.radians(h.get("bore_flat_angle_deg", 0.0)); da = math.acos(f / R)
        for a in (a0 - da, a0 + da):
            dif = (phi - a + math.pi) % (2 * math.pi) - math.pi
            k = int(np.argmin(np.abs(dif)))
            phi[k] = phi[k] - dif[k]
    return phi


def _ring_strip(i0, i1, n):
    """Triangles between two rings of n vertices (ring a = i0.., ring b = i1..), outward
    for a profile travelled a -> b with the material on its right."""
    i = np.arange(n); j = (i + 1) % n
    return np.concatenate([np.column_stack([i0 + i, i1 + i, i1 + j]),
                           np.column_stack([i0 + i, i1 + j, i0 + j])])


def _revolve_rings(rings, n_seg, closed, phi_bore=None, h=None):
    """rings: list of ("c", r, z) | ("D", z) | ("axis", z).  Returns triangles (M,3,3)."""
    phi = np.arange(n_seg) * (2 * math.pi / n_seg)
    V = np.zeros((len(rings), n_seg, 3))
    kinds = []
    for a, ring in enumerate(rings):
        if ring[0] == "c":
            V[a, :, 0] = ring[1] * np.cos(phi); V[a, :, 1] = ring[1] * np.sin(phi); V[a, :, 2] = ring[2]
        elif ring[0] == "D":
            rr = _bore_radius(h, phi_bore)
            V[a, :, 0] = rr * np.cos(phi_bore); V[a, :, 1] = rr * np.sin(phi_bore); V[a, :, 2] = ring[1]
        else:
            V[a, :, 2] = ring[1]
        kinds.append(ring[0])
    Vf = V.reshape(-1, 3)
    faces = []
    nr = len(rings)
    pairs = [(a, a + 1) for a in range(nr - 1)] + ([(nr - 1, 0)] if closed else [])
    i = np.arange(n_seg); j = (i + 1) % n_seg
    for a, b in pairs:
        ia, ib = a * n_seg, b * n_seg
        if kinds[a] == "axis" and kinds[b] == "axis":
            continue
        if kinds[a] == "axis":
            faces.append(np.column_stack([ia + i, ib + i, ib + j]))
        elif kinds[b] == "axis":
            faces.append(np.column_stack([ia + i, ib + j, ia + j]))
        else:
            faces.append(_ring_strip(ia, ib, n_seg))
    F = np.concatenate(faces)
    return Vf[F]


def _box_tris(c0, c1):
    """Axis-aligned box [c0, c1] -> 12 outward triangles."""
    x0, y0, z0 = c0; x1, y1, z1 = c1
    v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]])
    f = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
                  [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    return v[f]


def _ceiling_z(d, r):
    """Height of the cup ceiling (inside) at radius r."""
    if not d["stepped"] or r <= d["r_step_in"]:
        return d["z_in"]
    if r >= d["r_step_out"]:
        return d["z_out"]
    return d["z_in"] + (d["z_out"] - d["z_in"]) * (r - d["r_step_in"]) / (d["r_step_out"] - d["r_step_in"])


def hub_underside_primitives(params):
    """Ribs / posts / ring as primitives shared by the mesh and the CAD builder.
    Returns a list of dicts: {"type": "box", "r0", "r1", "half_t", "z0", "z1", "angle"},
    {"type": "cyl", "x", "y", "r", "z0", "z1"}, {"type": "tube", "r0", "r1", "z0", "z1"}."""
    h = params["hub"]; d = _hub_dims(h)
    prims = []
    emb = 0.5 * d["tt"]
    rp = float(h.get("post_circle_r", 0.0)); n_r = int(h.get("n_ribs", 0))
    rt = float(h.get("rib_t", 0.0))
    a0 = math.radians(h.get("rib_angle_deg", 0.0))
    for k in range(n_r):
        ang = a0 + k * 2 * math.pi / n_r
        if rt > 0 and h.get("rib_z_end") is not None:
            r0 = 0.8 * d["rsl"]
            if d["stepped"] and rp > d["r_step_in"]:
                prims.append({"type": "box", "r0": r0, "r1": min(rp, d["r_step_out"]), "half_t": rt / 2,
                              "z0": h["rib_z_end"], "z1": d["z_in"] + emb, "angle": ang})
                prims.append({"type": "box", "r0": d["r_step_in"], "r1": rp, "half_t": rt / 2,
                              "z0": h["rib_z_end"], "z1": d["z_out"] + emb, "angle": ang})
            else:
                prims.append({"type": "box", "r0": r0, "r1": rp, "half_t": rt / 2,
                              "z0": h["rib_z_end"], "z1": d["z_in"] + emb, "angle": ang})
        if h.get("post_d", 0.0) > 0 and h.get("post_z_end") is not None:
            prims.append({"type": "cyl", "x": rp * math.cos(ang), "y": rp * math.sin(ang), "r": 0.5 * h["post_d"],
                          "z0": h["post_z_end"], "z1": _ceiling_z(d, rp - 0.5 * h["post_d"]) + emb})
    if h.get("ring_t", 0.0) > 0 and h.get("ring_r", 0.0) > 0:
        r0 = h["ring_r"] - 0.5 * h["ring_t"]; r1 = h["ring_r"] + 0.5 * h["ring_t"]
        prims.append({"type": "tube", "r0": r0, "r1": r1, "z0": h["ring_z_end"], "z1": _ceiling_z(d, r0) + emb})
    return prims


_HUB_CACHE = {}


def hub_mesh_parts(params, n_seg=128, underside=False):
    """Hub components as a list of (primitive or None, triangles): first the revolved body
    with the D-bore (None), then (underside) the ribs / posts / ring primitives of
    hub_underside_primitives.  Every component is closed and outward oriented."""
    h = params["hub"]
    key = (json.dumps(h, sort_keys=True), int(n_seg), bool(underside))
    if key in _HUB_CACHE:
        return _HUB_CACHE[key]
    prof = hub_profile_segments(params, underside)
    poly = prof["polyline"]; d = prof["dims"]; through = prof["through"]; z_end = prof["z_end"]
    rings = []
    if through:
        rings.append(("D", z_end))
    else:
        zbf = d["zbt"] - float(h["bore_depth"])
        rings += [("axis", zbf), ("D", zbf)]
    rings.append(("D", d["zbt"]))
    for r, z in poly[1:-1]:
        rings.append(("c", float(r), float(z)))
    if not through:
        rings.append(("axis", z_end))
    parts = [(None, _revolve_rings(rings, n_seg, closed=through, phi_bore=_bore_angles(h, n_seg), h=h))]
    if underside:
        for pr in hub_underside_primitives(params):
            if pr["type"] == "box":
                t = _box_tris((pr["r0"], -pr["half_t"], pr["z0"]), (pr["r1"], pr["half_t"], pr["z1"]))
                t = t @ rotz(pr["angle"]).T
            elif pr["type"] == "cyl":
                rg = [("axis", pr["z1"]), ("c", pr["r"], pr["z1"]), ("c", pr["r"], pr["z0"]), ("axis", pr["z0"])]
                t = _revolve_rings(rg, 16, closed=False) + np.array([pr["x"], pr["y"], 0.0])
            else:
                rg = [("c", pr["r0"], pr["z1"]), ("c", pr["r1"], pr["z1"]), ("c", pr["r1"], pr["z0"]),
                      ("c", pr["r0"], pr["z0"])]
                t = _revolve_rings(rg, n_seg, closed=True)
            parts.append((pr, t))
    if len(_HUB_CACHE) > 16:
        _HUB_CACHE.clear()
    _HUB_CACHE[key] = parts
    return parts


_HUB_MERGED = {}


def hub_mesh(params, n_seg=128, underside=False):
    """Triangles (M,3,3) of the hub: closed, outward oriented.  underside=False: solid puck
    closed at the bottom rim; True: thin-walled cup with sleeve, ribs, posts and ring (the
    ribs / posts / ring are separate closed components overlapping the body).
    The 3 dimples are NOT meshed (see hub_features)."""
    key = (json.dumps(params["hub"], sort_keys=True), int(n_seg), bool(underside))
    out = _HUB_MERGED.get(key)
    if out is None:
        out = np.concatenate([t for _, t in hub_mesh_parts(params, n_seg, underside)])
        if len(_HUB_MERGED) > 16:
            _HUB_MERGED.clear()
        _HUB_MERGED[key] = out
    return out


def points_in_primitive(P, pr, margin=0.0):
    """Boolean mask of points (N,3) inside an underside primitive (grown by margin)."""
    P = np.asarray(P, float)
    zin = (P[:, 2] > pr["z0"] - margin) & (P[:, 2] < pr["z1"] + margin)
    if pr["type"] == "box":
        c, s = math.cos(pr["angle"]), math.sin(pr["angle"])
        u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c
        return zin & (u > pr["r0"] - margin) & (u < pr["r1"] + margin) & (np.abs(v) < pr["half_t"] + margin)
    if pr["type"] == "cyl":
        return zin & (np.hypot(P[:, 0] - pr["x"], P[:, 1] - pr["y"]) < pr["r"] + margin)
    r = np.hypot(P[:, 0], P[:, 1])
    return zin & (r > pr["r0"] - margin) & (r < pr["r1"] + margin)


def points_in_hub_body(params, P, underside=True):
    """Boolean mask of points (N,3) inside the revolved hub body (bore treated as round)."""
    poly = hub_profile(params, underside=underside, outer_only=False)
    P = np.asarray(P, float)
    return _points_in_polygon(np.column_stack([np.hypot(P[:, 0], P[:, 1]), P[:, 2]]), poly)


def hub_features(params):
    """Named circles {name: {"r", "z", ...}} of the hub (fan frame, mm), the dimple
    centres and the bore description."""
    h = params["hub"]
    prof = hub_profile_segments(params, underside=True)
    d = prof["dims"]; tang = prof["tangents"]; ix = prof["index"]
    c = {}

    def edge(name, vi, fallback):
        # for a filleted vertex report the virtual sharp corner, flagged
        c[name] = {"r": float(fallback[0]), "z": float(fallback[1]), "virtual": vi in tang}

    edge("boss_top_edge", ix["boss_top"], (h["boss_r_top"], d["zbt"]))
    edge("boss_base", ix["boss_base"], (h["boss_r_base"], -d["dep"]))
    edge("recess_floor_edge", ix["recess_floor"], (h["recess_r_floor"], -d["dep"]))
    edge("recess_top_edge", ix["recess_top"], (h["recess_r_top"], 0.0))
    c["wall_bottom_rim"] = {"r": d["rbot"], "z": d["zb"], "virtual": False}
    c["bore"] = {"r": d["rb"], "z": d["zbt"], "virtual": False}
    c["outer_radius_at_top_face_plane"] = {"r": d["ro"], "z": 0.0, "virtual": ix["shoulder"] in tang}
    if ix["shoulder"] in tang:
        t1, t2 = tang[ix["shoulder"]]
        c["shoulder_tangent_on_top"] = {"r": float(t1[0]), "z": float(t1[1]), "virtual": False}
        c["shoulder_tangent_on_wall"] = {"r": float(t2[0]), "z": float(t2[1]), "virtual": False}
    else:
        c["shoulder_tangent_on_top"] = {"r": d["ro"], "z": 0.0, "virtual": False}
        c["shoulder_tangent_on_wall"] = {"r": d["ro"], "z": 0.0, "virtual": False}
    outer = hub_profile(params)
    k = int(np.argmax(outer[:, 0] + 1e-9 * outer[:, 1]))     # widest; ties -> the highest point
    c["wall_widest"] = {"r": float(outer[k, 0]), "z": float(outer[k, 1]), "virtual": False}
    c["wall_bottom_rim_inner"] = {"r": d["rin_bot"], "z": d["zb"], "virtual": False}
    c["sleeve_end_outer"] = {"r": d["rsl"], "z": d["zse"], "virtual": False}
    for nm in c:
        c[nm]["r"] = float(c[nm]["r"]); c[nm]["z"] = float(c[nm]["z"])
    dimples = []
    for k in range(int(h.get("n_dimples", 0))):
        a = math.radians(h.get("dimple_angle_deg", 0.0)) + k * 2 * math.pi / max(int(h["n_dimples"]), 1)
        dimples.append({"x": h["dimple_r"] * math.cos(a), "y": h["dimple_r"] * math.sin(a), "z": -d["dep"],
                        "d": h.get("dimple_d", 0.0), "depth": h.get("dimple_depth", 0.0)})
    R = d["rb"]; af = h.get("bore_across_flat")
    bore = {"d": 2 * R, "across_flat": af, "flat_angle_deg": h.get("bore_flat_angle_deg", 0.0),
            "flat_distance_from_axis": None if af is None else af - R,
            "through": h.get("bore_depth") is None, "depth": h.get("bore_depth")}
    return {"circles": c, "dimples": dimples, "bore": bore}


# ----------------------------------------------------------------------------
# Blade
# ----------------------------------------------------------------------------
class Blade:
    """Numerical view of params['blade'] (mid-surface B-spline, outline, thickness)."""

    def __init__(self, params):
        b = params["blade"]; s = b["surface"]
        self.P = np.asarray(s["ctrl"], float)
        if self.P.ndim != 3 or self.P.shape[2] != 3:
            raise ValueError("blade.surface.ctrl must be (nu, nv, 3)")
        self.nu, self.nv = self.P.shape[:2]
        self.Pf = self.P.reshape(-1, 3)
        self.deg = int(s.get("degree", 3))
        self.xr = (float(s["x_range"][0]), float(s["x_range"][1]))
        self.yr = (float(s["y_range"][0]), float(s["y_range"][1]))
        self.ku = clamped_uniform_knots(self.nu, self.deg, *self.xr)
        self.kv = clamped_uniform_knots(self.nv, self.deg, *self.yr)
        o = b["outline"]
        self.O = np.asarray(o["ctrl"], float)
        self.K = len(self.O)
        if self.K < 4:
            raise ValueError("outline needs at least 4 control points")
        self.center = (self.O.mean(axis=0) if o.get("center") is None else np.asarray(o["center"], float))
        self.ccw = _polygon_area(self.O) > 0
        self.t0 = float(b["thickness"])
        self.t_tip = b.get("thickness_tip")
        self.y_tip = float(b.get("thickness_y_tip", 66.0))
        self.rim_round = float(b.get("rim_round", 0.0) or 0.0)
        self.y_cut = float(b.get("y_cut", 0.0))
        g = params.get("global", {})
        self.n_blades = int(g.get("n_blades", 6))
        self.azimuth = math.radians(g.get("azimuth_deg", 0.0))

    # -- surface --------------------------------------------------------------
    def basis(self, x, y, du=0, dv=0):
        """(N, nu*nv) matrix B with S = B @ ctrl.reshape(-1, 3) (or its derivative)."""
        Bu = bspline_basis(self.ku, self.deg, x, du)
        Bv = bspline_basis(self.kv, self.deg, y, dv)
        return (Bu[:, :, None] * Bv[:, None, :]).reshape(len(Bu), -1)

    def eval(self, x, y):
        """Positions, first derivatives and unit normals at pattern points (x, y)."""
        x = np.atleast_1d(np.asarray(x, float)); y = np.atleast_1d(np.asarray(y, float))
        Bu = bspline_basis(self.ku, self.deg, x); Bv = bspline_basis(self.kv, self.deg, y)
        Bu1 = bspline_basis(self.ku, self.deg, x, 1); Bv1 = bspline_basis(self.kv, self.deg, y, 1)
        S = np.einsum("ni,nj,ijk->nk", Bu, Bv, self.P)
        Su = np.einsum("ni,nj,ijk->nk", Bu1, Bv, self.P)
        Sv = np.einsum("ni,nj,ijk->nk", Bu, Bv1, self.P)
        n = np.cross(Su, Sv)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-300)
        return S, Su, Sv, n

    def thickness(self, y):
        y = np.asarray(y, float)
        if self.t_tip is None:
            return np.full(y.shape, self.t0)
        s = np.clip(y / self.y_tip, 0.0, 1.0)
        return self.t0 + (float(self.t_tip) - self.t0) * s * s * (3 - 2 * s)

    # -- outline --------------------------------------------------------------
    def outline_s(self, n):
        """n curve parameters, ordered so that the sampled outline is counter-clockwise."""
        s = np.arange(n) * (self.K / n)
        return s if self.ccw else (-s) % self.K

    def outline(self, s, deriv=0):
        return periodic_cubic_basis(self.K, s, deriv) @ self.O

    def rot(self, k=0):
        return rotz(self.azimuth + k * 2 * math.pi / self.n_blades)


_TOPO_CACHE = {}
_GRID_CACHE = {}


def _disc_topology(n_th, n_rings):
    """Fixed topology of the thin solid over a mapped disc: vertex 0 = centre, ring j
    (1..n_rings) = 1 + (j-1)*n_th + i.  Vertices of the solid: [top (Nv); bottom (Nv)]."""
    key = (n_th, n_rings)
    if key in _TOPO_CACHE:
        return _TOPO_CACHE[key]
    i = np.arange(n_th); j = (i + 1) % n_th
    top = [np.column_stack([np.zeros(n_th, int), 1 + i, 1 + j])]
    for r in range(1, n_rings):
        a = 1 + (r - 1) * n_th; b = 1 + r * n_th
        top.append(np.column_stack([a + i, b + i, b + j]))
        top.append(np.column_stack([a + i, b + j, a + j]))
    top = np.concatenate(top)
    nv = 1 + n_th * n_rings
    bot = top[:, ::-1] + nv
    rb = 1 + (n_rings - 1) * n_th          # boundary ring start
    rim = np.concatenate([np.column_stack([rb + i, nv + rb + i, nv + rb + j]),
                          np.column_stack([rb + i, nv + rb + j, rb + j])])
    topo = {"F": np.concatenate([top, bot, rim]), "n_mid": nv, "n_top": len(top), "n_rim": len(rim),
            "boundary": rb + i, "F_top": top}
    _TOPO_CACHE[key] = topo
    return topo


def _grid_from_boundary(blade, bxy, center, n_rings, bnormal=None):
    """Mapped-disc sample grid: centre + rho_j * (boundary - centre), plus (rounded rim)
    extra rings stepping from the inset boundary out to the boundary."""
    n_th = len(bxy)
    r = min(blade.rim_round, 0.49 * blade.t0)
    n_extra = 3 if (r > 0 and bnormal is not None) else 0
    inner = bxy - r * bnormal if n_extra else bxy
    rho = np.arange(1, n_rings + 1) / n_rings
    rings = [center[None, :] + rho[j] * (inner - center[None, :]) for j in range(n_rings)]
    dh = [np.zeros(n_th) for _ in range(n_rings)]
    for k in range(1, n_extra + 1):
        phi = 0.5 * math.pi * k / n_extra
        rings.append(bxy - r * (1 - math.sin(phi)) * bnormal)
        dh.append(np.full(n_th, r * (1 - math.cos(phi))))
    xy = np.vstack([center[None, :]] + rings)
    dh = np.concatenate([[0.0]] + dh)
    topo = _disc_topology(n_th, n_rings + n_extra)
    return {"xy": xy, "dh": dh, "topo": topo,
            "A": blade.basis(xy[:, 0], xy[:, 1]),
            "Au": blade.basis(xy[:, 0], xy[:, 1], 1, 0),
            "Av": blade.basis(xy[:, 0], xy[:, 1], 0, 1)}


def _blade_grid(blade, res=None):
    res = tuple(res) if res is not None else DEFAULT_RES
    key = (blade.O.tobytes(), blade.center.tobytes(), blade.xr, blade.yr, blade.nu, blade.nv, blade.deg, res,
           blade.rim_round, blade.t0)
    g = _GRID_CACHE.get(key)
    if g is None:
        n_th, n_r = res
        s = blade.outline_s(n_th)
        bxy = blade.outline(s)
        bn = None
        if blade.rim_round > 0:
            d = blade.outline(s, 1) * (1.0 if blade.ccw else -1.0)
            bn = np.column_stack([d[:, 1], -d[:, 0]])
            bn /= np.linalg.norm(bn, axis=1, keepdims=True)
        g = _grid_from_boundary(blade, bxy, blade.center, n_r, bn)
        g["s"] = s
        if len(_GRID_CACHE) > 32:
            _GRID_CACHE.clear()
        _GRID_CACHE[key] = g
    return g


def _thin_solid(blade, g):
    """Vertices [top; bottom] of the thickened blade over grid g."""
    Pf = blade.Pf
    M = g["A"] @ Pf
    n = np.cross(g["Au"] @ Pf, g["Av"] @ Pf)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    hh = (0.5 * blade.thickness(g["xy"][:, 1]) - g["dh"])[:, None]
    return np.concatenate([M + hh * n, M - hh * n])


def blade_basis(params, res=None):
    """Linear basis of the mid-surface samples for the current outline:
    mid_vertices = A @ ctrl.reshape(-1, 3) (ctrl flattened as [i*nv + j]); Au, Av give
    the derivatives.  'faces' index the solid's vertex array [mid + h n ; mid - h n]."""
    blade = Blade(params)
    g = _blade_grid(blade, res)
    return {"xy": g["xy"], "A": g["A"], "Au": g["Au"], "Av": g["Av"], "faces": g["topo"]["F"],
            "faces_top": g["topo"]["F_top"], "n_mid": g["topo"]["n_mid"], "boundary": g["topo"]["boundary"],
            "dh": g["dh"], "half_thickness": 0.5 * blade.thickness(g["xy"][:, 1]) - g["dh"]}


def blade_eval(params, x, y, k=0):
    """Positions, first derivatives (d/dx, d/dy) and unit normals of the mid-surface of
    blade k at pattern points (x, y)."""
    blade = Blade(params)
    S, Su, Sv, n = blade.eval(x, y)
    R = blade.rot(k).T
    return {"S": S @ R, "Su": Su @ R, "Sv": Sv @ R, "n": n @ R}


def blade_mesh(params, k=0, res=None, return_vertices=False):
    """(M,3,3) triangles of blade k: closed thin solid (+t/2 face, -t/2 face, rim), outward
    oriented, fixed topology for a fixed resolution."""
    blade = Blade(params)
    g = _blade_grid(blade, res)
    V = _thin_solid(blade, g) @ blade.rot(k).T
    if return_vertices:
        return V, g["topo"]["F"]
    return V[g["topo"]["F"]]


def outline_polygon(params, n=400):
    """Outline as a counter-clockwise polygon (n,2) in pattern mm."""
    blade = Blade(params)
    return blade.outline(blade.outline_s(n))


def _cut_boundary(blade, y_cut, n_th):
    """Boundary polygon (n_th points, CCW) of the outline part with y >= y_cut."""
    poly = blade.outline(blade.outline_s(1200))
    above = poly[:, 1] >= y_cut
    if above.all():
        idx = np.linspace(0, len(poly), n_th, endpoint=False).astype(int)
        return poly[idx], None
    if not above.any():
        raise ValueError("y_cut above the blade tip")
    n = len(poly)
    # longest run of consecutive 'above' samples (cyclic)
    start = [i for i in range(n) if above[i] and not above[i - 1]]
    best = None
    for s0 in start:
        ln = 0
        while above[(s0 + ln) % n] and ln < n:
            ln += 1
        if best is None or ln > best[1]:
            best = (s0, ln)
    s0, ln = best
    run = poly[(s0 + np.arange(ln)) % n]
    pa, pb = poly[(s0 - 1) % n], run[0]
    qa, qb = run[-1], poly[(s0 + ln) % n]
    p_in = pa + (pb - pa) * (y_cut - pa[1]) / (pb[1] - pa[1])
    p_out = qa + (qb - qa) * (y_cut - qa[1]) / (qb[1] - qa[1])
    arc = np.vstack([p_in, run, p_out])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(arc, axis=0), axis=1))])
    chord = np.linalg.norm(p_in - p_out)
    n_cut = max(int(round(n_th * chord / (L[-1] + chord))), 4)
    n_arc = n_th - n_cut
    sa = np.linspace(0, L[-1], n_arc + 1)
    arc_s = np.column_stack([np.interp(sa, L, arc[:, 0]), np.interp(sa, L, arc[:, 1])])
    tt = np.arange(1, n_cut) / n_cut
    cut = p_out[None, :] + tt[:, None] * (p_in - p_out)[None, :]
    return np.vstack([arc_s, cut]), (p_in, p_out)


def blade_cut_mesh(params, k=0, res=None, y_cut=None):
    """Blade k as sawn off along the pattern line y = y_cut (default blade.y_cut):
    closed thin solid of the part with y >= y_cut."""
    blade = Blade(params)
    res = tuple(res) if res is not None else DEFAULT_RES
    yc = blade.y_cut if y_cut is None else float(y_cut)
    bxy, _ = _cut_boundary(blade, yc, res[0])
    rr = blade.rim_round
    blade.rim_round = 0.0
    g = _grid_from_boundary(blade, bxy, bxy.mean(axis=0), res[1])
    blade.rim_round = rr
    V = _thin_solid(blade, g) @ blade.rot(k).T
    return V[g["topo"]["F"]]


def blade_rim_curves(params, n=200, k=0):
    """3D polylines of the rim of blade k at n outline samples (counter-clockwise in the
    pattern): mid-surface, +t/2 face ('top') and -t/2 face ('bot'), with the pattern
    coordinates, unit surface normals, unit rim tangents and the unit in-surface outward
    directions (tangent x normal)."""
    blade = Blade(params)
    key = ("rim", blade.O.tobytes(), blade.xr, blade.yr, blade.nu, blade.nv, blade.deg, int(n))
    c = _GRID_CACHE.get(key)
    if c is None:
        s = blade.outline_s(n)
        xy = blade.outline(s)
        dxy = blade.outline(s, 1) * (1.0 if blade.ccw else -1.0)
        c = {"s": s, "xy": xy, "dxy": dxy, "A": blade.basis(xy[:, 0], xy[:, 1]),
             "Au": blade.basis(xy[:, 0], xy[:, 1], 1, 0), "Av": blade.basis(xy[:, 0], xy[:, 1], 0, 1)}
        if len(_GRID_CACHE) > 32:
            _GRID_CACHE.clear()
        _GRID_CACHE[key] = c
    Pf = blade.Pf
    M = c["A"] @ Pf; Su = c["Au"] @ Pf; Sv = c["Av"] @ Pf
    nrm = np.cross(Su, Sv); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    T = Su * c["dxy"][:, :1] + Sv * c["dxy"][:, 1:]
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    out = np.cross(T, nrm)
    hh = (0.5 * blade.thickness(c["xy"][:, 1]) - min(blade.rim_round, 0.49 * blade.t0))[:, None]
    R = blade.rot(k).T
    M = M @ R; nrm = nrm @ R; T = T @ R; out = out @ R
    return {"s": c["s"], "xy": c["xy"], "mid": M, "top": M + hh * nrm, "bot": M - hh * nrm,
            "normal": nrm, "tangent": T, "outward": out, "half_thickness": hh[:, 0]}


def _outline_x_extent(blade, y):
    poly = blade.outline(blade.outline_s(1600))
    y0 = poly[:, 1]; y1 = np.roll(y0, -1)
    x0 = poly[:, 0]; x1 = np.roll(x0, -1)
    m = (y0 > y) != (y1 > y)
    if m.sum() < 2:
        return None
    xi = x0[m] + (y - y0[m]) * (x1[m] - x0[m]) / (y1[m] - y0[m])
    return float(xi.min()), float(xi.max())


def section_curve(params, y, n=101, k=0):
    """Mid-surface curve along the pattern line y = const (a saw cut), between the outline
    edges.  Returns the 3D polyline and its 2D profile developed into the best-fit plane,
    chord-normalised: xi in [0,1] from the x<0 (left) end to the x>0 (right) end, eta > 0
    on the +normal (+Z-ish) side of the chord."""
    blade = Blade(params)
    ext = _outline_x_extent(blade, float(y))
    if ext is None:
        return None
    x = np.linspace(ext[0], ext[1], n)
    S, Su, Sv, nrm = blade.eval(x, np.full(n, float(y)))
    R = blade.rot(k).T
    S = S @ R; nrm = nrm @ R; Su = Su @ R
    c0 = S.mean(axis=0)
    _, sv, vt = np.linalg.svd(S - c0, full_matrices=False)
    chord = S[-1] - S[0]
    L = float(np.linalg.norm(chord))
    e1 = chord / L
    pn = vt[2] - np.dot(vt[2], e1) * e1          # plane normal, made orthogonal to the chord
    pn /= np.linalg.norm(pn)
    e2 = np.cross(pn, e1)
    if np.dot(e2, nrm.mean(axis=0)) < 0:
        e2 = -e2; pn = -pn
    d = S - S[0]
    xi = d @ e1 / L; eta = d @ e2 / L
    arc = float(np.sum(np.linalg.norm(np.diff(S, axis=0), axis=1)))
    mid = 0.5 * (S[0] + S[-1])
    return {"y": float(y), "x": x, "x_left": ext[0], "x_right": ext[1], "points": S, "normals": nrm,
            "profile": np.column_stack([xi, eta]), "chord_mm": L, "arc_mm": arc,
            "pattern_width_mm": ext[1] - ext[0],
            "max_camber": float(eta[np.argmax(np.abs(eta))]), "camber_range": [float(eta.min()), float(eta.max())],
            "out_of_plane_rms_mm": float(sv[2] / math.sqrt(n)),
            "pitch_deg": float(math.degrees(math.asin(np.clip(-e1[2], -1, 1)))),
            "chord_mid": mid, "chord_mid_r": float(math.hypot(mid[0], mid[1])), "chord_mid_z": float(mid[2]),
            "plane_normal": pn, "chord_dir": e1}


def flat_pattern(params, n=400, y_min=None):
    """Outline polygon in pattern mm plus isometry-defect statistics of the mapping
    pattern -> surface (first fundamental form E-1, F, G-1 over the blade, y >= y_min,
    default y_cut).  For an exact isometry all three vanish."""
    blade = Blade(params)
    poly = blade.outline(blade.outline_s(n))
    g = _blade_grid(blade)
    y_min = blade.y_cut if y_min is None else y_min
    m = g["xy"][:, 1] >= y_min
    Su = g["Au"][m] @ blade.Pf; Sv = g["Av"][m] @ blade.Pf
    E = np.sum(Su * Su, axis=1) - 1; F = np.sum(Su * Sv, axis=1); G = np.sum(Sv * Sv, axis=1) - 1

    def st(a):
        return {"mean": float(a.mean()), "rms": float(np.sqrt(np.mean(a * a))), "max_abs": float(np.abs(a).max())}

    widths = {}
    for yy in np.arange(0.0, poly[:, 1].max(), 10.0):
        e = _outline_x_extent(blade, float(yy) + 1e-6)
        if e is not None:
            widths[f"{yy:g}"] = e[1] - e[0]
    dom = bool(poly[:, 0].min() >= blade.xr[0] and poly[:, 0].max() <= blade.xr[1] and
               poly[:, 1].min() >= blade.yr[0] and poly[:, 1].max() <= blade.yr[1])
    return {"outline": poly, "area_mm2": abs(_polygon_area(poly)),
            "perimeter_mm": float(np.sum(np.linalg.norm(poly - np.roll(poly, -1, axis=0), axis=1))),
            "x_min": float(poly[:, 0].min()), "x_max": float(poly[:, 0].max()),
            "y_min": float(poly[:, 1].min()), "y_tip": float(poly[:, 1].max()),
            "width_at_y_mm": widths, "outline_inside_surface_domain": dom,
            "isometry": {"E_minus_1": st(E), "F": st(F), "G_minus_1": st(G), "n_samples": int(m.sum()),
                         "y_min": float(y_min)}}


def root_curve(params, n=61, k=0):
    """Intersection polyline of the mid-surface of blade k with the hub's outer surface
    (shoulder fillet + wall), sampled at n pattern abscissae across the outline.
    Returns pattern coords, 3D points, 'valid' (a crossing exists inside the outline) and
    'on_wall' (the crossing lies between the bottom rim and the top face)."""
    blade = Blade(params)
    h = params["hub"]
    poly = blade.outline(blade.outline_s(800))
    xs = np.linspace(poly[:, 0].min(), poly[:, 0].max(), n + 2)[1:-1]
    ny = 97
    ys = np.linspace(blade.yr[0], blade.yr[1], ny)
    X = np.repeat(xs, ny); Y = np.tile(ys, n)

    def f(x, y):
        S = np.einsum("ni,nj,ijk->nk", bspline_basis(blade.ku, blade.deg, x),
                      bspline_basis(blade.kv, blade.deg, y), blade.P)
        return np.hypot(S[:, 0], S[:, 1]) - hub_outer_radius(params, S[:, 2]), S

    F, _ = f(X, Y)
    F = F.reshape(n, ny)
    ya = np.full(n, np.nan); yb = np.full(n, np.nan)
    for i in range(n):
        sgn = F[i] > 0
        cr = np.nonzero(~sgn[:-1] & sgn[1:])[0]
        if len(cr):
            j = cr[np.argmin(np.abs(ys[cr]))]     # the crossing closest to the root cut y = 0
            ya[i], yb[i] = ys[j], ys[j + 1]
    valid = ~np.isnan(ya)
    a = np.where(valid, ya, 0.0); b = np.where(valid, yb, 1.0)
    for _ in range(40):
        mid = 0.5 * (a + b)
        fm, _ = f(xs, mid)
        pos = fm > 0
        b = np.where(pos, mid, b); a = np.where(pos, a, mid)
    yr = 0.5 * (a + b)
    _, S = f(xs, yr)
    inside = _points_in_polygon(np.column_stack([xs, yr]), poly)
    valid &= inside
    zb = float(h["z_bottom"])
    on_wall = valid & (S[:, 2] >= zb - 1e-6) & (S[:, 2] <= 1e-6)
    return {"xy": np.column_stack([xs, yr]), "points": S @ blade.rot(k).T, "valid": valid, "on_wall": on_wall}


# ----------------------------------------------------------------------------
# Whole fan
# ----------------------------------------------------------------------------
def fan_mesh(params, missing=(), res=None, underside=False, n_seg=128):
    """Hub + blades.  Returns {"hub": tris, "blades": {k: tris}, "tris": merged (M,3,3),
    "part": per-triangle part id (-1 hub, k blade)}.  'missing' lists removed blades."""
    blade = Blade(params)
    g = _blade_grid(blade, res)
    V0 = _thin_solid(blade, g)
    F = g["topo"]["F"]
    hub = hub_mesh(params, n_seg=n_seg, underside=underside)
    parts = [hub]; ids = [np.full(len(hub), -1, int)]
    blades = {}
    for k in range(blade.n_blades):
        if k in missing:
            continue
        t = (V0 @ blade.rot(k).T)[F]
        blades[k] = t
        parts.append(t); ids.append(np.full(len(t), k, int))
    return {"hub": hub, "blades": blades, "tris": np.concatenate(parts), "part": np.concatenate(ids)}


def lowest_point(params, res=None):
    """Lowest point of the fan (min z): on blade 0 (all blades are equivalent) or the hub
    rim.  When the fan lies closed-face-up on a bench, the bench plane is z = this z."""
    blade = Blade(params)
    g = _blade_grid(blade, res)
    V = _thin_solid(blade, g) @ blade.rot(0).T
    i = int(np.argmin(V[:, 2]))
    nm = g["topo"]["n_mid"]
    zb = float(params["hub"]["z_bottom"])
    out = {"z": float(V[i, 2]), "point": V[i].tolist(), "pattern_xy": g["xy"][i % nm].tolist(), "part": "blade",
           "hub_bottom_z": zb}
    if zb < out["z"]:
        out.update({"z": zb, "part": "hub", "point": None, "pattern_xy": None})
    return out


def axial_extent(params, res=None):
    """(z_min, z_max) of the whole fan and of the blades alone."""
    blade = Blade(params)
    V = _thin_solid(blade, _blade_grid(blade, res))
    h = params["hub"]
    zb = (float(V[:, 2].min()), float(V[:, 2].max()))
    zh = (float(h["z_bottom"]), float(max(h["boss_height"], 0.0)))
    r_tip = float(np.hypot(V[:, 0], V[:, 1]).max())
    return {"z_min": min(zb[0], zh[0]), "z_max": max(zb[1], zh[1]), "blade_z": zb, "hub_z": zh,
            "tip_radius": r_tip}


def check_params(params):
    """Cheap sanity report (list of warning strings)."""
    w = []
    blade = Blade(params)
    fp = flat_pattern(params)
    if not fp["outline_inside_surface_domain"]:
        w.append("outline leaves the surface rectangle: the kernel clamps (x, y) there, CAD would extrapolate")
    poly = fp["outline"]
    ctr = blade.center
    d = poly - ctr
    ang = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    if np.any(np.diff(ang) <= 0):
        w.append("outline is not star-shaped about its centre: the mapped-disc mesh folds")
    S, Su, Sv, n = blade.eval(poly[:, 0], poly[:, 1])
    if np.min(np.linalg.norm(np.cross(Su, Sv), axis=1)) < 0.2:
        w.append("surface is nearly degenerate (|Su x Sv| < 0.2) on the outline")
    h = params["hub"]
    if h["recess_r_floor"] > h["recess_r_top"] or h["boss_r_top"] > h["boss_r_base"]:
        w.append("recess / boss radii are not ordered")
    return w


# ----------------------------------------------------------------------------
# Convenience layer: intuitive design parameters -> control net
# ----------------------------------------------------------------------------
def _interp_stations(ys, vals, y):
    """C2 natural cubic spline through the stations, linear extrapolation outside."""
    ys = np.asarray(ys, float); vals = np.asarray(vals, float)
    if len(ys) == 1:
        return np.broadcast_to(vals[0], np.shape(y) + vals.shape[1:]).copy()
    if len(ys) == 2:
        t = (np.asarray(y, float) - ys[0]) / (ys[1] - ys[0])
        return vals[0] + (vals[1] - vals[0]) * (t[..., None] if vals.ndim > 1 else t)
    n = len(ys); hgt = np.diff(ys)
    A = np.zeros((n, n)); rhs = np.zeros((n,) + vals.shape[1:])
    A[0, 0] = A[-1, -1] = 1.0
    for i in range(1, n - 1):
        A[i, i - 1] = hgt[i - 1]; A[i, i] = 2 * (hgt[i - 1] + hgt[i]); A[i, i + 1] = hgt[i]
        rhs[i] = 6 * ((vals[i + 1] - vals[i]) / hgt[i] - (vals[i] - vals[i - 1]) / hgt[i - 1])
    M = np.linalg.solve(A, rhs)
    y = np.asarray(y, float)
    yc = np.clip(y, ys[0], ys[-1])
    i = np.clip(np.searchsorted(ys, yc, side="right") - 1, 0, n - 2)
    hh = hgt[i]; a = (ys[i + 1] - yc) / hh; b = (yc - ys[i]) / hh
    ex = (lambda v: v[..., None]) if vals.ndim > 1 else (lambda v: v)
    val = ex(a) * vals[i] + ex(b) * vals[i + 1] + ex((a ** 3 - a) * hh * hh / 6) * M[i] + ex((b ** 3 - b) * hh * hh / 6) * M[i + 1]
    der = (vals[i + 1] - vals[i]) / ex(hh) + ex(-(3 * a * a - 1) * hh / 6) * M[i] + ex((3 * b * b - 1) * hh / 6) * M[i + 1]
    return val + ex(y - yc) * der


def design_grid(design, x, y):
    """Lofted grid G[ix, iy, 3] of the design surface at pattern abscissae x and y.

    At every y the section is a camber line, parametrised by its arc length x from the
    chord mid-point region, placed in the frame of the station:
      M = chord mid-point (r, theta, z) in cylindrical coordinates;
      c = chord direction: clockwise tangential (-e_theta), rotated by yaw about Z (yaw > 0:
          the right/clockwise end is further out), then pitched by 'pitch' (pitch > 0: the
          x < 0 / counter-clockwise edge is raised, the x > 0 edge lowered);
      n = camber direction, perpendicular to c (+Z-ish), tilted by 'lean' about c;
      camber height h(xi)/(2w) = (1 - xi^2) * sum_k c_k xi^k, xi = X/w, w = half_chord
          (c_0: arc camber, c_1: S-shape / reflex); straight tangent extension for |xi| > 1.
    """
    ys = design["stations_y"]
    y = np.asarray(y, float); x = np.asarray(x, float)
    r = _interp_stations(ys, design["r"], y)
    th = np.radians(_interp_stations(ys, design["theta_deg"], y))
    z = _interp_stations(ys, design["z"], y)
    be = np.radians(_interp_stations(ys, design["pitch_deg"], y))
    ps = np.radians(_interp_stations(ys, design.get("yaw_deg", [0.0] * len(ys)), y))
    la = np.radians(_interp_stations(ys, design.get("lean_deg", [0.0] * len(ys)), y))
    w = np.maximum(_interp_stations(ys, design["half_chord"], y), 1.0)
    cam = _interp_stations(ys, np.asarray(design["camber"], float), y)
    er = np.column_stack([np.cos(th), np.sin(th), np.zeros_like(th)])
    et = np.column_stack([-np.sin(th), np.cos(th), np.zeros_like(th)])
    ez = np.array([0.0, 0.0, 1.0])
    c1 = -np.cos(ps)[:, None] * et + np.sin(ps)[:, None] * er
    s1 = np.cos(ps)[:, None] * er + np.sin(ps)[:, None] * et
    c = np.cos(be)[:, None] * c1 - np.sin(be)[:, None] * ez
    n0 = np.cross(c, s1)
    nn = np.cos(la)[:, None] * n0 + np.sin(la)[:, None] * s1
    Mid = np.column_stack([r * np.cos(th), r * np.sin(th), z])
    xmax = 1.3 * float(np.max(np.abs(x))) + 1.0
    Xf = np.linspace(-xmax, xmax, 801)
    G = np.zeros((len(x), len(y), 3))
    for j in range(len(y)):
        xi = Xf / w[j]
        xc = np.clip(xi, -1, 1)
        pol = np.zeros_like(xc); dpol = np.zeros_like(xc)
        for kk, ck in enumerate(cam[j]):
            pol += ck * xc ** kk
            if kk:
                dpol += kk * ck * xc ** (kk - 1)
        hfun = 2 * w[j] * (1 - xc * xc) * pol
        slope = 2 * ((1 - xc * xc) * dpol - 2 * xc * pol)          # dh/dX at the clipped abscissa
        Hf = hfun + slope * (xi - xc) * w[j]
        ds = np.hypot(np.diff(Xf), np.diff(Hf))
        sf = np.concatenate([[0], np.cumsum(ds)])
        sf -= np.interp(0.0, Xf, sf)
        Xx = np.interp(x, sf, Xf); Hx = np.interp(x, sf, Hf)
        G[:, j, :] = Mid[j][None, :] + Xx[:, None] * c[j][None, :] + Hx[:, None] * nn[j][None, :]
    return G


def design_to_surface(design, surface, nu=None, nv=None, n_x=49, n_y=57):
    """Least-squares control net (nu, nv, 3) of the bicubic clamped-uniform B-spline surface
    over surface['x_range'] x surface['y_range'] fitted to the lofted design grid.
    Returns (ctrl as nested list, info with the fit residuals)."""
    if nu is None or nv is None:
        c = surface.get("ctrl")
        nu = nu or (len(c) if c else 6)
        nv = nv or (len(c[0]) if c else 7)
    xr, yr = surface["x_range"], surface["y_range"]
    x = np.linspace(xr[0], xr[1], n_x); y = np.linspace(yr[0], yr[1], n_y)
    return fit_control_net(design_grid(design, x, y), x, y, surface, nu, nv)


def fit_control_net(G, x, y, surface, nu, nv):
    """Least-squares control net (nu, nv, 3) of the clamped-uniform B-spline surface over
    surface['x_range'] x surface['y_range'] through a grid G[ix, iy, 3] given at pattern
    abscissae x, y.  Returns (ctrl as nested list, {"rms_mm", "max_mm"})."""
    deg = int(surface.get("degree", 3))
    xr, yr = surface["x_range"], surface["y_range"]
    Bu = bspline_basis(clamped_uniform_knots(nu, deg, *xr), deg, x)
    Bv = bspline_basis(clamped_uniform_knots(nv, deg, *yr), deg, y)
    P = np.einsum("ia,ajk,bj->ibk", np.linalg.pinv(Bu), np.asarray(G, float), np.linalg.pinv(Bv))
    fit = np.einsum("ai,ijk,bj->abk", Bu, P, Bv)
    err = np.linalg.norm(fit - G, axis=2)
    return P.tolist(), {"rms_mm": float(np.sqrt(np.mean(err ** 2))), "max_mm": float(err.max())}


def apply_design(params, copy_params=True):
    """Rebuild blade.surface.ctrl from params['design'] (keeps the control-net size)."""
    p = copy.deepcopy(params) if copy_params else params
    s = p["blade"]["surface"]
    ctrl, info = design_to_surface(p["design"], s)
    s["ctrl"] = ctrl
    return p


def outline_from_polygon(poly, K=20, n_s=None):
    """Least-squares periodic cubic B-spline (K control points) through a closed polygon
    (N,2), parametrised by arc length.  Returns {"ctrl", "rms_mm", "max_mm"}."""
    poly = np.asarray(poly, float)
    if np.allclose(poly[0], poly[-1]):
        poly = poly[:-1]
    if _polygon_area(poly) < 0:
        poly = poly[::-1]
    seg = np.linalg.norm(np.roll(poly, -1, axis=0) - poly, axis=1)
    L = np.concatenate([[0], np.cumsum(seg)])
    n_s = n_s or max(8 * K, 200)
    sa = np.arange(n_s) * (L[-1] / n_s)
    cl = np.vstack([poly, poly[:1]])
    pts = np.column_stack([np.interp(sa, L, cl[:, 0]), np.interp(sa, L, cl[:, 1])])
    s = np.arange(n_s) * (K / n_s)
    m = 40 * K
    fine_s = np.arange(m) * (1.0 / 40)
    Bf = periodic_cubic_basis(K, fine_s)

    def project(ctrl):
        """Closest point of every target point on the fitted curve (as a fine polyline):
        continuous curve parameter and distance."""
        fine = Bf @ ctrl
        i = np.argmin(((pts[:, None, :] - fine[None, :, :]) ** 2).sum(axis=2), axis=1)
        best_d = np.full(len(pts), np.inf); best_s = np.zeros(len(pts))
        for i0 in ((i - 1) % m, i):
            a = fine[i0]; ab = fine[(i0 + 1) % m] - a
            t = np.clip(np.einsum("ij,ij->i", pts - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-300), 0, 1)
            dd = np.linalg.norm(pts - (a + t[:, None] * ab), axis=1)
            better = dd < best_d
            best_d = np.where(better, dd, best_d); best_s = np.where(better, (i0 + t) / 40.0, best_s)
        return best_s, best_d

    for _ in range(6):                               # re-parametrise by closest curve parameter
        ctrl = np.linalg.lstsq(periodic_cubic_basis(K, s), pts, rcond=None)[0]
        s, err = project(ctrl)
    ctrl = np.linalg.lstsq(periodic_cubic_basis(K, s), pts, rcond=None)[0]
    _, err = project(ctrl)
    return {"ctrl": ctrl.tolist(), "rms_mm": float(np.sqrt(np.mean(err ** 2))), "max_mm": float(err.max())}


# ----------------------------------------------------------------------------
# Export
# ----------------------------------------------------------------------------
def write_stl(path, tris):
    """Binary STL, written atomically."""
    t = np.asarray(tris, np.float32)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    n = n / np.where(ln > 0, ln, 1)
    rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"] = n; rec["v"] = t
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "wb") as f:
        f.write(b"fanmodel".ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        f.write(rec.tobytes())
    os.replace(tmp, path)


def mesh_volume(tris):
    t = np.asarray(tris, float)
    return float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6.0)


def export_model_dir(params, out_dir, res=None, underside=True, n_seg=128):
    """Write the harness model directory: hub.stl, blade.stl (ONE blade, index 0, including
    its root), blade_cut.stl (blade 0 sawn off along y = y_cut), features.json, params.json."""
    os.makedirs(out_dir, exist_ok=True)
    write_stl(os.path.join(out_dir, "hub.stl"), hub_mesh(params, n_seg=n_seg, underside=underside))
    write_stl(os.path.join(out_dir, "blade.stl"), blade_mesh(params, 0, res))
    write_stl(os.path.join(out_dir, "blade_cut.stl"), blade_cut_mesh(params, 0, res))
    feat = hub_features(params)
    lp = lowest_point(params, res)
    ext = axial_extent(params, res)
    fj = {"circles": [{"name": k, "r": v["r"], "z": v["z"], "virtual": v["virtual"]} for k, v in feat["circles"].items()],
          "dimples": feat["dimples"], "bore": feat["bore"],
          "n_blades": int(params["global"]["n_blades"]), "azimuth_deg": float(params["global"]["azimuth_deg"]),
          "lowest_point": lp, "axial_extent": ext,
          "blade": {"thickness": params["blade"]["thickness"], "y_cut": params["blade"]["y_cut"]},
          "frame": "fan frame, mm: +Z out of the closed hub face, origin on the axis in the annular top-face plane"}
    save_json(os.path.join(out_dir, "features.json"), fj)
    save_params(params, os.path.join(out_dir, "params.json"))
    return out_dir


def _main(argv):
    import argparse
    import time
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--params", help="parameter JSON (default: built-in defaults)")
    ap.add_argument("--export", metavar="DIR", help="write the harness model directory")
    ap.add_argument("--timing", action="store_true")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args(argv)
    p = load_params(a.params) if a.params else default_params()
    if a.export:
        export_model_dir(p, a.export)
        print("wrote", a.export, sorted(os.listdir(a.export)))
    if a.timing:
        fan_mesh(p); blade_rim_curves(p)
        t = time.perf_counter()
        for _ in range(50):
            fan_mesh(p)
        t1 = (time.perf_counter() - t) / 50
        t = time.perf_counter()
        for _ in range(200):
            blade_rim_curves(p, 200)
        t2 = (time.perf_counter() - t) / 200
        print(f"fan_mesh {t1 * 1e3:.2f} ms ({len(fan_mesh(p)['tris'])} tris), rim curves {t2 * 1e3:.3f} ms")
    if a.summary or not (a.export or a.timing):
        fp = flat_pattern(p)
        print(json.dumps(_jsonable({"warnings": check_params(p), "lowest_point": lowest_point(p),
                                    "axial_extent": axial_extent(p), "isometry": fp["isometry"],
                                    "width_at_y_mm": fp["width_at_y_mm"]}), indent=1))


if __name__ == "__main__":
    _main(sys.argv[1:])
