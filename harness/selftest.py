#!/usr/bin/env python3
"""Synthetic ground-truth test of the harness (needs no real images).

  python3 selftest.py            modest default set (about 1-2 min on a busy machine)
  python3 selftest.py --thorough fuller sweep
  python3 selftest.py --only photo|video|ruler|render|loose

A fan-like mesh (cup hub + 6 twisted cambered plates) is rendered with known cameras resembling the
real ones; fit_camera() is run from its generic initialisations and the result is compared with the
truth.  Exit code 0 = all assertions passed.
"""
import argparse
import math
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import fanview as fv  # noqa: E402
import synth  # noqa: E402

FAILS = []


def check(name, cond, detail=""):
    print(f"   {'ok  ' if cond else 'FAIL'} {name} {detail}", flush=True)
    if not cond:
        FAILS.append(f"{name} {detail}")


def look_cam(size, f, elev_deg, az_deg, dist, roll_deg=0.0, off=(0.0, 0.0)):
    """Camera looking at the fan origin from elevation elev (deg above the XY plane; negative =
    from the open underside), azimuth az, with in-plane roll and an offset (mm, camera x/y)."""
    W, H = size
    e, a = math.radians(elev_deg), math.radians(az_deg)
    cdir = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    zc = -cdir
    xc = np.cross(zc, [0.0, 0.0, 1.0])
    if np.linalg.norm(xc) < 1e-9:
        xc = np.array([1.0, 0.0, 0.0])
    xc /= np.linalg.norm(xc)
    yc = np.cross(zc, xc)
    Rb = fv.rot_z(math.radians(roll_deg)) @ np.vstack((xc, yc, zc))
    t = np.array([off[0], off[1], dist], float)
    return fv.Camera.from_Rt(f, (W - 1) / 2.0, (H - 1) / 2.0, fv.ray_rot(t) @ Rb, t)


def ellipse_of_circle(cam, r, z, n=180):
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    P = np.column_stack((r * np.cos(th), r * np.sin(th), np.full(n, z)))
    uv = cam.project(P)
    (cx, cy), (d1, d2), ang = cv2.fitEllipse(uv.astype(np.float32).reshape(-1, 1, 2))
    a, b = d1 / 2, d2 / 2
    if b > a:
        a, b, ang = b, a, ang + 90.0
    ang = (ang + 90.0) % 180.0 - 90.0
    if ang <= -90:
        ang += 180
    return {"cx": cx, "cy": cy, "a": a, "b": b, "theta_deg": ang, "confidence": 0.8, "is_sharp_edge": True,
            "arc_coverage_deg": 360.0}, uv


def make_scene(parts, cam, size, kind, missing=(), sid="synth", ignore=None, face_up=None, hub_feats=True):
    fan = fv.build_fan(parts, 6, missing)
    mask = fv.render_silhouette(fan, cam, size, supersample=3) > 127
    hub, edges = {}, {}
    if kind == "photo" and hub_feats:
        for c in fv.model_circles(parts):
            e, uv = ellipse_of_circle(cam, c["r"], c["z"])
            hub[c["name"]] = dict(e, name=c["name"])
            edges[c["name"]] = uv
        r, z = fv._hub_radius(parts)
        e, _ = ellipse_of_circle(cam, r, z)
        hub["wall_silhouette_far"] = dict(e, name="wall_silhouette_far", is_sharp_edge=False)
    meta = {"face_up": face_up} if face_up else {}
    if missing:
        scr = fv.screen_indices(parts, cam)
        meta["removed_blade_positions"] = sorted(scr[k] for k in missing)
    return fv.Scene(sid, kind, None, mask, ignore, meta, None, hub, edges)


def rot_err_deg(cam, cam_true, sym=6):
    """Rotation error modulo the n-fold symmetry about the fan axis (deg)."""
    best = 1e9
    for k in range(sym):
        Rz = fv.rot_z(2 * math.pi * k / sym)
        dR = cam.R @ Rz @ cam_true.R.T
        best = min(best, math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(dR) - 1) / 2)))))
    return best


def test_render():
    print("== rasteriser")
    sq = np.array([[[10, 10, 100], [20, 10, 100], [20, 20, 100]], [[10, 10, 100], [20, 20, 100], [10, 20, 100.0]]])
    c0 = fv.Camera(100, 0, 0, [0, 0, 0], [0, 0, 0])
    m = fv.render_silhouette(sq, c0, (40, 30))
    check("pixel-centre convention (square 10..20 covers 11x11 px)", m.sum() // 255 == 121 and m[10, 10] and m[20, 20] and not m[21, 20])
    hub, blade, feats = synth.synthetic_parts(1)
    parts = fv.parts_from_arrays(hub, blade, feats)
    fan = fv.build_fan(parts)
    cam = look_cam((400, 300), 380.0, 40, 10, 420)
    a = fv.render_idz(fan, cam, (400, 300))[0] >= 0
    b = fv.render_idz(fan, cam, (400, 300), force_cv=True)[0] >= 0
    iou = (a & b).sum() / (a | b).sum()
    check("C kernel vs OpenCV fallback", iou > 0.97, f"IoU {iou:.4f} (C kernel loaded: {fv._load_lib() is not None})")
    # analytic area: disc of radius 50 mm facing the camera at 500 mm, f = 600 -> radius 60 px
    th = np.linspace(0, 2 * math.pi, 721)
    disc = np.array([[[0, 0, 0], [50 * math.cos(t0), 50 * math.sin(t0), 0], [50 * math.cos(t1), 50 * math.sin(t1), 0]]
                     for t0, t1 in zip(th[:-1], th[1:])])
    cd = fv.Camera(600, 99.5, 99.5, [math.pi, 0, 0], [3.3, -2.1, 500.0])
    md = fv.render_silhouette(disc, cd, (200, 200), supersample=4)
    area = md.sum() / 255.0
    check("disc area", abs(area / (math.pi * 60 ** 2) - 1) < 2e-3, f"{area:.1f} vs {math.pi * 3600:.1f}")
    tg = fv.MaskTarget(fv.render_silhouette(disc, cd, (200, 200)) > 0)
    rr = np.hypot(tg.bpts[:, 0] - (99.5 + 600 * 3.3 / 500), tg.bpts[:, 1] - (99.5 - 600 * 2.1 / 500))
    check("sub-pixel boundary of a binary mask", abs(rr.mean() - 60) < 0.05 and rr.std() < 0.2, f"radius {rr.mean():.3f} +- {rr.std():.3f} (true 60)")
    crossing = fv.Camera.from_Rt(100, 99.5, 99.5, fv.rodrigues([2.0, 0, 0]), [0, 10, 20.0])
    a = fv.render_idz(fan, crossing, (200, 200))[0] >= 0
    b = fv.render_idz(fan, crossing, (200, 200), force_cv=True)[0] >= 0
    check("triangles crossing the camera plane", 0.2 < a.mean() < 0.9 and (a & b).sum() / (a | b).sum() > 0.95)
    c2 = fv.Camera.from_json(cam.to_json())
    check("camera JSON round trip", np.allclose(c2.project(fan.v[:50]), cam.project(fan.v[:50])))
    sh = fv.render_shaded(fan, cam, (400, 300))
    ed = fv.model_edges(sh["depth"], sh["normals"], cam.mm_per_px())
    check("shaded render / edges", sh["shade"].max() > 100 and (ed == 1).sum() > 100 and (ed >= 2).sum() > 50)


def run_case(name, parts, cam_true, size, kind, missing=(), face_up=None, thr=None, features=None, ignore=None):
    sc = make_scene(parts, cam_true, size, kind, missing, name, ignore, face_up)
    t0 = time.time()
    res = fv.fit_camera(sc, parts, features=features)
    dt = time.time() - t0
    cam, m = res["camera"], res["metrics"]
    re = rot_err_deg(cam, cam_true)
    fe = abs(cam.f / cam_true.f - 1)
    print(f" {name}: IoU {m['iou']:.4f} bnd mean {m['boundary_px']['mean']:.3f} p95 {m['boundary_px']['p95']:.2f} px, "
          f"f err {100 * fe:.1f}%, rot err {re:.2f} deg, {dt:.1f}s, missing_screen {res['missing_screen']} "
          f"(expected {res['missing_expected_screen']})", flush=True)
    check(f"{name} IoU > {thr['iou']}", m["iou"] > thr["iou"])
    if "mean" in thr:
        check(f"{name} boundary mean < {thr['mean']} px", m["boundary_px"]["mean"] < thr["mean"])
    if "f" in thr:
        check(f"{name} f within {100 * thr['f']:.0f} %", fe < thr["f"], f"({cam.f:.1f} vs {cam_true.f:.1f})")
    check(f"{name} rotation within {thr['rot']} deg", re < thr["rot"])
    if missing:
        check(f"{name} missing blades identified", res["missing_screen"] == res["missing_expected_screen"])
    return res


def test_photo(thorough):
    print("== photo-like views (hub ellipses available)")
    hub, blade, feats = synth.synthetic_parts(0)
    parts = fv.parts_from_arrays(hub, blade, feats)
    thr = {"iou": 0.98, "mean": 0.6, "f": 0.10, "rot": 1.5}
    cases = [("photoA", (1144, 1572), 1.02, 30, 23, 380, 4, (-25, -45), ()),
             ("photoB-missing", (800, 1124), 0.95, 27, 47, 330, -12, (-5, -60), (2, 3))]
    if thorough:
        cases += [("photoC-missing", (954, 1360), 1.10, 18, 5, 360, 20, (5, -55), (5, 0)),
                  ("photoD", (900, 1200), 0.85, 45, 51, 300, -30, (20, 10), ()),
                  ("photoE", (1000, 1400), 1.25, 20, 33, 450, 170, (-30, 30), ()),
                  ("photoF-missing", (1000, 1400), 1.0, 40, 12, 420, 60, (10, -20), (0, 1))]
    for name, size, fH, tilt, az, dist, roll, off, missing in cases:
        cam = look_cam(size, fH * size[1], 90 - tilt, az, dist, roll, off)
        run_case(name, parts, cam, size, "photo", missing, "closed", thr)
    if thorough:
        cam = look_cam((1144, 1572), 1.0 * 1572, 60, 23, 380, 4, (-25, -45))
        run_case("photoA-no-features", parts, cam, (1144, 1572), "photo", (), "closed",
                 {"iou": 0.98, "mean": 0.6, "rot": 1.5}, features=False)


def test_video(thorough):
    print("== video-like views (no ellipses, global search, 896x512)")
    hub, blade, feats = synth.synthetic_parts(2)
    parts = fv.parts_from_arrays(hub, blade, feats)
    size = (896, 512)
    thr = {"iou": 0.96, "rot": 4.0}
    cases = [("video-el60", 0.95, 60, 14, 420, 5, (-10, 5), "closed"),
             ("video-el8", 1.05, 8, 37, 520, -3, (10, -5), "closed"),
             ("video-under45", 1.0, -45, 52, 400, 8, (0, 10), "open")]
    if thorough:
        cases += [("video-el85", 1.0, 85, 3, 430, 40, (20, 0), "closed"),
                  ("video-el30", 0.9, 30, 28, 470, -8, (-15, 0), "closed"),
                  ("video-el5", 1.1, 5, 55, 560, 2, (0, 0), "closed"),
                  ("video-under70", 1.0, -70, 21, 380, 150, (5, 5), "open"),
                  ("video-under15", 1.0, -15, 44, 500, -10, (0, 0), "open"),
                  ("video-unknown-face", 1.0, 35, 9, 450, 12, (0, 0), None)]
    for name, fW, el, az, dist, roll, off, face in cases:
        cam = look_cam(size, fW * size[0], el, az, dist, roll, off)
        run_case(name, parts, cam, size, "video", (), face, thr)
    if thorough:
        cam = look_cam(size, 896.0, 25, 40, 300, 0, (60, 10))   # clipped by the right border + ignore polygon
        ign = np.zeros((512, 896), np.uint8)
        cv2.fillPoly(ign, [np.array([[80, 150], [300, 140], [320, 260], [90, 280]])], 255)
        run_case("video-clipped-ignore", parts, cam, size, "video", (), "closed", {"iou": 0.95, "rot": 5.0}, ignore=ign)


def test_ruler(thorough):
    print("== ruler check (synthetic ticks on the bench plane)")
    import checks
    hub, blade, feats = synth.synthetic_parts(0)
    parts = fv.parts_from_arrays(hub, blade, feats)
    fan = fv.build_fan(parts)
    cam = look_cam((1144, 1572), 1.02 * 1572, 62, 23, 380, 4, (-25, -70))
    zb = float(fan.v[:, 2].min())
    for k_true in (1.0, 0.93):
        # the real fan is k_true x the model; rule lies on the bench of the REAL fan, 0.8 mm thick
        cam_real = fv.Camera(cam.f, cam.cx, cam.cy, cam.rvec, cam.tvec * k_true)
        ax = fv.rot_z(math.radians(100)) @ np.array([1.0, 0, 0])
        perp = np.cross([0, 0, 1.0], ax)
        o = np.array([0.0, 0.0, zb * k_true + 0.8]) + 120 * k_true * (fv.rot_z(math.radians(190)) @ np.array([1.0, 0, 0]))
        ticks = []
        for i in range(0, 97):
            x_in = i / 16.0
            for frac in (0.13, 0.87):
                X = o + ax * (x_in - 3.0) * 25.4 + perp * (frac - 0.5) * 19.05
                u, v = cam_real.project(X[None])[0]
                ticks.append({"value_in": x_in, "u": float(u), "v": float(v), "frac_across": frac})
        H = checks.homography_from_ticks(ticks)
        ruler = {"ticks": ticks, "assumed_rule_thickness_mm": 0.8, "homography_rule_to_image": {"matrix": H.tolist()}}
        rep = checks.ruler_check(parts, cam, ruler)
        sc = rep["scale_correction"]
        check(f"ruler scale_correction (true {k_true})", abs(sc / k_true - 1) < 0.005, f"got {sc:.4f}")
        fr = rep.get("free_plane") or {}
        check(f"ruler free-plane diagnostic (true {k_true})", fr.get("scale_correction") is not None and abs(fr["scale_correction"] / k_true - 1) < 0.01
              and fr["tilt_to_fan_axis_deg"] < 0.5, f"got {fr.get('scale_correction')}, tilt {fr.get('tilt_to_fan_axis_deg')}")


def test_loose(thorough):
    print("== loose-blade check (synthetic blade lying on the bench)")
    import checks
    hub, blade, feats = synth.synthetic_parts(0)
    parts = fv.parts_from_arrays(hub, blade, feats, blade_cut_tris=blade)
    fan = fv.build_fan(parts, 6, (0, 1))
    size = (800, 1124)
    cam = look_cam(size, 1.0 * 1124, 63, 47, 330, -12, (-5, -60))
    zb = float(fan.v[:, 2].min())
    xy = checks._plane_points(cam, np.array([[540.0, 900.0]]), zb)[0, :2]   # bench point seen at that pixel
    Rt, tt = checks.rest_pose(parts["blade_cut"], +1, math.radians(200), xy, zb)
    bl = parts["blade_cut"].transformed(Rt, tt)
    mask = fv.render_silhouette(bl, cam, size, supersample=3) > 127
    rep = checks.loose_blade_check(parts, cam, mask, zb)
    print(f" loose: IoU {rep['iou']:.4f} mean {rep['boundary_px']['mean']:.3f} px, face {rep['face']}, rest height {rep['resting_height_mm']:.2f} mm, {rep['seconds']:.1f}s")
    check("loose blade IoU > 0.97", rep["iou"] > 0.97)
    check("loose blade resting height within 1.5 mm", abs(rep["resting_height_mm"]) < 1.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thorough", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    t0 = time.time()
    tests = {"render": test_render, "photo": test_photo, "video": test_video, "ruler": test_ruler, "loose": test_loose}
    for k, fn in tests.items():
        if a.only and k not in a.only.split(","):
            continue
        if k == "render":
            fn()
        else:
            fn(a.thorough)
    print(f"\n{'ALL PASSED' if not FAILS else 'FAILED: ' + '; '.join(FAILS)}  ({time.time() - t0:.0f}s)")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
