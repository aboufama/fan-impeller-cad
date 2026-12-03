#!/usr/bin/env python3
"""Plausibility check of the camber SIGN against photo 01 (not a re-measurement).

The six pen lines drawn across one blade were traced in photo 01 by an earlier step
(work/scene01/blades.json).  Their image shape is data that does not depend on the CAD:
  * how far each traced line bows away from the straight line joining its ends, and to which side.
The marked blade points toward the camera, which looks down at 29 deg from the fan axis, so a point lifted
toward +Z moves UP in the image (away from the camera), and so does a point moved toward the hub.
A line drawn straight across the blade, or as an arc about the hub (which would bow the other way), can only
show an upward bow if the surface bulges toward +Z there.

The script also casts the traced pixels back onto deliverables/fan.stl with the delivered camera to show
what those lines look like on the CAD (plan-view straightness, camber along them).
"""
import json, math, os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation as Rot

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def main():
    cam = json.load(open(os.path.join(ROOT, "deliverables", "score", "cams.json")))["views"]["01"]["camera"]
    R = Rot.from_rotvec(cam["rvec"]).as_matrix()
    t = np.array(cam["tvec"])
    C = -R.T @ t                                              # camera centre in the fan frame
    mesh = trimesh.load(os.path.join(ROOT, "deliverables", "fan.stl"))
    T, FN = np.asarray(mesh.triangles, float), np.asarray(mesh.face_normals, float)
    T = T[(FN @ (C / np.linalg.norm(C))) > 0.05]              # faces that look at the camera
    E1, E2, T0 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0], T[:, 0]

    def first_hit(o, d):
        h = np.cross(d, E2)
        a = np.einsum("ij,ij->i", E1, h)
        f = 1.0 / np.where(np.abs(a) < 1e-12, 1e-12, a)
        s_ = o - T0
        u = f * np.einsum("ij,ij->i", s_, h)
        q = np.cross(s_, E1)
        v = f * (q @ d)
        tt = f * np.einsum("ij,ij->i", E2, q)
        ok = (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0) & (np.abs(a) > 1e-12)
        return o + tt[ok].min() * d if ok.any() else np.full(3, np.nan)

    b = json.load(open(os.path.join(ROOT, "work", "scene01", "blades.json")))
    e = [x for x in b["blades"] if x["index"] == b["marked_blade_index"]][0]
    out = {"camera_centre_fan_frame_mm": C.tolist(),
           "camera_tilt_from_axis_deg": math.degrees(math.acos(abs(C[2]) / np.linalg.norm(C))),
           "px_per_mm_at_hub": cam["f"] / t[2], "lines": []}
    g = (0.1, 0.3, 0.5, 0.7, 0.9)
    for L in e["marker_lines"]["lines"]:
        px = np.array(L["centre_line"], float)
        # image bow, + = toward the top of the image
        tc = px[-1] - px[0]
        Lc = np.linalg.norm(tc)
        tc /= Lc
        nc = np.array([tc[1], -tc[0]])
        if nc[1] > 0:
            nc = -nc
        xp, bow = ((px - px[0]) @ tc) / Lc, (px - px[0]) @ nc
        # back-projection onto the CAD
        d = np.column_stack([(px[:, 0] - cam["cx"]) / cam["f"], (px[:, 1] - cam["cy"]) / cam["f"], np.ones(len(px))]) @ R
        d /= np.linalg.norm(d, axis=1)[:, None]
        P = np.array([first_hit(C, di) for di in d])
        P = P[~np.isnan(P[:, 0])]
        r = np.hypot(P[:, 0], P[:, 1])
        cv = P[-1, :2] - P[0, :2]
        Lp = np.linalg.norm(cv)
        cv /= Lp
        nv = np.array([-cv[1], cv[0]])
        if nv @ (-P[len(P) // 2, :2]) < 0:
            nv = -nv                                          # + = toward the axis
        plan = (P[:, :2] - P[0, :2]) @ nv
        s, z = (P[:, :2] - P[0, :2]) @ cv, P[:, 2]
        ch = math.hypot(s[-1], z[-1] - z[0])
        tt = np.array([s[-1], z[-1] - z[0]]) / ch
        nn = np.array([-tt[1], tt[0]])
        dev = np.column_stack([s, z - z[0]]) @ nn             # + = toward +Z
        xs = (np.column_stack([s, z - z[0]]) @ tt) / ch
        out["lines"].append({
            "index": L["index"], "image_length_px": float(Lc),
            "image_bow_px_at_0.1_0.3_0.5_0.7_0.9_from_left": [float(np.interp(q, xp, bow)) for q in g],
            "left_end_is": "cw / low-z edge" if (math.atan2(P[0, 1], P[0, 0]) < math.atan2(P[-1, 1], P[-1, 0])
                                                 and P[0, 2] < P[-1, 2]) else "check",
            "cad_r_first_mid_last_mm": [float(r[0]), float(r[len(r) // 2]), float(r[-1])],
            "cad_z_first_last_mm": [float(z[0]), float(z[-1])],
            "cad_plan_view_bow_mm_toward_axis": float(plan[np.argmax(np.abs(plan))]),
            "arc_sagitta_if_r_const_mm": float(r.mean() - math.sqrt(max(r.mean() ** 2 - (Lp / 2) ** 2, 0.0))),
            "cad_camber_along_line_mm_at_0.1_0.3_0.5_0.7_0.9": [float(np.interp(q, xs, dev)) for q in g]})
    json.dump(out, open(os.path.join(HERE, "penline_check.json"), "w"), indent=1)
    for l in out["lines"]:
        print("line %d: image bow (px, + = up) %s | CAD camber along the line (mm, + = +Z) %s | CAD r %s, plan bow %+.2f mm" % (
            l["index"], " ".join("%+.1f" % v for v in l["image_bow_px_at_0.1_0.3_0.5_0.7_0.9_from_left"]),
            " ".join("%+.2f" % v for v in l["cad_camber_along_line_mm_at_0.1_0.3_0.5_0.7_0.9"]),
            " ".join("%.1f" % v for v in l["cad_r_first_mid_last_mm"]), l["cad_plan_view_bow_mm_toward_axis"]))
    return out


if __name__ == "__main__":
    main()
