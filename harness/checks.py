#!/usr/bin/env python3
"""Metric-scale (ruler) check for photo 01 and loose-blade check for photos 02 / 05."""
import math
import time

import cv2
import numpy as np

import fanview as fv


# --------------------------------------------------------------------------
# ruler check (photo 01)
# --------------------------------------------------------------------------
def homography_from_ticks(ticks):
    """DLT homography (x_in, frac_across, 1) -> (u, v, 1) from tick dicts that carry frac_across."""
    src = np.array([[t["value_in"], t["frac_across"]] for t in ticks if t.get("frac_across") is not None], float)
    dst = np.array([[t["u"], t["v"]] for t in ticks if t.get("frac_across") is not None], float)
    H, _ = cv2.findHomography(src, dst, 0)
    return H


def _plane_points(cam, uv, z):
    C, D = cam.rays(uv)
    lam = (z - C[2]) / D[:, 2]
    return C + lam[:, None] * D


def ruler_check(parts, cam, ruler, rule_width_mm=19.05):
    """Back-project the rule graduations onto the bench plane implied by the fitted camera.

    Bench plane = plane perpendicular to the fan axis through the lowest point of the full 6-blade
    model (fan resting on its blades); the graduated face is `assumed_rule_thickness_mm` above it.
    Returns measured mm per inch, scale_correction = 25.4 / measured (factor by which the MODEL must
    be scaled), and a diagnostic bench plane fitted freely from the rule's own perspective."""
    fan = fv.build_fan(parts, 6)
    zmin = float(fan.v[:, 2].min())
    thick = float(ruler.get("assumed_rule_thickness_mm", 0.8) or 0.0)
    ticks = [t for t in ruler.get("ticks", []) if t.get("u") is not None and t.get("value_in") is not None]
    uv = np.array([[t["u"], t["v"]] for t in ticks], float)
    val = np.array([t["value_in"] for t in ticks], float)
    frac = np.array([t.get("frac_across") if t.get("frac_across") is not None else np.nan for t in ticks], float)
    out = {"n_ticks": int(len(ticks)), "bench_z_mm": zmin, "rule_thickness_mm": thick,
           "bench_definition": "plane perpendicular to the fan axis through the lowest point of the full fan model"}
    if len(ticks) < 4:
        out.update(mm_per_inch=None, scale_correction=None, note="not enough ticks")
        return out

    def measure(zplane, sel=None):
        X = _plane_points(cam, uv, zplane)[:, :2]
        m = np.ones(len(X), bool) if sel is None else sel
        if np.isfinite(frac[m]).all() and np.ptp(frac[m]) > 0.2:
            A = np.column_stack((np.ones(m.sum()), val[m], frac[m]))
        else:
            A = np.column_stack((np.ones(m.sum()), val[m]))
        coef, *_ = np.linalg.lstsq(A, X[m], rcond=None)
        res = X[m] - A @ coef
        per_in = coef[1]
        d = {"mm_per_inch": float(np.linalg.norm(per_in)), "rms_mm": float(np.sqrt((res ** 2).sum(1).mean()))}
        if A.shape[1] == 3:
            wv = coef[2]
            d["rule_width_mm"] = float(np.linalg.norm(wv))
            d["axes_angle_deg"] = float(math.degrees(math.acos(np.clip(per_in @ wv / (np.linalg.norm(per_in) * np.linalg.norm(wv)), -1, 1))))
        # scale drift along the rule (indicates a wrong plane tilt): local mm/inch at both ends
        a = per_in / np.linalg.norm(per_in)
        s = X[m] @ a
        o = np.argsort(val[m])
        h = len(o) // 2
        if h >= 3 and np.ptp(val[m][o[:h]]) > 0.3 and np.ptp(val[m][o[h:]]) > 0.3:
            d["mm_per_inch_low_half"] = float(abs(np.polyfit(val[m][o[:h]], s[o[:h]], 1)[0]))
            d["mm_per_inch_high_half"] = float(abs(np.polyfit(val[m][o[h:]], s[o[h:]], 1)[0]))
        return d

    k = 1.0
    for _ in range(3):  # the rule thickness is in real mm; in model units it is thick / k
        m = measure(zmin + thick / k)
        k = 25.4 / m["mm_per_inch"]
    out.update(m)
    out["scale_correction"] = float(k)
    out["scale_correction_without_rule_thickness"] = float(25.4 / measure(zmin)["mm_per_inch"])
    if "rule_width_mm" in m:
        out["rule_width_real_mm_if_scaled"] = float(m["rule_width_mm"] * k)
        out["scale_correction_from_width_assuming_%.2fmm" % rule_width_mm] = float(rule_width_mm / m["rule_width_mm"])
    fams = sorted(set(t.get("family", "") for t in ticks))
    if len(fams) > 1:
        out["per_family_mm_per_inch"] = {}
        for fm in fams:
            sel = np.array([t.get("family", "") == fm for t in ticks])
            if sel.sum() >= 4 and np.ptp(val[sel]) > 0.5:
                A = np.column_stack((np.ones(sel.sum()), val[sel]))
                X = _plane_points(cam, uv[sel], zmin + thick / k)[:, :2]
                coef, *_ = np.linalg.lstsq(A, X, rcond=None)
                out["per_family_mm_per_inch"][fm] = float(np.linalg.norm(coef[1]))
    # ---- diagnostic: bench plane free in tilt and offset, from the rule's own perspective
    Hm = (ruler.get("homography_rule_to_image") or {}).get("matrix")
    try:
        H = np.asarray(Hm, float) if Hm is not None else homography_from_ticks(ticks)
        K = np.array([[cam.f, 0, cam.cx], [0, cam.f, cam.cy], [0, 0, 1.0]])
        A = np.linalg.inv(K) @ H
        if A[2, 2] < 0:
            A = -A
        mu = np.linalg.norm(A[:, 0]) / 25.4
        r1, r2 = A[:, 0] / np.linalg.norm(A[:, 0]), A[:, 1] / np.linalg.norm(A[:, 1])
        w_mm = np.linalg.norm(A[:, 1]) / mu
        t = A[:, 2] / mu
        n = np.cross(r1, r2)
        n /= np.linalg.norm(n)
        if n @ t > 0:
            n = -n                      # face the camera
        n_f = cam.R.T @ n
        tilt = math.degrees(math.acos(np.clip(n_f[2], -1, 1)))
        Xc = fan.v @ cam.R.T + cam.tvec
        h = Xc @ n                      # most negative = deepest toward the bench
        kf = float((n @ t - thick) / h.min())
        low = fan.v[int(np.argmin(h))]
        hz = (Xc * kf - t) @ n + thick  # heights above the bench after scaling by kf (real mm)
        r = np.hypot(fan.v[:, 0], fan.v[:, 1])
        rim = r > 0.9 * r.max()
        out["free_plane"] = {
            "method": "homography rule->image decomposed with the fitted intrinsics; rule assumed to have 25.4 mm inches",
            "scale_correction": kf,
            "tilt_to_fan_axis_deg": float(tilt),
            "bench_normal_in_fan_frame": n_f.tolist(),
            "rule_width_mm": float(w_mm),
            "rule_axes_non_orthogonality_deg": float(math.degrees(math.asin(np.clip(r1 @ r2, -1, 1)))),
            "lowest_model_point_fan_frame": low.tolist(),
            "hub_top_centre_height_above_bench_mm": float((cam.tvec * kf - t) @ n + thick),
            "blade_tip_region_height_range_mm": [float(hz[rim].min()), float(hz[rim].max())],
            "note": "fan assumed to touch the bench with its lowest point in whatever attitude; differs from the "
                    "main estimate when the fan is not parallel to the bench (photo 01: lifted by the caliper?)"}
        out["free_plane"]["differs_from_axis_plane_by_percent"] = float(100 * (kf / k - 1))
    except Exception as e:  # pragma: no cover
        out["free_plane"] = {"error": repr(e)}
    return out


# --------------------------------------------------------------------------
# loose-blade check (photos 02 / 05)
# --------------------------------------------------------------------------
def _blade_axes(mesh):
    """PCA frame of a blade: columns (length axis, width axis, normal); normal has +Z component."""
    c = mesh.v.mean(0)
    w, V = np.linalg.eigh(np.cov((mesh.v - c).T))
    e3 = V[:, 0]
    if e3[2] < 0:
        e3 = -e3
    e1 = V[:, 2]
    e2 = np.cross(e3, e1)
    return c, np.column_stack((e1, e2, e3))


def rest_pose(mesh, face, psi, xy, z_bench):
    """Pose (R, t) laying the blade flat (PCA normal -> +Z if face=+1, -Z if face=-1), rotated by psi
    about Z, its centroid above bench point xy and its lowest point touching the bench z = z_bench."""
    c, E = _blade_axes(mesh)
    Rf = E.T if face > 0 else np.diag([1.0, -1.0, -1.0]) @ E.T
    R = fv.rot_z(psi) @ Rf
    P = (mesh.v - c) @ R.T
    t = np.array([xy[0], xy[1], z_bench - P[:, 2].min()]) - R @ c
    return R, t


def loose_blade_check(parts, cam, mask, z_bench, ignore=None, n_psi=24, n_refine=3):
    """Fit the 6-dof pose of the cut blade (blade_cut.stl) to the loose-blade mask with the camera of
    the fan fit held fixed; bench = plane z = z_bench (fan frame).  Multi-start over the in-plane
    rotation and both faces up; soft penalty against penetrating / floating above the bench."""
    t0 = time.time()
    blade = parts["blade_cut"]
    tg = fv.MaskTarget(mask, ignore, None, 3, 3)
    mpp = cam.mm_per_px()
    # bench point under the mask centroid
    xy0 = _plane_points(cam, tg.centroid[None], z_bench + 3.0)[0, :2]
    s = 0.25
    low = blade.for_pixel(mpp / s)

    def cam_of(R, t):       # equivalent camera for the blade in its own frame
        return fv.Camera.from_Rt(cam.f, cam.cx, cam.cy, cam.R @ R, cam.R @ t + cam.tvec)

    def pose_of(c):
        R = cam.R.T @ c.R
        return R, cam.R.T @ (c.tvec - cam.tvec)

    def height(c):
        R, t = pose_of(c)
        return float((blade.v @ R[2] + t[2]).min() - z_bench)

    cands = []
    for face in (+1, -1):
        for i in range(n_psi):
            psi = 2 * math.pi * i / n_psi
            xy = xy0.copy()
            iou = 0.0
            for it in range(3):
                R, t = rest_pose(blade, face, psi, xy, z_bench)
                c = cam_of(R, t)
                iou, mm = fv._coarse_iou(tg, low, c, s)
                ys, xs = np.nonzero(mm)
                if len(xs) < 5 or it == 2:
                    break
                cm = (np.array([xs.mean(), ys.mean()]) + 0.5) / s - 0.5
                # move on the bench by the centroid mismatch
                a = _plane_points(cam, cm[None], z_bench + 3.0)[0, :2]
                b = _plane_points(cam, tg.centroid[None], z_bench + 3.0)[0, :2]
                xy = xy + (b - a)
            cands.append({"face": face, "psi_deg": math.degrees(psi), "iou": iou, "cam": c})
    cands.sort(key=lambda c: -c["iou"])
    best = None
    table = []
    for c in cands[:n_refine]:
        extra = lambda cc: 0.5 * height(cc) / mpp
        ce = c["cam"]
        for s_, n_out, fsc in ((0.5, 8, (8.0, 5.0)), (1.0, 6, (4.0, 3.0))):
            ce = fv._icp(tg, blade, ce, s=s_, n_outer=n_out, free_f=False, f_scales=fsc, extra=extra)
        cm = fv.compare(tg, blade, ce, 1.0)
        table.append({"face": c["face"], "psi_deg": c["psi_deg"], "coarse_iou": c["iou"], "iou": cm["iou"],
                      "cost": cm["cost"], "resting_height_mm": height(ce)})
        if best is None or cm["cost"] < best[1]["cost"]:
            best = (ce, cm, c)
    ce, cm, c = best
    R, t = pose_of(ce)
    _, E = _blade_axes(blade)
    nrm = R @ E[:, 2]
    out = {"iou": cm["iou"], "boundary_px": cm["sym"], "boundary_mm": fv._scale_stats(cm["sym"], ce.mm_per_px(blade.v.mean(0))),
           "model_to_image_px": cm["m2i"], "image_to_model_px": cm["i2m"],
           "resting_height_mm": height(ce), "face": "+Z face up" if nrm[2] > 0 else "+Z face down",
           "blade_normal_tilt_from_bench_normal_deg": float(math.degrees(math.acos(min(1.0, abs(nrm[2]))))),
           "pose_R": R.tolist(), "pose_t": t.tolist(), "bench_z_mm": float(z_bench),
           "starts": table, "second_best_cost_ratio": (sorted(x["cost"] for x in table)[1] / max(cm["cost"], 1e-9)) if len(table) > 1 else None,
           "seconds": time.time() - t0, "_camera": ce}
    return out
