#!/usr/bin/env python3
"""Tests of the geometry kernel (fanmodel.py) and the CAD builder (cad.py).

  python3 tests/test_model.py                 # kernel tests + CAD default + CAD-vs-mesh
  python3 tests/test_model.py --kernel        # kernel tests only (seconds)
  python3 tests/test_model.py --perturb 0 10  # CAD validity of random perturbations 0..9
  python3 tests/test_model.py --summary       # merge the stored results -> test_report.json
Also collectable by pytest (the slow CAD tests are the functions named test_cad_*).
Results are stored in tests/results/*.json.
"""
import copy
import json
import math
import os
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import fanmodel as fm  # noqa: E402

RES_DIR = os.path.join(HERE, "results")


def _tm(tris):
    import trimesh
    t = np.asarray(tris)
    return trimesh.Trimesh(t.reshape(-1, 3), np.arange(len(t) * 3).reshape(-1, 3), process=True)


def _closed_outward(tris, n_bodies=None):
    m = _tm(tris)
    assert m.is_watertight, "not watertight"
    assert m.is_winding_consistent, "inconsistent winding"
    bodies = m.split(only_watertight=False)
    for b in bodies:
        assert b.is_watertight and b.volume > 0, "component not closed / inward oriented"
    if n_bodies is not None:
        assert len(bodies) == n_bodies, f"{len(bodies)} bodies"
    return m


# ---------------------------------------------------------------- kernel ----
def test_import_time():
    code = "import time; t=time.perf_counter(); import fanmodel; print(time.perf_counter()-t)"
    best = min(float(subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True,
                                    check=True).stdout) for _ in range(3))
    assert best < 1.0, best
    return {"import_s": best}


def test_params_roundtrip_and_pack(tmp_path=None):
    p = fm.default_params()
    d = tmp_path or RES_DIR
    os.makedirs(d, exist_ok=True)
    f = os.path.join(str(d), "_roundtrip.json")
    fm.save_params(p, f)
    q = fm.load_params(f)
    assert json.dumps(p, sort_keys=True) == json.dumps(q, sort_keys=True)
    spec = ["hub.r_outer", {"path": "blade.surface.ctrl", "delta": 2.0},
            {"path": "blade.outline.ctrl", "idx": [0, 1, 5], "lo": -40, "hi": 80, "scale": 10.0},
            {"path": "design.pitch_deg", "delta": 5.0}, "blade.thickness"]
    x, lo, hi, names = fm.pack(p, spec)
    assert len(x) == len(lo) == len(hi) == len(names) == 1 + 126 + 3 + 7 + 1
    assert np.all(lo <= x) and np.all(x <= hi)
    p2 = fm.unpack(x, p, spec)
    assert json.dumps(p, sort_keys=True) == json.dumps(p2, sort_keys=True)
    x2 = x.copy(); x2[0] += 1.0; x2[1] += 0.5; x2[127] += 0.1
    p3 = fm.unpack(x2, p, spec)
    assert abs(p3["hub"]["r_outer"] - p["hub"]["r_outer"] - 1.0) < 1e-12
    assert abs(p3["blade"]["surface"]["ctrl"][0][0][0] - p["blade"]["surface"]["ctrl"][0][0][0] - 0.5) < 1e-12
    assert abs(p3["blade"]["outline"]["ctrl"][0][0] - p["blade"]["outline"]["ctrl"][0][0] - 1.0) < 1e-12
    assert p["hub"]["r_outer"] == 39.25                 # the input is not modified


def test_bspline_basis():
    kn = fm.clamped_uniform_knots(7, 3, -12, 72)
    x = np.linspace(-12, 72, 201)
    B = fm.bspline_basis(kn, 3, x)
    assert np.allclose(B.sum(axis=1), 1) and B.min() >= -1e-14
    h = 1e-5
    xi = x[5:-5]
    d = (fm.bspline_basis(kn, 3, xi + h) - fm.bspline_basis(kn, 3, xi - h)) / (2 * h)
    assert np.abs(d - fm.bspline_basis(kn, 3, xi, 1)).max() < 1e-7
    d2 = (fm.bspline_basis(kn, 3, xi + h, 1) - fm.bspline_basis(kn, 3, xi - h, 1)) / (2 * h)
    assert np.abs(d2 - fm.bspline_basis(kn, 3, xi, 2)).max() < 1e-6
    s = np.linspace(0, 20, 400, endpoint=False)
    Bp = fm.periodic_cubic_basis(20, s)
    assert np.allclose(Bp.sum(axis=1), 1)
    dp = (fm.periodic_cubic_basis(20, s + h) - fm.periodic_cubic_basis(20, s - h)) / (2 * h)
    assert np.abs(dp - fm.periodic_cubic_basis(20, s, 1)).max() < 1e-7
    # scipy cross-check
    from scipy.interpolate import BSpline
    c = np.random.default_rng(1).normal(size=7)
    assert np.abs(BSpline(kn, c, 3)(x) - B @ c).max() < 1e-12


def test_meshes_watertight_outward():
    p = fm.default_params()
    out = {}
    out["blade_vol"] = _closed_outward(fm.blade_mesh(p), 1).volume
    out["blade_cut_vol"] = _closed_outward(fm.blade_cut_mesh(p), 1).volume
    assert out["blade_cut_vol"] < out["blade_vol"]
    out["hub_solid_vol"] = _closed_outward(fm.hub_mesh(p), 1).volume
    out["hub_cup_bodies"] = len(_closed_outward(fm.hub_mesh(p, underside=True)).split(only_watertight=False))
    fan = fm.fan_mesh(p)
    assert len(fan["tris"]) == len(fan["hub"]) + 6 * len(fan["blades"][0])
    _closed_outward(fan["tris"], 7)
    assert len(fm.fan_mesh(p, missing=(2, 3))["blades"]) == 4
    # variants: rounded rim, tapered thickness, blind bore, draft, other resolution
    q = copy.deepcopy(p)
    q["blade"]["rim_round"] = 0.5; q["blade"]["thickness_tip"] = 1.0
    _closed_outward(fm.blade_mesh(q), 1)
    q["hub"]["bore_depth"] = 6.0; q["hub"]["draft_deg"] = 1.0
    _closed_outward(fm.hub_mesh(q), 1); _closed_outward(fm.hub_mesh(q, underside=True))
    _closed_outward(fm.blade_mesh(p, res=(48, 6)), 1)
    # blade k is blade 0 rotated by k*60 deg; fixed topology
    b0 = fm.blade_mesh(p, 0); b2 = fm.blade_mesh(p, 2)
    assert np.allclose(b0 @ fm.rotz(math.radians(120)).T, b2)
    return out


def test_default_chirality():
    """Seen from +Z the counter-clockwise edge of each blade is the raised one."""
    p = fm.default_params()
    for k in range(6):
        for y in (5.0, 33.0, 60.0):
            sc = fm.section_curve(p, y, k=k)
            L, Rr = sc["points"][0], sc["points"][-1]          # x < 0 end, x > 0 end
            mid = sc["chord_mid"]
            ccw = mid[0] * (L[1] - Rr[1]) - mid[1] * (L[0] - Rr[0])   # z of mid x (L - R)
            assert ccw > 0, "x<0 edge is not on the counter-clockwise side"
            assert L[2] > Rr[2] + 5.0, "counter-clockwise edge is not raised"
            assert sc["pitch_deg"] > 5
    e = fm.blade_eval(p, [0.0], [33.0])
    assert e["n"][0, 2] > 0.5                                   # +n is the +Z side
    ext = fm.axial_extent(p)
    assert ext["blade_z"][0] < p["hub"]["z_bottom"]             # low edge below the bottom rim
    assert abs(ext["blade_z"][1]) < 3.0                         # raised edge about hub-top level
    lp = fm.lowest_point(p)
    assert lp["part"] == "blade" and lp["pattern_xy"][0] > 0    # the fan rests on the clockwise edges
    return {"z_min": ext["z_min"], "blade_z_max": ext["blade_z"][1], "tip_radius": ext["tip_radius"]}


def test_linear_basis_exact_jacobian():
    p = fm.default_params()
    bb = fm.blade_basis(p)
    P = np.array(p["blade"]["surface"]["ctrl"])
    V, F = fm.blade_mesh(p, 0, return_vertices=True)
    nm = bb["n_mid"]
    mid = 0.5 * (V[:nm] + V[nm:])
    assert np.abs(bb["A"] @ P.reshape(-1, 3) - mid).max() < 1e-10
    assert np.allclose(bb["A"].sum(axis=1), 1)
    rng = np.random.default_rng(0)
    worst = 0.0
    for _ in range(12):
        i, j, c = rng.integers(P.shape[0]), rng.integers(P.shape[1]), rng.integers(3)
        dlt = 0.37
        q = copy.deepcopy(p); q["blade"]["surface"]["ctrl"][i][j][c] += dlt
        V2, _ = fm.blade_mesh(q, 0, return_vertices=True)
        num = (0.5 * (V2[:nm] + V2[nm:]) - mid) / dlt           # exact for a linear map
        ana = np.zeros_like(num); ana[:, c] = bb["A"][:, i * P.shape[1] + j]
        worst = max(worst, float(np.abs(num - ana).max()))
    assert worst < 1e-10, worst
    # derivative bases against finite differences of the evaluator
    xy = bb["xy"]; h = 1e-5
    e0 = fm.blade_eval(p, xy[:, 0], xy[:, 1])
    ex = (fm.blade_eval(p, xy[:, 0] + h, xy[:, 1])["S"] - fm.blade_eval(p, xy[:, 0] - h, xy[:, 1])["S"]) / (2 * h)
    inner = (np.abs(xy[:, 0]) < 37.9)
    assert np.abs(ex - e0["Su"])[inner].max() < 1e-6
    assert np.abs(bb["Au"] @ P.reshape(-1, 3) - e0["Su"]).max() < 1e-10
    assert np.abs(np.einsum("ij,ij->i", e0["n"], e0["Su"])).max() < 1e-10
    return {"max_jacobian_error": worst}


def _cylinder_params(Rc=90.0, nu=12, nv=7):
    """Blade surface = patch of a cylinder of radius Rc (axis parallel to the pattern y
    axis): an exact isometry of the pattern, every section y = const is a circular arc."""
    p = fm.default_params()
    s = p["blade"]["surface"]
    x = np.linspace(s["x_range"][0], s["x_range"][1], 121); y = np.linspace(s["y_range"][0], s["y_range"][1], 61)
    X, Y = np.meshgrid(x, y, indexing="ij")
    G = np.stack([40.0 + Y, -Rc * np.sin(X / Rc), Rc * np.cos(X / Rc) - Rc - 10.0], axis=2)
    s["ctrl"], info = fm.fit_control_net(G, x, y, s, nu, nv)
    return p, info, Rc


def test_cylinder_patch_isometry_and_section():
    p, info, Rc = _cylinder_params()
    assert info["max_mm"] < 2e-4, info
    fp = fm.flat_pattern(p)
    iso = fp["isometry"]
    assert iso["E_minus_1"]["max_abs"] < 2e-4 and abs(iso["F"]["max_abs"]) < 1e-9 and iso["G_minus_1"]["max_abs"] < 1e-9, iso
    out = {"fit_max_mm": info["max_mm"], "E_minus_1_max": iso["E_minus_1"]["max_abs"]}
    for y in (0.0, 20.0, 40.0, 60.0):
        sc = fm.section_curve(p, y, n=201)
        w = sc["pattern_width_mm"]
        assert abs(sc["arc_mm"] - w) < 2e-3                       # developed length = pattern width
        assert sc["out_of_plane_rms_mm"] < 1e-6
        pts = sc["profile"] * sc["chord_mm"]
        A = np.column_stack([2 * pts, np.ones(len(pts))])
        cx, cy, c = np.linalg.lstsq(A, (pts ** 2).sum(axis=1), rcond=None)[0]
        rfit = math.sqrt(c + cx * cx + cy * cy)
        resid = np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - rfit).max()
        assert abs(rfit - Rc) < 0.05 and resid < 1e-3, (rfit, resid)
        # chord and sagitta of an arc of length w on radius Rc, placed anywhere on the cylinder
        assert abs(sc["chord_mm"] - 2 * Rc * math.sin(w / (2 * Rc))) < 2e-3
        sag = Rc * (1 - math.cos(w / (2 * Rc)))
        assert abs(abs(sc["max_camber"]) * sc["chord_mm"] - sag) < 2e-3
        assert sc["max_camber"] > 0                               # convex toward +n (+Z here)
        out[f"radius_fit_y{y:g}"] = rfit
    _closed_outward(fm.blade_mesh(p), 1)
    return out


def test_design_layer():
    p = fm.default_params()
    d = p["design"]
    ctrl, info = fm.design_to_surface(d, p["blade"]["surface"])
    assert info["max_mm"] < 0.25, info
    assert np.allclose(ctrl, p["blade"]["surface"]["ctrl"])
    out = {"fit": info}
    for ys, pitch, zc in zip(d["stations_y"][1:-1], d["pitch_deg"][1:-1], d["z"][1:-1]):
        sc = fm.section_curve(p, ys)
        assert abs(sc["pitch_deg"] - pitch) < 1.5, (ys, sc["pitch_deg"], pitch)
        assert 0.01 < sc["max_camber"] < 0.06
    q = copy.deepcopy(p); q["design"]["pitch_deg"] = [v + 8 for v in d["pitch_deg"]]
    q = fm.apply_design(q)
    assert fm.section_curve(q, 33.0)["pitch_deg"] - fm.section_curve(p, 33.0)["pitch_deg"] > 6.5
    iso = fm.flat_pattern(p)["isometry"]
    assert iso["E_minus_1"]["max_abs"] < 0.02 and iso["G_minus_1"]["max_abs"] < 0.08 and iso["F"]["max_abs"] < 0.06
    out["isometry"] = iso
    return out


def test_outline_and_flat_pattern():
    p = fm.default_params()
    fp = fm.flat_pattern(p)
    assert fp["outline_inside_surface_domain"]
    assert abs(fp["y_tip"] - 66.0) < 0.5
    w = fp["width_at_y_mm"]
    assert abs(w["0"] - 38) < 2.5 and abs(w["30"] - 61) < 3 and abs(w["40"] - 61) < 3
    e = fm._outline_x_extent(fm.Blade(p), 61.0)
    assert abs((e[1] - e[0]) - 34) < 5
    assert fm.check_params(p) == []
    poly = fm.outline_polygon(p, 400)
    assert fm._polygon_area(poly) > 0
    fit = fm.outline_from_polygon(poly, 20)
    assert fit["max_mm"] < 0.8 and fit["rms_mm"] < 0.25, {k: v for k, v in fit.items() if k != "ctrl"}   # tight root corners
    O = np.array(p["blade"]["outline"]["ctrl"])
    assert np.abs(np.sort(O[:, 0]) + np.sort(-O[:, 0])).max() < 1e-6      # default outline is mirror-symmetric
    ell = np.column_stack([20 * np.cos(np.linspace(0, 2 * np.pi, 300)), 30 + 35 * np.sin(np.linspace(0, 2 * np.pi, 300))])
    assert fm.outline_from_polygon(ell[::-1], 16)["max_mm"] < 0.05
    return {"area_mm2": fp["area_mm2"], "widths": w}


def test_rim_root_section_curves():
    p = fm.default_params()
    rc = fm.blade_rim_curves(p, 96)
    t = p["blade"]["thickness"]
    assert np.allclose(np.linalg.norm(rc["top"] - rc["bot"], axis=1), t)
    for a, b in (("normal", "tangent"), ("normal", "outward"), ("tangent", "outward")):
        assert np.abs(np.einsum("ij,ij->i", rc[a], rc[b])).max() < 1e-9
    V, F = fm.blade_mesh(p, 0, return_vertices=True)
    bb = fm.blade_basis(p)
    assert np.abs(V[bb["boundary"]] - rc["top"]).max() < 1e-9      # rim curve = boundary ring of the mesh
    cen = rc["mid"].mean(axis=0)
    assert np.mean(np.einsum("ij,ij->i", rc["outward"], rc["mid"] - cen) > 0) > 0.95
    rc3 = fm.blade_rim_curves(p, 96, k=3)
    assert np.allclose(rc3["mid"], rc["mid"] @ fm.rotz(math.pi).T)
    root = fm.root_curve(p, 61)
    v = root["valid"]
    assert v.sum() > 30
    pts = root["points"][v]
    assert np.abs(np.hypot(pts[:, 0], pts[:, 1]) - fm.hub_outer_radius(p, pts[:, 2])).max() < 1e-6
    assert root["on_wall"].sum() > 25
    zr = pts[:, 2]
    assert zr.max() - zr.min() > 12                              # slanted line across the wall
    return {"root_z_range": [float(zr.min()), float(zr.max())], "root_width_mm": float(np.ptp(root["xy"][v, 0]))}


def test_hub_profile_features_export(tmp_path=None):
    p = fm.default_params()
    prof = fm.hub_profile(p)
    assert prof[0][0] == 2.5 and abs(prof[-1][0] - 39.25) < 1e-9 and abs(prof[-1][1] + 26) < 1e-9
    assert np.all(np.diff(prof[:, 0]) >= -1e-9)                  # outer profile is monotonic in r
    feat = fm.hub_features(p)
    for nm in ("wall_bottom_rim", "recess_top_edge", "recess_floor_edge", "boss_base", "boss_top_edge", "bore",
               "wall_widest", "shoulder_tangent_on_wall", "shoulder_tangent_on_top"):
        assert nm in feat["circles"]
    c = feat["circles"]
    assert abs(c["shoulder_tangent_on_wall"]["z"] + 3.5) < 1e-9 and abs(c["shoulder_tangent_on_top"]["r"] - 35.75) < 1e-9
    assert len(feat["dimples"]) == 3
    # revolved mesh volume against Pappus on the exact profile
    full = fm.hub_profile(p, underside=False, outer_only=False)
    r, z = full[:, 0], full[:, 1]
    vol = abs(math.pi / 3 * np.sum((r[:-1] ** 2 + r[:-1] * r[1:] + r[1:] ** 2) * (z[1:] - z[:-1])))
    R = 2.5; f = 4.4 - R; a = math.acos(f / R)
    bore_area = math.pi * R * R - (R * R * a - f * R * math.sin(a))
    mv = fm.mesh_volume(fm.hub_mesh(p, n_seg=720))
    assert abs(mv - (vol - bore_area * 27.2)) / vol < 3e-4, (mv, vol - bore_area * 27.2)
    d = str(tmp_path) if tmp_path else os.path.join(RES_DIR, "_export")
    fm.export_model_dir(p, d)
    import trimesh
    for nm in ("hub.stl", "blade.stl", "blade_cut.stl"):
        m = trimesh.load(os.path.join(d, nm))
        assert m.is_watertight and len(m.faces) > 100, nm
    fj = json.load(open(os.path.join(d, "features.json")))
    assert {"name", "r", "z"} <= set(fj["circles"][0])
    assert json.load(open(os.path.join(d, "params.json")))["hub"]["r_outer"] == 39.25
    return {"hub_solid_volume_mm3": mv}


def test_timings():
    p = fm.default_params()
    fm.fan_mesh(p); fm.blade_rim_curves(p, 200)
    n = 30
    t = time.perf_counter()
    for _ in range(n):
        m = fm.fan_mesh(p)
    t_fan = (time.perf_counter() - t) / n
    t = time.perf_counter()
    for _ in range(200):
        fm.blade_rim_curves(p, 200)
    t_rim = (time.perf_counter() - t) / 200
    # cold: new control net AND new outline each call (nothing cached)
    rng = np.random.default_rng(0)
    t_cold = []
    for _ in range(10):
        q = copy.deepcopy(p)
        q["blade"]["outline"]["ctrl"] = (np.array(q["blade"]["outline"]["ctrl"]) + rng.normal(0, 0.1, (20, 2))).tolist()
        q["blade"]["surface"]["ctrl"] = (np.array(q["blade"]["surface"]["ctrl"]) + rng.normal(0, 0.1, (6, 7, 3))).tolist()
        t = time.perf_counter(); fm.fan_mesh(q); fm.blade_rim_curves(q, 200); t_cold.append(time.perf_counter() - t)
    out = {"fan_mesh_ms": t_fan * 1e3, "rim_curves_ms": t_rim * 1e3, "fan_mesh_plus_rim_new_outline_ms": float(np.median(t_cold)) * 1e3,
           "triangles": int(len(m["tris"])), "triangles_per_blade": int(len(m["blades"][0]))}
    assert 3000 <= out["triangles_per_blade"] <= 6000
    assert t_fan < 0.030 and t_rim < 0.005, out
    return out


# ------------------------------------------------------------------- CAD ----
def perturbed_params(seed, amp_ctrl=1.2, amp_outline=1.2):
    """Random smooth perturbation of the control net (low-order polynomial displacement
    field + design changes) and of the outline (low-pass filtered radial noise)."""
    rng = np.random.default_rng(1000 + seed)
    p = fm.default_params()
    d = p["design"]
    n = len(d["stations_y"])
    ramp = np.linspace(-1, 1, n)
    d["pitch_deg"] = (np.array(d["pitch_deg"]) + rng.normal(0, 4) + rng.normal(0, 3) * ramp).tolist()
    d["z"] = (np.array(d["z"]) + rng.normal(0, 1.5) + rng.normal(0, 1.5) * ramp).tolist()
    d["theta_deg"] = (np.array(d["theta_deg"]) + rng.normal(0, 4) * (ramp + 1) / 2).tolist()
    d["yaw_deg"] = (np.array(d["yaw_deg"]) + rng.normal(0, 4)).tolist()
    d["lean_deg"] = (np.array(d["lean_deg"]) + rng.normal(0, 4)).tolist()
    d["camber"] = [[c[0] + rng.normal(0, 0.02), c[1] + rng.normal(0, 0.012), rng.normal(0, 0.01)] for c in d["camber"]]
    p = fm.apply_design(p, copy_params=False)
    P = np.array(p["blade"]["surface"]["ctrl"])
    nu, nv = P.shape[:2]
    U, Vv = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
    disp = np.zeros_like(P)
    for a in range(3):
        for b in range(3):
            disp += rng.normal(0, amp_ctrl / 3, 3)[None, None, :] * (U ** a * Vv ** b)[:, :, None]
    disp += rng.normal(0, 0.15 * amp_ctrl, P.shape)
    p["blade"]["surface"]["ctrl"] = (P + disp).tolist()
    O = np.array(p["blade"]["outline"]["ctrl"])
    K = len(O)
    ang = np.arange(K) * 2 * np.pi / K
    rad = np.zeros(K)
    for h in range(1, 5):
        rad += rng.normal(0, amp_outline / h) * np.cos(h * ang + rng.uniform(0, 2 * np.pi))
    c = O.mean(axis=0)
    dirs = (O - c) / np.linalg.norm(O - c, axis=1, keepdims=True)
    O = O + rad[:, None] * dirs
    xr, yr = p["blade"]["surface"]["x_range"], p["blade"]["surface"]["y_range"]
    O[:, 0] = np.clip(O[:, 0], xr[0] + 1, xr[1] - 1); O[:, 1] = np.clip(O[:, 1], yr[0] + 1, yr[1] - 1)
    p["blade"]["outline"]["ctrl"] = O.tolist()
    p["blade"]["thickness"] = float(1.5 + rng.uniform(-0.3, 0.5))
    return p


def run_cad_default():
    import cad
    p = fm.default_params()
    t = time.time()
    fan, info = cad.build_cad_info(p)
    info.pop("parts")
    assert fan.isValid() and len(fan.Solids()) == 1
    mesh_hub = fm.mesh_volume(fm.hub_mesh(p, n_seg=512, underside=True))
    assert 40000 < info["volume_mm3"] < 70000
    assert info["blade"]["method"] == "shell", info["blade"]
    assert abs(info["blade"]["volume_mm3"] - info["blade"]["mesh_volume_mm3"]) / info["blade"]["mesh_volume_mm3"] < 2e-3
    res = {"seconds": time.time() - t, "info": info, "hub_mesh_volume_incl_overlaps_mm3": mesh_hub}
    # every blade route must give a valid solid of the right volume for the defaults
    routes = {}
    for m in ("shell", "thicken", "prism"):
        s, bi = cad.build_blade(p, m)
        routes[m] = {"valid": bool(s.isValid()), "volume_mm3": bi["volume_mm3"]}
        assert s.isValid()
    res["blade_routes"] = routes
    # the solid puck variant
    fan0, info0 = cad.build_cad_info(p, underside=False)
    assert fan0.isValid() and len(fan0.Solids()) == 1
    res["no_underside_volume_mm3"] = info0["volume_mm3"]
    return res


def run_cad_vs_mesh():
    import cad
    p = fm.default_params()
    rep = cad.verify_cad_vs_mesh(p)
    rep.pop("fan_cad", None)
    for tag in ("default_res", "fine_res"):
        b = rep[f"blade_{tag}"]
        assert b["cad_to_mesh_faces"]["max"] < 0.05 and b["mesh_to_cad_faces"]["max"] < 0.05, b
    assert rep["blade_exact_vertices"]["max"] < 1e-3, rep["blade_exact_vertices"]
    assert rep["fan_cad_to_mesh"]["faces"]["max"] < 0.05, rep["fan_cad_to_mesh"]
    assert rep["fan_mesh_to_cad"]["exposed_faces"]["max"] < 0.05, rep["fan_mesh_to_cad"]
    return rep


def run_cad_perturbations(start, count):
    import cad
    p0 = fm.default_params()
    hub = cad.build_hub(p0, True)
    cutter = cad.cavity_cutter(p0, True)
    rows = []
    for seed in range(start, start + count):
        p = perturbed_params(seed)
        row = {"seed": seed, "warnings": fm.check_params(p)}
        t = time.time()
        try:
            _closed_outward(fm.blade_mesh(p), 1)
            fan, info = cad.build_cad_info(p, hub=hub, cutter=cutter)
            info.pop("parts")
            row.update({"ok": bool(fan.isValid() and len(fan.Solids()) == 1), "method": info["blade"]["method"],
                        "fallbacks": info["blade"]["fallbacks"], "fuse_attempts": info["fuse_attempts"],
                        "volume_mm3": info["volume_mm3"], "offset_fit_err_mm": info["blade"].get("offset_fit_top", {}).get("max_err_mm_in_outline_bbox"),
                        "blade_vol_rel_err": abs(info["blade"]["volume_mm3"] - info["blade"]["mesh_volume_mm3"]) / info["blade"]["mesh_volume_mm3"]})
        except Exception as exc:                        # noqa: BLE001
            row.update({"ok": False, "error": f"{type(exc).__name__}: {exc}"[:400]})
        row["seconds"] = round(time.time() - t, 2)
        rows.append(row)
        print(json.dumps(row), flush=True)
    os.makedirs(RES_DIR, exist_ok=True)
    fm.save_json(os.path.join(RES_DIR, f"perturb_{start:03d}_{start + count - 1:03d}.json"), rows)
    return rows


def test_cad_default():
    run_cad_default()


def test_cad_vs_mesh():
    run_cad_vs_mesh()


def test_cad_perturbations_stored():
    """The perturbation batches are run separately (--perturb); here the stored results are
    checked: at least 20 cases, no failure."""
    rows = _load_perturb()
    assert len(rows) >= 20, "run: python3 tests/test_model.py --perturb 0 10 ; --perturb 10 10"
    assert all(r["ok"] for r in rows), [r for r in rows if not r["ok"]]


def _load_perturb():
    rows = {}
    if os.path.isdir(RES_DIR):
        for f in sorted(os.listdir(RES_DIR)):
            if f.startswith("perturb_") and f.endswith(".json"):
                for r in json.load(open(os.path.join(RES_DIR, f))):
                    rows[r["seed"]] = r
    return [rows[k] for k in sorted(rows)]


KERNEL_TESTS = [test_import_time, test_params_roundtrip_and_pack, test_bspline_basis, test_meshes_watertight_outward,
                test_default_chirality, test_linear_basis_exact_jacobian, test_cylinder_patch_isometry_and_section,
                test_design_layer, test_outline_and_flat_pattern, test_rim_root_section_curves,
                test_hub_profile_features_export, test_timings]


def _run(tests):
    res = {}
    for t in tests:
        t0 = time.time()
        try:
            r = t()
            res[t.__name__] = {"passed": True, "seconds": round(time.time() - t0, 3), "result": r}
            print(f"PASS {t.__name__} ({time.time() - t0:.2f}s)", flush=True)
        except Exception as exc:                        # noqa: BLE001
            import traceback
            res[t.__name__] = {"passed": False, "error": traceback.format_exc()[-1500:]}
            print(f"FAIL {t.__name__}: {type(exc).__name__}: {str(exc)[:800]}", flush=True)
    return res


def _store(name, obj):
    os.makedirs(RES_DIR, exist_ok=True)
    fm.save_json(os.path.join(RES_DIR, name), obj)


def _summary():
    out = {}
    for nm in ("kernel.json", "cad_default.json", "cad_vs_mesh.json"):
        f = os.path.join(RES_DIR, nm)
        out[nm[:-5]] = json.load(open(f)) if os.path.exists(f) else None
    rows = _load_perturb()
    fails = [r for r in rows if not r["ok"]]
    methods = {}
    for r in rows:
        methods[r.get("method", "failed")] = methods.get(r.get("method", "failed"), 0) + 1
    out["cad_perturbations"] = {"n": len(rows), "failures": len(fails), "failure_rate": (len(fails) / len(rows)) if rows else None,
                                "methods": methods, "n_with_fallback": sum(1 for r in rows if r.get("fallbacks")),
                                "n_needing_fuzzy_fuse": sum(1 for r in rows if len(r.get("fuse_attempts", [])) > 1),
                                "median_seconds": float(np.median([r["seconds"] for r in rows])) if rows else None,
                                "failed_rows": fails, "rows": rows}
    fm.save_json(os.path.join(HERE, "test_report.json"), out)
    k = out["kernel"] or {}
    print("kernel:", sum(1 for v in k.values() if v["passed"]), "/", len(k), "passed")
    print("cad perturbations:", {a: b for a, b in out["cad_perturbations"].items() if a not in ("rows", "failed_rows")})
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--perturb"]:
        run_cad_perturbations(int(args[1]), int(args[2]))
    elif args[:1] == ["--summary"]:
        _summary()
    else:
        k = _run(KERNEL_TESTS)
        _store("kernel.json", k)
        ok = all(v["passed"] for v in k.values())
        if args[:1] != ["--kernel"]:
            c = _run([run_cad_default])
            _store("cad_default.json", c)
            v = _run([run_cad_vs_mesh])
            _store("cad_vs_mesh.json", v)
            ok = ok and all(x["passed"] for x in list(c.values()) + list(v.values()))
        sys.exit(0 if ok else 1)
