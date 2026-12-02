#!/usr/bin/env python3
"""Fit of the parametric fan (hub fixed from the joint hub fit, blade = design layer + free outline)
to the silhouettes of photos 01 / 02 / 05, cameras refined jointly.

    python3 fit.py init      # initial model, azimuth scan, missing blades  -> state_init.pkl
    python3 fit.py coarse    # few global blade parameters + cameras        -> state_coarse.pkl
    python3 fit.py fine      # per-station parameters + outline + cameras   -> state_fine.pkl
    python3 fit.py export    # params.json, cams.json, model/, overlays
"""
import copy
import json
import math
import os
import pickle
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fitlib as fl  # noqa: E402
from fitlib import fm, fv  # noqa: E402

sys.path.insert(0, fl.ROOT + "/fit/B")
import common as cb  # noqa: E402

OUT = fl.OUT
NU, NV = 8, 10
K_OUT = 24
STATIONS = [0.0, 9.5, 19.0, 28.5, 38.0, 47.5, 57.0, 66.5]
R_ROOT = 38.7


def save(name, st):
    with open(os.path.join(OUT, name), "wb") as fh:
        pickle.dump(st, fh)


def load(name):
    with open(os.path.join(OUT, name), "rb") as fh:
        return pickle.load(fh)


# ----------------------------------------------------------------------------------------------
# model construction
# ----------------------------------------------------------------------------------------------
def loose_outline_polygon():
    """Flat outline of the loose blade (photo 05, bench-rectified), mirrored to the +Z view
    (x > 0 = clockwise edge), extended 8 mm below the saw cut into the hub."""
    d = fl.jload(fl.ROOT + "/work/scene05/loose_blade_outline_mm.json")
    P = np.array(d["outline_mm"], float)
    P[:, 0] *= -1.0                                    # photographed -Z face up
    P = P[P[:, 1] > 1.0]
    # order by angle around the centroid so that the open end is at the bottom
    c = np.array([0.0, 30.0])
    a = np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0])
    a = np.where(a < -math.pi / 2, a + 2 * math.pi, a)  # cut at straight down
    P = P[np.argsort(a)]                               # counter-clockwise from the right root corner
    xr, xl = P[0, 0], P[-1, 0]
    ext = np.array([[xl, -8.0], [0.5 * (xl + xr), -8.5], [xr, -8.0]])
    return np.vstack([P, ext])


def base_params():
    p = cb.hub_params_from_profile()
    b = p["blade"]
    b["thickness"] = 1.8
    b["surface"]["x_range"] = [-40.0, 40.0]
    b["surface"]["y_range"] = [-12.0, 74.0]
    b["outline"]["ctrl"] = fm.outline_from_polygon(loose_outline_polygon(), K_OUT)["ctrl"]
    b["outline"]["center"] = [0.0, 30.0]
    n = len(STATIONS)
    p["design"] = {
        "stations_y": list(STATIONS),
        "r": [R_ROOT + y for y in STATIONS],
        "theta_deg": [0.0] * n,
        "z": [-14.0] * n,
        "pitch_deg": list(np.linspace(38.0, 22.0, n)),
        "yaw_deg": [0.0] * n,
        "lean_deg": [0.0] * n,
        "half_chord": [28.0] * n,
        "camber": [[0.03, 0.0, 0.0]] * n,
    }
    return rebuild(p)


def rebuild(p):
    s = p["blade"]["surface"]
    ctrl, _ = fm.design_to_surface(p["design"], s, nu=NU, nv=NV)
    s["ctrl"] = ctrl
    return p


# parameter blocks: name -> (getter, setter, step, prior sigma for 2nd differences or None)
def get_block(p, name):
    d = p["design"]
    if name in ("theta_deg", "z", "pitch_deg", "yaw_deg", "lean_deg"):
        return np.array(d[name], float)
    if name == "c0":
        return np.array([c[0] for c in d["camber"]], float)
    if name == "c1":
        return np.array([c[1] for c in d["camber"]], float)
    if name == "outline":
        return np.array(p["blade"]["outline"]["ctrl"], float).ravel()
    if name == "az":
        return np.array([p["global"]["azimuth_deg"]], float)
    if name == "thickness":
        return np.array([p["blade"]["thickness"]], float)
    if name == "mk":
        return np.array(p["meta"]["marker_lines_ab"], float)
    if name == "camA":
        return np.array(p["meta"]["camA"], float)
    if name == "mkp":                                  # parallel marker lines: six offsets + one common slope
        ab = np.array(p["meta"]["marker_lines_ab"], float).reshape(-1, 2)
        return np.concatenate([ab[:, 0], [ab[:, 1].mean()]])
    raise KeyError(name)


def set_block(p, name, v):
    d = p["design"]
    if name in ("theta_deg", "z", "pitch_deg", "yaw_deg", "lean_deg"):
        d[name] = [float(a) for a in v]
    elif name in ("c0", "c1"):
        i = 0 if name == "c0" else 1
        cam = [list(c) for c in d["camber"]]
        for k, a in enumerate(v):
            cam[k][i] = float(a)
        d["camber"] = cam
    elif name == "outline":
        p["blade"]["outline"]["ctrl"] = np.asarray(v, float).reshape(-1, 2).tolist()
    elif name == "az":
        p["global"]["azimuth_deg"] = float(v[0])
    elif name == "thickness":
        p["blade"]["thickness"] = float(v[0])
    elif name == "mk":
        p["meta"]["marker_lines_ab"] = [float(a) for a in v]
    elif name == "mkp":
        p["meta"]["marker_lines_ab"] = [float(q) for a in v[:-1] for q in (a, v[-1])]
    elif name == "camA":
        p["meta"]["camA"] = [float(a) for a in v]
        T = p["meta"]["camT"]
        d["camber"] = [[float(a) * t for t in T] for a in v]
    else:
        raise KeyError(name)


STEP = {"theta_deg": 0.05, "z": 0.05, "pitch_deg": 0.1, "yaw_deg": 0.1, "lean_deg": 0.2, "c0": 0.002, "c1": 0.002,
        "outline": 0.05, "az": 0.05, "thickness": 0.05, "mk": 0.02, "camA": 0.02, "mkp": 0.02}
# sigma of the second-difference smoothness prior along the span (per station spacing)
SMOOTH = {"camA": 0.15, "theta_deg": 1.0, "z": 0.6, "pitch_deg": 2.0, "yaw_deg": 2.0, "lean_deg": 2.0, "c0": 0.01, "c1": 0.01}


# strip-photo section template: camber in % of chord at s = 0, 0.1, ... 1 measured from the FREE end
# (mean of the traces of photos 07, 08, 10, 11, 12, 13 = strips 3..7)
STRIP_TEMPLATE = np.array([0.0, 3.7, 6.3, 7.6, 7.3, 5.7, 3.7, 2.0, 0.6, 0.0, 0.0]) / 100.0


def template_coeffs():
    """(c0, c1, c2) of h/(2w) = (1 - xi^2)(c0 + c1 xi + c2 xi^2), xi from the ccw edge (-1) to the cw edge (+1),
    reproducing the strip template with its hump on the cw side, bulging toward +Z."""
    xi = np.linspace(-1, 1, 201)
    s_from_cw = (1 - xi) / 2
    eta = np.interp(s_from_cw, np.linspace(0, 1, 11), STRIP_TEMPLATE)        # camber / chord
    A = np.column_stack([(1 - xi ** 2) * xi ** k for k in range(3)])
    c, *_ = np.linalg.lstsq(A, eta, rcond=None)                              # h/(2w) = eta
    return c.tolist(), float(np.sqrt(np.mean((A @ c - eta) ** 2)))


def use_template(p):
    """Switch the design camber to amplitude x strip template, half_chord = local half width."""
    poly = np.array(fm.outline_polygon(p, 800))
    hw = []
    for y in p["design"]["stations_y"]:
        yy = min(max(y, 2.0), poly[:, 1].max() - 6.0)
        seg = poly[np.abs(poly[:, 1] - yy) < 1.0]
        hw.append(max(0.5 * (seg[:, 0].max() - seg[:, 0].min()), 12.0))
    p["design"]["half_chord"] = [float(h) for h in hw]
    T, rms = template_coeffs()
    p["meta"]["camT"] = T
    n = len(hw)
    p["meta"]["camA"] = [1.0] * n
    p["design"]["camber"] = [list(T) for _ in range(n)]
    print("template coeffs", np.round(T, 4), "rms", round(rms, 4), "half chords", np.round(hw, 1), flush=True)
    return rebuild(p)


C0_PRIOR = None          # (mean, sigma) of the arc-camber coefficient, from the strip photos
MARKER_BLADE_SCREEN = 3
_MK = {}


def marker_data():
    if "d" not in _MK:
        b = fl.jload(fl.ROOT + "/work/scene01/blades.json")
        e = [x for x in b["blades"] if x["index"] == MARKER_BLADE_SCREEN][0]
        _MK["d"] = [np.array(L["centre_line"], float) for L in e["marker_lines"]["lines"]]   # hub outward
    return _MK["d"]


def marker_curves(p, cam, k, n=81):
    """Projected images of the pattern lines y = a + b x on the +Z face of blade k."""
    ab = np.array(p["meta"]["marker_lines_ab"], float).reshape(-1, 2)
    x = np.linspace(-34.0, 32.0, n)
    out = []
    for a, b in ab:
        y = a + b * x
        e = fm.blade_eval(p, x, y, k=k)
        P = e["S"] + 0.5 * p["blade"]["thickness"] * e["n"]
        out.append(fl.project(cam, P)[0])
    return out


def marker_residuals(p, cam, k):
    res = []
    for pts, cur in zip(marker_data(), marker_curves(p, cam, k)):
        d = cur[1:] - cur[:-1]
        L = np.maximum(np.linalg.norm(d, axis=1), 1e-9)
        t = d / L[:, None]
        nrm = np.column_stack([-t[:, 1], t[:, 0]])
        # distance of every traced point to the polyline
        rel = pts[:, None, :] - cur[None, :-1, :]
        along = np.clip(np.einsum("ijk,jk->ij", rel, t), 0, L[None, :])
        foot = cur[None, :-1, :] + along[:, :, None] * t[None, :, :]
        dd = np.linalg.norm(pts[:, None, :] - foot, axis=2)
        j = np.argmin(dd, axis=1)
        res.append(np.einsum("ik,ik->i", pts - foot[np.arange(len(pts)), j], nrm[j]))
    return res


class Problem:
    def __init__(self, st, blocks, free_cams=True, free_pp=False, coarse=None, w_out_prior=0.05):
        self.p0 = copy.deepcopy(st["params"])
        self.views = st["views"]
        self.blocks = blocks
        self.free_cams = free_cams
        self.ncam = (9 if free_pp else 7) if free_cams else 0
        self.free_pp = free_pp
        self.coarse = coarse            # None, or dict name -> basis matrix (n_station x n_coef)
        self.w_out_prior = w_out_prior
        self.w_marker = 1.0
        self.out0 = get_block(self.p0, "outline")
        oc = self.out0.reshape(-1, 2)
        self.out_free = np.repeat(oc[:, 1] > -1.0, 2)
        self.hubX = fl.hub_points(self.p0)
        self.sizes = []
        x0, steps = [], []
        for b in blocks:
            v = get_block(self.p0, b)
            if coarse and b in coarse:
                n = coarse[b].shape[1]
                x0.append(np.zeros(n)); steps.append(np.full(n, STEP[b]))
            else:
                n = len(v)
                x0.append(np.zeros(n)); steps.append(np.full(n, STEP[b]))
            self.sizes.append(n)
        self.nshape = int(sum(self.sizes))
        for _ in self.views:
            if free_cams:
                x0.append(np.zeros(self.ncam)); steps.append(fl.CAM_STEPS[:self.ncam])
        self.x0 = np.concatenate(x0) if x0 else np.zeros(0)
        self.steps = np.concatenate(steps) if steps else np.zeros(0)
        self.cam0 = [v.cam for v in self.views]

    def params(self, x):
        p = copy.deepcopy(self.p0)
        o = 0
        need = False
        for b, n in zip(self.blocks, self.sizes):
            dx = x[o:o + n]; o += n
            base = get_block(self.p0, b)
            if self.coarse and b in self.coarse:
                set_block(p, b, base + self.coarse[b] @ dx)
            elif b == "outline":
                set_block(p, b, base + dx * self.out_free)
            else:
                set_block(p, b, base + dx)
            if b not in ("outline", "az", "thickness", "mk", "mkp"):
                need = True
        if need:
            rebuild(p)
        return p

    def cams(self, x):
        if not self.free_cams:
            return list(self.cam0)
        out = []
        for i, c in enumerate(self.cam0):
            d = x[self.nshape + i * self.ncam: self.nshape + (i + 1) * self.ncam]
            out.append(fl.cam_apply(c, d))
        return out

    def points(self, p):
        return fl.model_points(p, hubX=self.hubX)      # the kernel applies global.azimuth_deg itself

    def update(self, x=None):
        p = self.params(self.x0 if x is None else x)
        X = self.points(p)
        for v in self.views:
            v.update_corr(p, X)
            clean_corr(v, X)

    def fun(self, x):
        p = self.params(x)
        X = self.points(p)
        cams = self.cams(x)
        rows = []
        for v, cam in zip(self.views, cams):
            c = v.corr
            rA, rB = v.residuals(X, cam)
            sA = math.sqrt(1000.0 / max(len(rA), 1)) * v.w_view
            sB = math.sqrt(1000.0 / max(len(rB), 1)) * v.w_view
            rC = v.feat_residuals(p, cam)
            sC = math.sqrt(300.0 / max(len(rC), 1))
            rows += [rA * c["wA"] * sA, rB * c["wB"] * sB, rC * sC]
        if "mk" in self.blocks or "mkp" in self.blocks:
            v0 = self.views[0]
            kk = [k for k, i in v0.screen_of_model.items() if i == MARKER_BLADE_SCREEN][0]
            mr = np.concatenate(marker_residuals(p, cams[0], kk))
            rows.append(mr * math.sqrt(self.w_marker * 1000.0 / len(mr)))
        data = np.concatenate(rows)
        pri = []
        for b in self.blocks:
            if b in SMOOTH and not (self.coarse and b in self.coarse):
                v = get_block(p, b)
                pri.append(np.diff(v, 2) / SMOOTH[b] * 3.0)
            if b == "c0" and C0_PRIOR is not None:
                pri.append((get_block(p, "c0") - C0_PRIOR[0]) / C0_PRIOR[1] * 3.0)
            if b == "outline":
                o = get_block(p, "outline").reshape(-1, 2)
                d2 = o - 0.5 * (np.roll(o, 1, 0) + np.roll(o, -1, 0))
                d20 = self.out0.reshape(-1, 2)
                d20 = d20 - 0.5 * (np.roll(d20, 1, 0) + np.roll(d20, -1, 0))
                pri.append(((d2 - d20) / 0.5).ravel() * 3.0)                      # keep local shape
                pri.append(((o - self.out0.reshape(-1, 2)) * self.w_out_prior).ravel() * 3.0)
        if self.free_cams:
            for v, cam in zip(self.views, cams):
                pri.append(np.array([(math.log(cam.f) - math.log(v.f_prior)) / 0.15 * 3.0]))
                if self.free_pp:
                    pri.append(np.array([(cam.cx - (v.sc.W - 1) / 2) / (0.08 * v.sc.W) * 3.0,
                                         (cam.cy - (v.sc.H - 1) / 2) / (0.08 * v.sc.H) * 3.0]))
        pri = np.concatenate(pri) if pri else np.zeros(0)
        r = np.concatenate([data, pri])
        rob = np.zeros(len(r), bool)
        rob[:len(data)] = True
        return r, rob

    def solve(self, n_outer=4, n_iter=6, c=3.0, tag="", hist=None, stage=""):
        x = self.x0.copy()
        for o in range(n_outer):
            self.update(x)
            x, f, _ = fl.lm_solve(self.fun, x, self.steps, n_iter=n_iter, c=c * math.sqrt(1000.0 / 600.0), verbose=True,
                                  tag=f"{tag}{o}")
            prev = (self.p0, list(self.cam0), getattr(self, "last", None))
            frac = 1.0
            while True:
                p = self.params(x * frac)
                for v, cam in zip(self.views, self.cams(x * frac)):
                    v.cam = cam
                self.p0 = p
                self.cam0 = [v.cam for v in self.views]
                m = metrics(self)
                tot = sum(a["blA"] + a["blB"] for a in m.values())
                if prev[2] is None or tot <= prev[2] * 1.01 or frac < 0.1:
                    break
                print(f"   outer step rejected ({tot:.3f} > {prev[2]:.3f}), frac {frac / 2}", flush=True)
                self.p0, self.cam0 = prev[0], prev[1]
                for v, cam in zip(self.views, self.cam0):
                    v.cam = cam
                frac *= 0.5
            self.last = tot
            x = np.zeros_like(x)
            print(f"== {tag}{o}: " + "  ".join(f"{k}: mean {a['mean']:.2f} p95 {a['p95']:.2f}" for k, a in m.items()), flush=True)
            print("     " + "  ".join(f"{k}: hubA {a['hubA']:.2f}({a['nhubA']}) blA {a['blA']:.2f} hubB {a['hubB']:.2f}({a['nhubB']}) blB {a['blB']:.2f} nA {a['nA']}" for k, a in m.items()), flush=True)
            if hist is not None:
                hist.add(p, self.views, stage, o, f)
        return self.p0


def clean_corr(v, X, tol=3.0):
    c = v.corr
    nh = len(X) - 12 * fl.NR
    rA, _ = v.residuals(X)
    keep = ~(((c["iA"] < nh) & (np.abs(rA) > tol)) | (np.abs(rA) > 8.0))
    c["iA"], c["wA"] = c["iA"][keep], c["wA"][keep]


def metrics(prob):
    p = prob.p0
    X = prob.points(p)
    out = {}
    for v in prob.views:
        v.update_corr(p, X)
        clean_corr(v, X)
        rA, rB = v.residuals(X)
        both = np.abs(np.concatenate([rA, rB]))
        part = fl.model_parts(len(X) - 12 * fl.NR)
        pA, pB = part[v.corr["iA"]], part[v.corr["iB"]]
        out[v.sid] = {"mean": float(both.mean()), "p95": float(np.quantile(both, 0.95)),
                      "sA": float(rA.mean()), "sB": float(rB.mean()),
                      "hubA": float(np.abs(rA[pA == 0]).mean()) if (pA == 0).any() else 0.0,
                      "blA": float(np.abs(rA[pA > 0]).mean()) if (pA > 0).any() else 0.0,
                      "hubB": float(np.abs(rB[pB == 0]).mean()) if (pB == 0).any() else 0.0,
                      "blB": float(np.abs(rB[pB > 0]).mean()) if (pB > 0).any() else 0.0,
                      "nA": int(len(rA)), "nhubA": int((pA == 0).sum()), "nhubB": int((pB == 0).sum())}
    return out


def overlays(st, tag):
    p = st["params"]
    q = copy.deepcopy(p)
    for v in st["views"]:
        # fitlib.overlay renders fan_mesh(params): bake the azimuth in through the kernel's own parameter
        fl.overlay(v, q, os.path.join(OUT, f"ov_{tag}_{v.sid}.png"), scale=1)


# ----------------------------------------------------------------------------------------------
# stages
# ----------------------------------------------------------------------------------------------
def make_views():
    cams = cb.hub_cameras()
    views = []
    for sid in fl.PHOTOS:
        v = fl.View(sid)
        v.cam = cams[sid]
        v.f_prior = cams[sid].f
        views.append(v)
    return views


def stage_init():
    p = base_params()
    views = make_views()
    for v in views:
        v.set_features(p)
    st = {"params": p, "views": views}
    prob = Problem(st, [], free_cams=False)
    # azimuth scan on photo 01 (intact fan), z / pitch on a coarse grid
    best = None
    for zz in (-18.0, -14.0, -10.0):
        for az in np.arange(0.0, 60.0, 3.0):
            q = copy.deepcopy(p)
            q["design"]["z"] = [zz] * len(STATIONS)
            rebuild(q)
            q["global"]["azimuth_deg"] = float(az)
            X = prob.points(q)
            v = views[0]
            v.update_corr(q, X)
            rA, rB = v.residuals(X)
            m = float(np.abs(np.concatenate([np.clip(rA, -40, 40), np.clip(rB, -40, 40)])).mean())
            if best is None or m < best[0]:
                best = (m, az, zz)
    print("azimuth scan:", best, flush=True)
    p["global"]["azimuth_deg"] = float(best[1])
    p["design"]["z"] = [best[2]] * len(STATIONS)
    rebuild(p)
    # missing pair for 02 / 05
    X = prob.points(p)
    for v in views[1:]:
        res = []
        for k in range(6):
            v.missing = (k, (k + 1) % 6)
            v.update_corr(p, X)
            rA, rB = v.residuals(X)
            res.append(float(np.abs(np.concatenate([np.clip(rA, -40, 40), np.clip(rB, -40, 40)])).mean()))
        k = int(np.argmin(res))
        v.missing = (k, (k + 1) % 6)
        print(v.sid, "missing", v.missing, [round(r, 1) for r in res], flush=True)
    st["params"] = p
    save("state_init.pkl", st)
    overlays(st, "init")
    return st


def weights(st):
    """Down-weight physically unreliable blades (model indices from the screen positions)."""
    p = st["params"]
    az = p["global"]["azimuth_deg"]
    for v in st["views"]:
        v.w_blade = np.ones(7)
        v.w_view = 1.0
        cam = v.cam
        # screen index of every model blade: clockwise on screen from the top-most tip
        tips = []
        for k in range(6):
            a = math.radians(az + 60.0 * k)
            Xt = np.array([[100.0 * math.cos(a), 100.0 * math.sin(a), -14.0]])
            uv, _ = fl.project(cam, Xt)
            tips.append(uv[0])
        tips = np.array(tips)
        c0 = fl.project(cam, np.array([[0.0, 0.0, -14.0]]))[0][0]
        ang = np.degrees(np.arctan2(tips[:, 0] - c0[0], -(tips[:, 1] - c0[1]))) % 360.0   # clockwise from up
        top = int(np.argmin(tips[:, 1]))
        order = np.argsort((ang - ang[top]) % 360.0)
        scr = getattr(v, "screen_of_model", None) or {int(k): i for i, k in enumerate(order)}
        v.screen_of_model = scr
        if v.sid == "01":
            for k, i in scr.items():
                if i == 5:
                    v.w_blade[1 + k] = 0.5        # lies on the caliper jaw
        else:
            # screen blade 1 was sawn half-way through its root and is bent out of position:
            # leave it out of the model for this view and ignore its image region
            k1 = [k for k, i in scr.items() if i == 1][0]
            v.missing = tuple(sorted(set(v.missing) | {k1}))
            if not getattr(v, "bent_masked", False):
                bj = fl.jload(fl.ROOT + f"/work/scene{v.sid}/blades.json")
                cj = np.array(fl.jload(fl.ROOT + f"/work/scene{v.sid}/contour_fan.json")["points"], float)
                i0, i1 = [e for e in bj["blades"] if e["index"] == 1][0]["contour_index_range"]
                poly = cj[i0:i1 + 1]
                m = np.zeros(v.validf.shape, np.uint8)
                fl.cv2.fillPoly(m, [np.round(poly).astype(np.int32)], 255)
                m = fl.cv2.dilate(m, np.ones((17, 17), np.uint8))
                v.bent_mask = m
                v.validf = np.where(m > 0, 0.0, v.validf)
                keep = m[np.clip(np.round(v.bp[:, 1]).astype(int), 0, m.shape[0] - 1),
                         np.clip(np.round(v.bp[:, 0]).astype(int), 0, m.shape[1] - 1)] == 0
                v.bp, v.bn = v.bp[keep], v.bn[keep]
                v.bent_masked = True
        print(v.sid, "screen index of model blades", scr, "missing", v.missing, flush=True)


def lin_basis(n):
    t = np.linspace(0, 1, n)
    return np.column_stack([np.ones(n), t, t * t])


def stage_coarse():
    st = load("state_init.pkl")
    weights(st)
    hist = fl.History(OUT + "/history")
    hist.add(st["params"], st["views"], "initial guess", 0, None)
    n = len(STATIONS)
    B3 = lin_basis(n)
    coarse = {"z": B3, "pitch_deg": B3, "theta_deg": B3[:, 1:]}
    prob = Problem(st, ["az", "z", "pitch_deg", "theta_deg"], free_cams=False, coarse=coarse)
    st["params"] = prob.solve(n_outer=4, n_iter=5, c=8.0, tag="coarseA", hist=hist, stage="coarse: blade pose")
    prob = Problem(st, ["az", "z", "pitch_deg", "theta_deg"], free_cams=True, coarse=coarse)
    st["params"] = prob.solve(n_outer=4, n_iter=5, c=5.0, tag="coarseB", hist=hist, stage="coarse: blade pose + cameras")
    save("state_coarse.pkl", st)
    overlays(st, "coarse")
    return st


def stage_fine(src="state_coarse.pkl", dst="state_fine.pkl", free_pp=False, blocks=None, n_outer=6, c=3.0, tag="fine",
               n_iter=5):
    st = load(src)
    weights(st)
    hist = fl.History(OUT + "/history" + ("" if tag.startswith("fine") else "_" + tag))
    blocks = blocks or ["az", "z", "pitch_deg", "theta_deg", "outline"]
    prob = Problem(st, blocks, free_cams=True, free_pp=free_pp)
    st["params"] = prob.solve(n_outer=n_outer, n_iter=n_iter, c=c, tag=tag, hist=hist, stage=tag)
    save(dst, st)
    overlays(st, tag)
    return st


def stage_export(src="state_fine.pkl"):
    st = load(src)
    p = st["params"]
    fm.save_params(p, os.path.join(OUT, "params.json"))
    fl.jsave(os.path.join(OUT, "cams.json"), fl.cams_dict(st["views"]))
    fm.export_model_dir(p, os.path.join(OUT, "model"))
    print("exported", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "init":
        stage_init()
    elif cmd == "coarse":
        stage_coarse()
    elif cmd == "fine":
        stage_fine()
    elif cmd == "fine2":
        stage_fine("state_fine.pkl", "state_fine2.pkl", free_pp=True,
                   blocks=["az", "z", "pitch_deg", "theta_deg", "yaw_deg", "outline"], n_outer=10, n_iter=2, c=2.5, tag="fine2")
    elif cmd == "camber":
        st = load("state_fine2.pkl")
        st["params"]["meta"]["marker_lines_ab"] = [v for a in (11.0, 21.0, 31.0, 41.0, 51.0, 61.0) for v in (a, 0.0)]
        save("state_fine2b.pkl", st)
        stage_fine("state_fine2b.pkl", "state_camber.pkl", free_pp=True,
                   blocks=["az", "z", "pitch_deg", "theta_deg", "yaw_deg", "outline", "c0", "c1", "mk"],
                   n_outer=8, n_iter=3, c=2.5, tag="camber")
    elif cmd == "template":
        st = load("state_camber.pkl")
        use_template(st["params"])
        save("state_tpl0.pkl", st)
        stage_fine("state_tpl0.pkl", "state_tpl.pkl", free_pp=True,
                   blocks=["az", "z", "pitch_deg", "theta_deg", "yaw_deg", "outline", "camA", "mk"],
                   n_outer=10, n_iter=3, c=2.5, tag="tpl")
    elif cmd in ("cam2", "tpl2"):
        st = load("state_fine2.pkl")
        st["params"]["meta"]["marker_lines_ab"] = [v for a in (11.0, 21.0, 31.0, 41.0, 51.0, 61.0) for v in (a, 0.0)]
        if cmd == "tpl2":
            use_template(st["params"])
        save(f"state_{cmd}_0.pkl", st)
        cb_ = ["c0", "c1"] if cmd == "cam2" else ["camA"]
        stage_fine(f"state_{cmd}_0.pkl", f"state_{cmd}.pkl", free_pp=True,
                   blocks=["az", "z", "pitch_deg", "theta_deg", "outline", "mkp"] + cb_,
                   n_outer=10, n_iter=3, c=2.5, tag=cmd)
    elif cmd == "cam3":
        C0_PRIOR = (0.13, 0.02)
        stage_fine("state_cam2.pkl", "state_cam3.pkl", free_pp=True,
                   blocks=["az", "z", "pitch_deg", "theta_deg", "outline", "mkp", "c0", "c1"],
                   n_outer=8, n_iter=3, c=2.5, tag="cam3")
    elif cmd == "final":
        C0_PRIOR = (0.13, 0.02)
        st = load("state_cam3.pkl")
        b = st["params"]["blade"]
        b["thickness"], b["thickness_tip"], b["thickness_y_tip"] = 2.0, 1.6, 66.0   # strip photos: ~2.0 root, ~1.6 tip
        save("state_final0.pkl", st)
        stage_fine("state_final0.pkl", "state_final.pkl", free_pp=True,
                   blocks=["az", "z", "pitch_deg", "theta_deg", "outline", "mkp", "c0", "c1"],
                   n_outer=6, n_iter=3, c=2.5, tag="final")
        stage_export("state_final.pkl")
    elif cmd == "export":
        stage_export(*(sys.argv[2:3]))
