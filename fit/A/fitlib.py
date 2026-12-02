#!/usr/bin/env python3
"""fit/A - measurement-first fit: shared infrastructure.

Loss (per view):  A  signed distance of the image mask (sub-pixel SDF, bilinear) at projected model
                     samples that are ON the model's own silhouette in that view (decided by a render),
                  B  normal distance between image boundary points and the nearest projected model
                     silhouette sample (reverse term),
                  C  hub feature circles against the traced hub edge points.
All residuals in full-resolution px.  Shape parameters enter through the kernel only.
"""
import copy
import json
import math
import os
import sys
import time

import cv2
import numpy as np

cv2.setNumThreads(1)
ROOT = "/home/user/fan-cad"
sys.path.insert(0, ROOT + "/model")
sys.path.insert(0, ROOT + "/harness")
import fanmodel as fm  # noqa: E402
import fanview as fv  # noqa: E402
import score as hs  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

OUT = ROOT + "/fit/A"
PHOTOS = ["01", "02", "05"]
NR = 360                      # rim samples per face and blade


def jload(p):
    with open(p) as fh:
        return json.load(fh)


def jsave(p, o):
    fv.atomic_write_json(p, o)


def bilin(img, uv):
    """float64 bilinear sampling, clamped at the border."""
    H, W = img.shape
    u = np.clip(uv[:, 0], 0, W - 1.001)
    v = np.clip(uv[:, 1], 0, H - 1.001)
    i = np.floor(u).astype(np.intp)
    j = np.floor(v).astype(np.intp)
    a = u - i
    b = v - j
    return img[j, i] * (1 - a) * (1 - b) + img[j, i + 1] * a * (1 - b) + img[j + 1, i] * (1 - a) * b + img[j + 1, i + 1] * a * b


def rotz(deg):
    return fm.rotz(math.radians(deg))


# ----------------------------------------------------------------------------
# cameras
# ----------------------------------------------------------------------------
def cam_apply(cam, d):
    """9-vector increment: (dlog f, du0, dv0, dlog m, w3, dcx, dcy) in the harness' decoupled
    parametrisation; the principal-point shift keeps the projection of the fan origin fixed."""
    x4, Robj = fv.cam_to_x(cam)
    d = np.asarray(d, float)
    cx = cam.cx + (d[7] if len(d) > 7 else 0.0)
    cy = cam.cy + (d[8] if len(d) > 8 else 0.0)
    return fv.x_to_cam(x4 + d[:4], Robj, cx, cy, d[4:7])


CAM_STEPS = np.array([2e-3, 0.05, 0.05, 2e-4, 2e-4, 2e-4, 2e-4, 0.5, 0.5])


def project(cam, X):
    Xc = X @ cam.R.T + cam.tvec
    return np.column_stack((cam.f * Xc[:, 0] / Xc[:, 2] + cam.cx, cam.f * Xc[:, 1] / Xc[:, 2] + cam.cy)), Xc[:, 2]


# ----------------------------------------------------------------------------
# model samples
# ----------------------------------------------------------------------------
_HUB_ANG = np.radians(np.arange(0, 360, 2.0))


def hub_points(params, dz_wall=1.0):
    """Sample rings of the hub outer profile (bore edge ... bottom rim); fixed count for fixed
    fillet flags."""
    prof = fm.hub_profile(params)
    h = params["hub"]
    # densify the long straight segments
    pts = [prof[0]]
    for a, b in zip(prof[:-1], prof[1:]):
        L = float(np.hypot(*(b - a)))
        n = max(1, int(math.ceil(L / dz_wall)))
        for i in range(1, n + 1):
            pts.append(a + (b - a) * i / n)
    P = np.array(pts)
    c, s = np.cos(_HUB_ANG), np.sin(_HUB_ANG)
    X = np.empty((len(P), len(c), 3))
    X[:, :, 0] = P[:, :1] * c[None, :]
    X[:, :, 1] = P[:, :1] * s[None, :]
    X[:, :, 2] = P[:, 1:2]
    return X.reshape(-1, 3)


_ROT6 = [fm.rotz(2 * math.pi * k / 6) for k in range(6)]


def model_points(params, n_rim=NR, hubX=None):
    """All silhouette-candidate samples: hub rings (part 0) and both rim faces of blade k (part 1+k)."""
    rc = fm.blade_rim_curves(params, n=n_rim, k=0)
    B0 = np.concatenate([rc["top"], rc["bot"]])
    if hubX is None:
        hubX = hub_points(params)
    pts = [hubX] + [B0 @ R.T for R in _ROT6]
    return np.concatenate(pts)


def model_parts(n_hub, n_rim=NR):
    return np.concatenate([np.zeros(n_hub, int)] + [np.full(2 * n_rim, 1 + k) for k in range(6)])


def fan_mesh(params, missing=()):
    return fv.Mesh.from_tris(fm.fan_mesh(params, missing=tuple(missing))["tris"])


# ----------------------------------------------------------------------------
# views
# ----------------------------------------------------------------------------
class View:
    def __init__(self, sid, bstep=2):
        self.sid = sid
        self.sc = hs.get_scene(sid)
        tg = self.sc.target
        self.tg = tg
        self.kind = self.sc.kind
        self.sdf = np.clip(tg.sdf, -60, 60).astype(np.float64)
        self.validf = tg.validf.astype(np.float64)
        self.size = (tg.Wp, tg.Hp)
        self.bp = tg.bpts[::bstep].copy()
        self.bn = tg.bnrm[::bstep].copy()
        self.missing = ()
        self.cam = None
        self.w_blade = np.ones(7)     # weight per part id (0 hub, 1+k blade k)
        self.corr = None
        self.fsets = []
        self.w_view = 1.0

    def set_features(self, params, min_conf=0.3):
        circ = [{"name": k, "r": v["r"], "z": v["z"]} for k, v in fm.hub_features(params)["circles"].items()]
        self.fsets = [f for f in fv.feature_sets(self.sc, circ, min_conf=min_conf, max_pts=60, sharp_only=False)
                      if f["conf"] >= min_conf and f["name"] != "wall_bottom_rim"]
        return self.fsets

    def update_corr(self, params, X=None, part=None, tol=1.2, maxd=30.0):
        """Render the model, find the samples on its silhouette, match image boundary points."""
        cam = self.cam
        mesh = fan_mesh(params, self.missing)
        idm, zb = fv.render_idz(mesh, cam, self.size, depth=True)
        mask = idm >= 0
        sdfM = fv.mask_to_sdf(mask).astype(np.float64)
        if X is None:
            X = model_points(params)
        if part is None:
            part = model_parts(len(X) - 12 * NR)
        uv, dep = project(cam, X)
        W, H = self.size
        inside = (uv[:, 0] > 1) & (uv[:, 0] < W - 2) & (uv[:, 1] > 1) & (uv[:, 1] < H - 2) & (dep > 1)
        present = np.ones(len(X), bool)
        for k in self.missing:
            present &= part != 1 + k
        zf = np.where(np.isfinite(zb), zb, -1e9).astype(np.float32)
        zmax = cv2.dilate(zf, np.ones((3, 3), np.uint8))
        iu = np.clip(np.round(uv[:, 0]).astype(int), 0, W - 1)
        iv = np.clip(np.round(uv[:, 1]).astype(int), 0, H - 1)
        vis = dep <= zmax[iv, iu] + 1.5
        onsil = inside & present & vis & (np.abs(bilin(sdfM, uv)) < tol)
        idx = np.nonzero(onsil)[0]
        valid = bilin(self.validf, uv[idx]) > 0.999
        iA = idx[valid]
        c = {"iA": iA, "wA": self.w_blade[part[iA]], "n_sil": int(len(idx))}
        if len(idx) >= 8:
            tree = cKDTree(uv[idx])
            d, nn = tree.query(self.bp)
            c["iB"] = idx[nn]
            c["wB"] = self.w_blade[part[idx[nn]]] * np.where(d < maxd, 1.0, 0.3)
            c["dB"] = d
        else:
            c["iB"] = np.zeros(0, int)
            c["wB"] = np.zeros(0)
        c["mask"] = mask
        c["sdfM"] = sdfM
        # coverage of the rendered outline by samples (diagnostic of limb contours not on a rim)
        mp, _, _ = fv.boundary_points(mask)
        if len(idx) >= 8 and len(mp):
            dm, _ = cKDTree(uv[idx]).query(mp)
            c["uncovered_frac"] = float(np.mean(dm > 3.0))
        self.corr = c
        return c

    def residuals(self, X, cam=None):
        cam = cam or self.cam
        c = self.corr
        uv, _ = project(cam, X)
        rA = bilin(self.sdf, uv[c["iA"]])
        q = uv[c["iB"]]
        rB = np.einsum("ij,ij->i", q - self.bp, self.bn)
        return rA, rB

    def feat_residuals(self, params, cam=None):
        cam = cam or self.cam
        feats = fm.hub_features(params)["circles"]
        out = []
        for f in self.fsets:
            c = feats[f["name"]]
            d = fv.circle_residuals(cam, c["r"], c["z"], f["pts"])
            out.append(np.clip(d, -50, 50) * math.sqrt(f["conf"]))
        return np.concatenate(out) if out else np.zeros(0)


def robust_w(r, c):
    """IRLS weight of the soft-L1 loss."""
    return 1.0 / np.sqrt(1.0 + (r / c) ** 2)


def rho(r, c):
    return 2 * c * c * (np.sqrt(1 + (r / c) ** 2) - 1)


def lm_solve(fun, x0, steps, n_iter=8, lam0=1e-2, c=3.0, verbose=True, tag="", callback=None, lo=None, hi=None,
             min_rel=1e-4):
    """Levenberg-Marquardt with forward-difference Jacobian and IRLS soft-L1 weights.
    fun(x) -> (r, robust_mask): residual vector (already scaled) and boolean mask of the rows that get
    the robust weight (data rows); prior rows are plain least squares."""
    x = np.asarray(x0, float).copy()
    r, rob = fun(x)

    def cost(r):
        return float(np.sum(np.where(rob, rho(r, c), r * r)))

    f0 = cost(r)
    lam = lam0
    hist = [f0]
    for it in range(n_iter):
        t0 = time.time()
        J = np.empty((len(r), len(x)))
        for j in range(len(x)):
            xp = x.copy()
            xp[j] += steps[j]
            J[:, j] = (fun(xp)[0] - r) / steps[j]
        w = np.where(rob, robust_w(r, c), 1.0)
        Jw = J * w[:, None]
        g = Jw.T @ (r * 1.0)
        Hm = Jw.T @ J
        dscale = np.maximum(np.diag(Hm), 1e-12)
        ok = False
        for _ in range(8):
            try:
                dx = -np.linalg.solve(Hm + lam * np.diag(dscale), g)
            except np.linalg.LinAlgError:
                lam *= 10
                continue
            xn = x + dx
            if lo is not None:
                xn = np.maximum(xn, lo)
            if hi is not None:
                xn = np.minimum(xn, hi)
            rn, _ = fun(xn)
            fn = cost(rn)
            if fn < f0:
                ok = True
                break
            lam *= 6
        if not ok:
            if verbose:
                print(f"  {tag} it {it}: no improvement (lam {lam:.1e})", flush=True)
            break
        rel = (f0 - fn) / max(f0, 1e-30)
        x, r, f0 = xn, rn, fn
        lam = max(lam / 4, 1e-7)
        hist.append(f0)
        if verbose:
            print(f"  {tag} it {it}: cost {f0:.4f} (rel {rel:.2e}, lam {lam:.1e}, {time.time() - t0:.1f}s)", flush=True)
        if callback is not None:
            callback(x, f0)
        if rel < min_rel:
            break
    return x, f0, hist


# ----------------------------------------------------------------------------
# camera-only refinement with my loss (model fixed)
# ----------------------------------------------------------------------------
def fit_view_camera(view, params, X, n_outer=3, free_pp=False, c=3.0, verbose=False, feat_w=1.0, f_prior=None,
                    f_sigma=0.1, n_iter=6):
    npar = 9 if free_pp else 7
    for o in range(n_outer):
        view.update_corr(params, X)
        cam0 = view.cam
        nA, nB = len(view.corr["iA"]), len(view.corr["iB"])
        sA = math.sqrt(1000.0 / max(nA, 1))
        sB = math.sqrt(1000.0 / max(nB, 1))

        def fun(x):
            cam = cam_apply(cam0, x)
            rA, rB = view.residuals(X, cam)
            rC = view.feat_residuals(params, cam) * feat_w
            sC = math.sqrt(300.0 / max(len(rC), 1))
            pri = []
            if f_prior is not None:
                pri.append((math.log(cam.f) - math.log(f_prior)) / f_sigma * 3.0)
            if free_pp:
                pri += [(cam.cx - (view.sc.W - 1) / 2) / (0.15 * view.sc.W) * 3.0, (cam.cy - (view.sc.H - 1) / 2) / (0.15 * view.sc.H) * 3.0]
            r = np.concatenate([rA * view.corr["wA"] * sA, rB * view.corr["wB"] * sB, rC * sC, np.array(pri)])
            rob = np.ones(len(r), bool)
            if pri:
                rob[-len(pri):] = False
            return r, rob

        x, f0, _ = lm_solve(fun, np.zeros(npar), CAM_STEPS[:npar], n_iter=n_iter, c=c * math.sqrt(1000.0 / max(nA, 1)),
                            verbose=verbose, tag=f"cam {view.sid}")
        view.cam = cam_apply(cam0, x)
    return view.cam


# ----------------------------------------------------------------------------
# bookkeeping
# ----------------------------------------------------------------------------
def cams_dict(views):
    return {"views": {v.sid: {"camera": v.cam.to_dict(), "missing_model": list(v.missing), "kind": v.kind,
                               "image_size": [v.sc.W, v.sc.H]} for v in views}}


class History:
    def __init__(self, d=OUT + "/history"):
        self.d = d
        os.makedirs(d, exist_ok=True)
        ip = os.path.join(d, "index.json")
        self.index = jload(ip) if os.path.exists(ip) else []

    def add(self, params, views, stage, iteration, loss, note=""):
        n = len(self.index)
        fm.save_params(params, os.path.join(self.d, f"{n:03d}_params.json"))
        jsave(os.path.join(self.d, f"{n:03d}_cams.json"), cams_dict(views))
        self.index.append({"n": n, "params": f"{n:03d}_params.json", "cams": f"{n:03d}_cams.json", "stage": stage,
                           "iteration": int(iteration), "loss": None if loss is None else float(loss), "note": note,
                           "time": time.strftime("%H:%M:%S")})
        jsave(os.path.join(self.d, "index.json"), self.index)


def quick_metrics(views, params, X=None):
    """My own symmetric boundary statistics per view (px) with the current cameras."""
    out = {}
    if X is None:
        X = model_points(params)
    for v in views:
        v.update_corr(params, X)
        rA, rB = v.residuals(X)
        both = np.abs(np.concatenate([rA, rB]))
        out[v.sid] = {"mean": float(both.mean()), "p95": float(np.quantile(both, 0.95)), "nA": int(len(rA)),
                      "nB": int(len(rB)), "mean_A": float(np.abs(rA).mean()), "mean_B": float(np.abs(rB).mean()),
                      "signed_A": float(rA.mean()), "signed_B": float(rB.mean()),
                      "uncovered": v.corr.get("uncovered_frac")}
    return out


def overlay(view, params, path, scale=2, X=None):
    """Model outline (magenta) + image mask outline (green) over the photo."""
    sc = view.sc
    img = sc.image().copy()
    H, W = img.shape[:2]
    mesh = fan_mesh(params, view.missing)
    big = cv2.resize(img, (W * scale, H * scale), interpolation=cv2.INTER_LANCZOS4)
    cs = view.cam.scaled(scale)
    idm, zb = fv.render_idz(mesh, cs, (W * scale, H * scale), depth=True)
    m = (idm >= 0).astype(np.uint8)
    cnts, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    tm = cv2.resize(view.tg.mask[:H, :W].astype(np.uint8), (W * scale, H * scale), interpolation=cv2.INTER_NEAREST)
    c2, _ = cv2.findContours(tm, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(big, c2, -1, (0, 220, 0), 1)
    cv2.drawContours(big, cnts, -1, (255, 0, 255), 1)
    cv2.imwrite(path, big)
    return path
