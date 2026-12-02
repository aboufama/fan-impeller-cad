"""Shared infrastructure for fit B (image-first)."""
import sys, os, json, math, copy, time
import numpy as np, cv2
cv2.setNumThreads(1)
ROOT = "/home/user/fan-cad"
sys.path.insert(0, ROOT + "/harness"); sys.path.insert(0, ROOT + "/model")
import fanview as fv, score as hscore, fanmodel as fm
from scipy.spatial import cKDTree
OUT = ROOT + "/fit/B"
PHOTOS = ["01", "02", "05"]


def jdump(path, obj):
    tmp = path + ".tmp%d" % os.getpid()
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, default=lambda o: o.tolist() if isinstance(o, np.ndarray) else float(o))
    os.replace(tmp, path)


def hub_profile():
    with open(ROOT + "/work/hub/hub_profile.json") as fh:
        return json.load(fh)


def hub_params_from_profile(p=None):
    """Kernel parameter dict with the hub taken from work/hub/hub_profile.json."""
    hp = hub_profile()
    p = fm.default_params() if p is None else copy.deepcopy(p)
    V = {v["name"]: v for v in hp["profile_polyline"]["vertices"]}
    h = p["hub"]
    h["r_outer"] = V["shoulder_corner"]["r_mm"]
    h["z_bottom"] = V["wall_bottom_rim_outer"]["z_mm"]
    h["draft_deg"] = hp["outer_wall"]["draft_deg"]
    h["shoulder_fillet"] = V["shoulder_corner"]["fillet_r_mm"]
    h["recess_r_top"] = V["recess_top_edge"]["r_mm"]; h["recess_r_floor"] = V["recess_floor_edge"]["r_mm"]
    h["recess_depth"] = -V["recess_floor_edge"]["z_mm"]
    h["recess_top_fillet"] = V["recess_top_edge"]["fillet_r_mm"]
    h["recess_floor_fillet"] = V["recess_floor_edge"]["fillet_r_mm"]
    h["boss_r_base"] = V["boss_base"]["r_mm"]; h["boss_r_top"] = V["boss_top_edge"]["r_mm"]
    h["boss_height"] = V["boss_top_edge"]["z_mm"]
    h["boss_top_fillet"] = V["boss_top_edge"]["fillet_r_mm"]; h["boss_base_fillet"] = V["boss_base"]["fillet_r_mm"]
    b = hp["bore"]
    h["bore_d"] = b["d_mm"]; h["bore_across_flat"] = b["across_flat_mm"]
    h["bore_flat_angle_deg"] = b["flat_outward_normal_azimuth_deg"]
    d = hp["dimples"]
    h["n_dimples"] = 3; h["dimple_r"] = d["radial_position_mm"]; h["dimple_d"] = d["diameter_mm"]
    h["dimple_angle_deg"] = d["azimuths_deg"][0]
    u = hp["underside"]
    h["wall_t"] = u["wall_thickness_mm"]["value"]; h["top_t"] = 2.0
    h["sleeve_d"] = u["shaft_sleeve"]["outer_d_mm"]; h["sleeve_z_end"] = u["shaft_sleeve"]["bottom_z_mm"]
    rr = u["radial_ribs"]
    h["n_ribs"] = rr["count"]; h["rib_t"] = rr["thickness_mm"]
    h["rib_z_end"] = -(h["recess_depth"] + h["top_t"]) - rr["height_below_floor_underside_mm"]
    po = u["posts"]
    h["post_circle_r"] = po["radial_position_mm"]; h["post_d"] = po["diameter_mm"]
    h["post_z_end"] = -(h["recess_depth"] + h["top_t"]) - po["height_mm"]
    h["ring_r"] = 11.0; h["ring_t"] = 1.2; h["ring_z_end"] = h["rib_z_end"]
    return p


def hub_cameras():
    hp = hub_profile()
    cams = {}
    for pid in PHOTOS:
        c = hp["cameras"][pid]
        cams[pid] = fv.Camera.from_Rt(c["f_px"], c["principal_point"][0], c["principal_point"][1],
                                      np.array(c["R"]), np.array(c["t_mm"]))
    return cams


_SC = {}


def scene(sid):
    return hscore.get_scene(sid)


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def bilin(img, uv):
    return fv.sample(img, uv)


def sdf_grad(target):
    """Smoothed gradient images of the clipped SDF of a MaskTarget (cached on the object)."""
    if not hasattr(target, "_gx"):
        g = cv2.GaussianBlur(target.sdf_clip, (0, 0), 1.0)
        target._gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) / 8.0
        target._gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) / 8.0
    return target._gx, target._gy


def proj_jac(cam, X):
    """Projection uv (N,2) and d(uv)/dX (N,2,3) for fan-frame points X."""
    R = cam.R
    Xc = X @ R.T + cam.tvec
    z = Xc[:, 2]
    uv = np.column_stack((cam.f * Xc[:, 0] / z + cam.cx, cam.f * Xc[:, 1] / z + cam.cy))
    J = np.empty((len(X), 2, 3))
    J[:, 0, :] = cam.f * (R[0][None, :] - (Xc[:, 0] / z)[:, None] * R[2][None, :]) / z[:, None]
    J[:, 1, :] = cam.f * (R[1][None, :] - (Xc[:, 1] / z)[:, None] * R[2][None, :]) / z[:, None]
    return uv, J


CAM_EPS = np.array([1e-4, 0.05, 0.05, 1e-4, 1e-5, 1e-5, 1e-5])


def cam_jac_uv(cam, X, free_pp=False):
    """d(uv)/d(cam 7-vector [+ cx, cy]) by finite differences: (N,2,7 or 9)."""
    uv0 = cam.project(X)
    n = 9 if free_pp else 7
    J = np.empty((len(X), 2, n))
    for i in range(7):
        d = np.zeros(7); d[i] = CAM_EPS[i]
        J[:, :, i] = (fv.cam_perturb(cam, d).project(X) - uv0) / CAM_EPS[i]
    if free_pp:
        # moving the principal point with the 7-vector (u0, v0 of the origin, magnification, rotation
        # relative to the viewing ray) held fixed
        for i, key in enumerate(("cx", "cy")):
            c2 = cam_with_pp(cam, cam.cx + (0.5 if i == 0 else 0), cam.cy + (0.5 if i == 1 else 0))
            J[:, :, 7 + i] = (c2.project(X) - uv0) / 0.5
    return J


def cam_with_pp(cam, cx, cy):
    x4, Robj = fv.cam_to_x(cam)
    return fv.x_to_cam(x4, Robj, cx, cy)


def cam_apply(cam, d):
    c = fv.cam_perturb(cam, np.asarray(d[:7], float))
    if len(d) > 7:
        c = cam_with_pp(c, c.cx + d[7], c.cy + d[8])
    return c


def cams_to_json(cams, missing):
    return {"views": {k: {"camera": c.to_dict(), "missing_model": list(missing.get(k, []))} for k, c in cams.items()}}
