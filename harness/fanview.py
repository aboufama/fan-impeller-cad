#!/usr/bin/env python3
"""fanview -- overlay-scoring library for the fan reverse-engineering project.

Conventions (shared by the whole team)
  * pixel (u, v) = (column, row), origin at the CENTRE of the top-left pixel.
  * fan frame in mm, +Z out of the closed hub face, origin on the axis in the
    plane of the flat annular top face.
  * ideal pinhole, OpenCV convention: Xc = R X + t, u = f Xc/Zc + cx,
    v = f Yc/Zc + cy, principal point at ((W-1)/2, (H-1)/2).

See README.md for the cost-function definition and the limitations.
"""
import ctypes
import hashlib
import json
import math
import os
import subprocess
import tempfile
import time

import cv2
import numpy as np
from scipy.optimize import least_squares, minimize
from scipy.spatial import cKDTree
from scipy.special import ndtri

cv2.setNumThreads(1)

ROOT = os.environ.get("FAN_ROOT", "/home/user/fan-cad")
WORK = os.path.join(ROOT, "work")
PHOTO_IDS = ("01", "02", "05")
HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------
# C rasteriser (compiled on first import; cv2 painter fallback if no compiler)
# --------------------------------------------------------------------------
_C_SRC = r"""
#include <stdint.h>
#include <math.h>
/* P: nv x 3 doubles (u, v, zc).  F: nf x 3 int32.  Pixel centres at integer
   coordinates; a pixel is covered when its centre is inside or on the edge of
   the projected triangle (either winding).  id must be preset to -1 and zb to
   +inf.  zb may be NULL (silhouette only: id is set to 0 where covered). */
void raster_idz(const double *P, const int32_t *F, int nf, int W, int H,
                int32_t *id, float *zb)
{
    for (int t = 0; t < nf; t++) {
        const double *a = P + 3 * (long)F[3 * t];
        const double *b = P + 3 * (long)F[3 * t + 1];
        const double *c = P + 3 * (long)F[3 * t + 2];
        double minx = fmin(a[0], fmin(b[0], c[0])), maxx = fmax(a[0], fmax(b[0], c[0]));
        double miny = fmin(a[1], fmin(b[1], c[1])), maxy = fmax(a[1], fmax(b[1], c[1]));
        if (!(maxx >= 0) || !(maxy >= 0) || !(minx <= W - 1) || !(miny <= H - 1)) continue;
        int x0 = (int)ceil(fmax(minx, 0.0)), x1 = (int)floor(fmin(maxx, (double)(W - 1)));
        int y0 = (int)ceil(fmax(miny, 0.0)), y1 = (int)floor(fmin(maxy, (double)(H - 1)));
        if (x0 > x1 || y0 > y1) continue;
        double area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
        if (area == 0.0) continue;
        double sgn = area > 0 ? 1.0 : -1.0;
        double inv = 1.0 / fabs(area);
        /* edge functions, oriented so that inside is >= 0 */
        double e0x = -(c[1] - b[1]) * sgn, e0y = (c[0] - b[0]) * sgn;
        double e1x = -(a[1] - c[1]) * sgn, e1y = (a[0] - c[0]) * sgn;
        double e2x = -(b[1] - a[1]) * sgn, e2y = (b[0] - a[0]) * sgn;
        double iza = 1.0 / a[2], izb = 1.0 / b[2], izc = 1.0 / c[2];
        for (int y = y0; y <= y1; y++) {
            double w0 = e0x * (x0 - b[0]) + e0y * (y - b[1]);
            double w1 = e1x * (x0 - c[0]) + e1y * (y - c[1]);
            double w2 = e2x * (x0 - a[0]) + e2y * (y - a[1]);
            long row = (long)y * W;
            for (int x = x0; x <= x1; x++) {
                if (w0 >= 0 && w1 >= 0 && w2 >= 0) {
                    if (zb) {
                        double iz = (w0 * iza + w1 * izb + w2 * izc) * inv;
                        float z = (float)(1.0 / iz);
                        if (z < zb[row + x]) { zb[row + x] = z; id[row + x] = t; }
                    } else {
                        id[row + x] = 0;
                    }
                }
                w0 += e0x; w1 += e1x; w2 += e2x;
            }
        }
    }
}
"""
_LIB = None
_LIB_ERR = None


def _load_lib():
    """Compile (once, atomically) and load the C kernel.  Returns None if impossible."""
    global _LIB, _LIB_ERR
    if _LIB is not None or _LIB_ERR is not None:
        return _LIB
    if os.environ.get("FANVIEW_NO_C"):
        _LIB_ERR = "disabled by FANVIEW_NO_C"
        return None
    tag = hashlib.sha1(_C_SRC.encode()).hexdigest()[:12]
    cands = [os.path.join(HERE, "_build"), os.path.join(tempfile.gettempdir(), "fanview_build")]
    for d in cands:
        so = os.path.join(d, f"raster_{tag}.so")
        try:
            if not os.path.exists(so):
                os.makedirs(d, exist_ok=True)
                src = os.path.join(d, f"raster_{tag}_{os.getpid()}.c")
                tmp = os.path.join(d, f"raster_{tag}_{os.getpid()}.so.tmp")
                with open(src, "w") as fh:
                    fh.write(_C_SRC)
                subprocess.run(["gcc", "-O3", "-shared", "-fPIC", "-o", tmp, src, "-lm"],
                               check=True, capture_output=True)
                os.replace(tmp, so)
                os.remove(src)
            lib = ctypes.CDLL(so)
            lib.raster_idz.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                       ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]
            lib.raster_idz.restype = None
            _LIB = lib
            return _LIB
        except Exception as e:  # try next location, then fall back
            _LIB_ERR = repr(e)
    return None


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
def rodrigues(rvec):
    return cv2.Rodrigues(np.asarray(rvec, float).reshape(3, 1))[0]


def rvec_of(R):
    return cv2.Rodrigues(np.asarray(R, float))[0].ravel()


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def ray_rot(d):
    """Minimal rotation taking the optical axis (0,0,1) onto the direction d."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    ax = np.cross([0.0, 0.0, 1.0], d)
    s = np.linalg.norm(ax)
    if s < 1e-12:
        return np.eye(3)
    return rodrigues(ax / s * math.atan2(s, d[2]))


def atomic_write_json(path, obj):
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, default=_json_default)
    os.replace(tmp, path)


def _json_default(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Camera):
        return o.to_dict()
    raise TypeError(type(o))


def sample(img, uv, border=cv2.BORDER_REPLICATE, value=0.0):
    """Bilinear sample of a float32 image at (N,2) pixel coordinates (u, v)."""
    uv = np.asarray(uv, np.float32)
    if len(uv) == 0:
        return np.zeros(0, np.float32)
    return cv2.remap(img, uv[:, 0].reshape(-1, 1), uv[:, 1].reshape(-1, 1), cv2.INTER_LINEAR,
                     borderMode=border, borderValue=value).ravel()


# --------------------------------------------------------------------------
# camera
# --------------------------------------------------------------------------
class Camera:
    """Ideal pinhole camera, OpenCV convention.  Xc = R X + t."""

    def __init__(self, f, cx, cy, rvec, tvec):
        self.f = float(f)
        self.cx = float(cx)
        self.cy = float(cy)
        self.rvec = np.asarray(rvec, float).reshape(3).copy()
        self.tvec = np.asarray(tvec, float).reshape(3).copy()
        self._R = None

    @property
    def R(self):
        if self._R is None:
            self._R = rodrigues(self.rvec)
        return self._R

    @property
    def t(self):
        return self.tvec

    @classmethod
    def from_Rt(cls, f, cx, cy, R, t):
        return cls(f, cx, cy, rvec_of(R), t)

    @classmethod
    def for_size(cls, f, size, R, t):
        W, H = size
        return cls.from_Rt(f, (W - 1) / 2.0, (H - 1) / 2.0, R, t)

    def to_cam(self, X):
        return np.asarray(X, float).reshape(-1, 3) @ self.R.T + self.tvec

    def project(self, X, return_depth=False):
        Xc = self.to_cam(X)
        z = Xc[:, 2]
        zs = np.where(np.abs(z) < 1e-9, 1e-9, z)
        uv = np.column_stack((self.f * Xc[:, 0] / zs + self.cx, self.f * Xc[:, 1] / zs + self.cy))
        return (uv, z) if return_depth else uv

    def backproject(self, uv, depth):
        """Fan-frame points for pixels uv (N,2) at camera depths Zc (N,)."""
        uv = np.asarray(uv, float).reshape(-1, 2)
        z = np.asarray(depth, float).reshape(-1)
        Xc = np.column_stack(((uv[:, 0] - self.cx) / self.f * z, (uv[:, 1] - self.cy) / self.f * z, z))
        return (Xc - self.tvec) @ self.R

    def rays(self, uv):
        """Camera centre and unit ray directions (fan frame) for pixels uv."""
        uv = np.asarray(uv, float).reshape(-1, 2)
        d = np.column_stack(((uv[:, 0] - self.cx) / self.f, (uv[:, 1] - self.cy) / self.f, np.ones(len(uv))))
        D = d @ self.R
        return self.centre, D / np.linalg.norm(D, axis=1, keepdims=True)

    @property
    def centre(self):
        return -self.R.T @ self.tvec

    def scaled(self, s):
        """Camera of the same view for an image resized by factor s (pixel-centre convention)."""
        if s == 1:
            return self
        c = Camera(self.f * s, (self.cx + 0.5) * s - 0.5, (self.cy + 0.5) * s - 0.5, self.rvec, self.tvec)
        c._R = self._R
        return c

    def mm_per_px(self, X=(0.0, 0.0, 0.0)):
        """Size of one pixel in mm at the depth of fan-frame point X (default: fan origin)."""
        return float(self.to_cam(X)[0, 2] / self.f)

    def view_angles(self):
        """Elevation of the camera above the fan's XY plane (deg, + on the +Z side), azimuth of
        the camera about Z (deg), and tilt = angle between the viewing ray to the origin and +Z."""
        c = self.centre
        elev = math.degrees(math.atan2(c[2], math.hypot(c[0], c[1])))
        return {"elevation_deg": elev, "azimuth_deg": math.degrees(math.atan2(c[1], c[0])),
                "axis_to_ray_deg": 90.0 - elev, "distance_mm": float(np.linalg.norm(c))}

    def to_dict(self):
        return {"f": self.f, "cx": self.cx, "cy": self.cy, "rvec": self.rvec.tolist(),
                "tvec": self.tvec.tolist()}

    @classmethod
    def from_dict(cls, d):
        return cls(d["f"], d["cx"], d["cy"], d["rvec"], d["tvec"])

    def to_json(self):
        return json.dumps(self.to_dict())

    @classmethod
    def from_json(cls, s):
        return cls.from_dict(json.loads(s))

    def copy(self):
        return Camera(self.f, self.cx, self.cy, self.rvec, self.tvec)

    def __repr__(self):
        return (f"Camera(f={self.f:.1f}, c=({self.cx:.1f},{self.cy:.1f}), rvec={np.round(self.rvec, 4).tolist()}, "
                f"tvec={np.round(self.tvec, 2).tolist()})")


# camera <-> decoupled 7-vector: (log f, u0, v0, log m, rotation about the viewing ray frame)
def cam_to_x(cam):
    t = cam.tvec
    u0 = cam.f * t[0] / t[2] + cam.cx
    v0 = cam.f * t[1] / t[2] + cam.cy
    Robj = ray_rot(t).T @ cam.R
    return np.array([math.log(cam.f), u0, v0, math.log(cam.f / t[2])]), Robj


def x_to_cam(x4, Robj, cx, cy, w=None):
    f = math.exp(x4[0])
    tz = f / math.exp(x4[3])
    t = np.array([(x4[1] - cx) / f * tz, (x4[2] - cy) / f * tz, tz])
    R = ray_rot(t) @ (rodrigues(w) @ Robj if w is not None else Robj)
    return Camera.from_Rt(f, cx, cy, R, t)


def cam_perturb(cam, dx):
    """Apply a 7-vector increment (dlogf, du0, dv0, dlogm, w3) to a camera."""
    x4, Robj = cam_to_x(cam)
    return x_to_cam(x4 + dx[:4], Robj, cam.cx, cam.cy, dx[4:7])


# --------------------------------------------------------------------------
# meshes / model
# --------------------------------------------------------------------------
class Mesh:
    """Indexed triangle mesh: v (N,3) float64 mm, f (M,3) int32, part (M,) int16 (0 hub, 1+k blade k)."""

    def __init__(self, v, f, part=None):
        self.v = np.ascontiguousarray(v, np.float64).reshape(-1, 3)
        self.f = np.ascontiguousarray(f, np.int32).reshape(-1, 3)
        self.part = np.zeros(len(self.f), np.int16) if part is None else np.asarray(part, np.int16)
        self._cache = {}

    @classmethod
    def from_tris(cls, tris, part=None):
        tris = np.asarray(tris, float).reshape(-1, 3, 3)
        return cls(tris.reshape(-1, 3), np.arange(len(tris) * 3).reshape(-1, 3), part)

    @property
    def tris(self):
        return self.v[self.f]

    def __len__(self):
        return len(self.f)

    def face_normals(self):
        if "n" not in self._cache:
            t = self.tris
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            ln = np.linalg.norm(n, axis=1, keepdims=True)
            self._cache["n"] = n / np.where(ln < 1e-30, 1.0, ln)
        return self._cache["n"]

    def transformed(self, R, t=(0, 0, 0)):
        return Mesh(self.v @ np.asarray(R, float).T + np.asarray(t, float), self.f, self.part)

    def scaled(self, k):
        return Mesh(self.v * k, self.f, self.part)

    @staticmethod
    def concat(meshes):
        vs, fs, ps, off = [], [], [], 0
        for m in meshes:
            vs.append(m.v)
            fs.append(m.f + off)
            ps.append(m.part)
            off += len(m.v)
        return Mesh(np.vstack(vs), np.vstack(fs), np.concatenate(ps))

    def clustered(self, cell):
        """Vertex-clustering decimation (grid of `cell` mm).  Silhouette error <= ~cell/2.  Cached."""
        if cell <= 0:
            return self
        key = ("cl", float(cell))
        if key not in self._cache:
            q = np.round(self.v / cell).astype(np.int64)
            q -= q.min(0)
            dims = q.max(0) + 1
            code = (q[:, 0] * dims[1] + q[:, 1]) * dims[2] + q[:, 2]
            uq, inv = np.unique(code, return_inverse=True)
            cnt = np.bincount(inv).astype(float)
            nv = np.column_stack([np.bincount(inv, self.v[:, k]) / cnt for k in range(3)])
            nf = inv[self.f]
            ok = (nf[:, 0] != nf[:, 1]) & (nf[:, 1] != nf[:, 2]) & (nf[:, 0] != nf[:, 2])
            nf, part = nf[ok], self.part[ok]
            srt = np.sort(nf, axis=1)
            _, first = np.unique(srt[:, 0] * (len(uq) ** 2) + srt[:, 1] * len(uq) + srt[:, 2], return_index=True) \
                if len(uq) < 2000000 else np.unique(srt, axis=0, return_index=True)
            self._cache[key] = Mesh(nv, nf[first], part[first])
        return self._cache[key]

    def for_pixel(self, mm_per_px):
        """Decimated version adequate for rendering at the given pixel size (mm)."""
        cell = 0.7 * mm_per_px
        if cell < 0.6 or len(self.f) < 1500:
            return self
        c = 2.0 ** math.floor(math.log2(cell))
        m = self.clustered(c)
        return m if len(m.f) < 0.8 * len(self.f) else self


def load_stl(path):
    import trimesh
    m = trimesh.load(path, force="mesh", process=True)
    return Mesh(np.asarray(m.vertices, float), np.asarray(m.faces, np.int32))


def load_model(model_dir):
    """Load a model directory -> parts dict {'hub', 'blade', 'blade_cut'|None, 'features'|None, 'dir'}."""
    parts = {"dir": os.path.abspath(model_dir), "blade_cut": None, "features": None}
    parts["hub"] = load_stl(os.path.join(model_dir, "hub.stl"))
    parts["blade"] = load_stl(os.path.join(model_dir, "blade.stl"))
    p = os.path.join(model_dir, "blade_cut.stl")
    if os.path.exists(p):
        parts["blade_cut"] = load_stl(p)
    p = os.path.join(model_dir, "features.json")
    if os.path.exists(p):
        with open(p) as fh:
            parts["features"] = json.load(fh)
    return parts


def parts_from_arrays(hub_tris, blade_tris, features=None, blade_cut_tris=None):
    """Build a parts dict from raw (N,3,3) triangle arrays (for in-process optimisers)."""
    as_mesh = lambda a: a if isinstance(a, Mesh) else Mesh.from_tris(a)
    return {"dir": None, "hub": as_mesh(hub_tris), "blade": as_mesh(blade_tris), "features": features,
            "blade_cut": None if blade_cut_tris is None else as_mesh(blade_cut_tris)}


def build_fan(parts, n=6, missing=()):
    """hub + blade rotated about Z by k*360/n, k = 0..n-1 (blades listed in `missing` left out)."""
    ms = [Mesh(parts["hub"].v, parts["hub"].f, np.zeros(len(parts["hub"].f), np.int16))]
    b = parts["blade"]
    for k in range(n):
        if k in missing:
            continue
        ms.append(Mesh(b.v @ rot_z(2 * math.pi * k / n).T, b.f, np.full(len(b.f), 1 + k, np.int16)))
    return Mesh.concat(ms)


def as_mesh(tris):
    return tris if isinstance(tris, Mesh) else Mesh.from_tris(tris)


def blade_tips(parts, n=6):
    """Fan-frame tip point of each blade k (mean of the 2 % of blade vertices of largest radius)."""
    v = parts["blade"].v
    r = np.hypot(v[:, 0], v[:, 1])
    tip = v[r >= np.quantile(r, 0.98)].mean(0)
    return np.array([rot_z(2 * math.pi * k / n) @ tip for k in range(n)])


def screen_indices(parts, cam, n=6):
    """Map model blade k -> screen index (0..n-1 clockwise on screen from the top-most tip)."""
    uv = cam.project(blade_tips(parts, n))
    c = cam.project(np.zeros((1, 3)))[0]
    ang = np.arctan2(uv[:, 1] - c[1], uv[:, 0] - c[0])  # increases clockwise on screen (v down)
    k0 = int(np.argmin(uv[:, 1]))
    rel = np.mod(ang - ang[k0], 2 * math.pi)
    order = np.argsort(rel)
    idx = np.empty(n, int)
    idx[order] = np.arange(n)
    return idx.tolist()


# --------------------------------------------------------------------------
# rendering
# --------------------------------------------------------------------------
def _clip_near(Xc, F, znear):
    """Clip triangles (camera space) against z = znear.  Returns new verts, faces, origin index."""
    z = Xc[:, 2]
    zf = z[F]
    nin = (zf > znear).sum(1)
    keep = np.nonzero(nin == 3)[0]
    cross = np.nonzero((nin > 0) & (nin < 3))[0]
    if len(cross) == 0:
        return Xc, F[keep], keep
    newv, newf, orig = [], [], []
    base = len(Xc)
    for ti in cross:
        idx = F[ti]
        poly = []
        for a in range(3):
            i, j = idx[a], idx[(a + 1) % 3]
            pi, pj = Xc[i], Xc[j]
            if pi[2] > znear:
                poly.append(pi)
            if (pi[2] > znear) != (pj[2] > znear):
                s = (znear - pi[2]) / (pj[2] - pi[2])
                poly.append(pi + s * (pj - pi))
        k = len(poly)
        b0 = base + len(newv)
        newv.extend(poly)
        for a in range(1, k - 1):
            newf.append((b0, b0 + a, b0 + a + 1))
            orig.append(ti)
    Xc2 = np.vstack([Xc, np.array(newv).reshape(-1, 3)])
    F2 = np.vstack([F[keep], np.array(newf, np.int32).reshape(-1, 3)])
    return Xc2, F2.astype(np.int32), np.concatenate([keep, np.array(orig, int)])


def render_idz(mesh, cam, size, depth=True, force_cv=False):
    """Rasterise `mesh` with camera `cam` into an image of size (W, H).

    Returns (idmap int32 HxW: index of the visible triangle or -1, zbuf float32 HxW: camera depth Zc
    in mm, +inf on the background).  With depth=False only coverage is computed (idmap 0 / -1,
    zbuf None), which is faster."""
    mesh = as_mesh(mesh)
    W, H = int(size[0]), int(size[1])
    Xc = mesh.v @ cam.R.T + cam.tvec
    F = mesh.f
    znear = 1e-3 * max(1.0, float(np.abs(cam.tvec).max()))
    orig = None
    if Xc[:, 2].min() <= znear:
        Xc, F, orig = _clip_near(Xc, F, znear)
        F = np.ascontiguousarray(F, np.int32)
    idm = np.full((H, W), -1, np.int32)
    zb = np.full((H, W), np.inf, np.float32) if depth else None
    if len(F) == 0:
        return idm, zb
    P = np.empty_like(Xc)
    P[:, 0] = cam.f * Xc[:, 0] / Xc[:, 2] + cam.cx
    P[:, 1] = cam.f * Xc[:, 1] / Xc[:, 2] + cam.cy
    P[:, 2] = Xc[:, 2]
    if orig is not None:  # vertices behind the camera are unused by the clipped faces, but keep finite
        P[~np.isfinite(P)] = 0.0
    lib = None if force_cv else _load_lib()
    if lib is not None:
        P = np.ascontiguousarray(P)
        lib.raster_idz(P.ctypes.data, F.ctypes.data, len(F), W, H, idm.ctypes.data,
                       zb.ctypes.data if depth else None)
    else:
        _raster_cv(P, F, idm, zb)
    if orig is not None and depth:
        idm = np.where(idm >= 0, orig[np.clip(idm, 0, None)], -1).astype(np.int32)
    return idm, zb


def _raster_cv(P, F, idm, zb):
    """Fallback: painter's algorithm with cv2.fillConvexPoly (per-triangle constant depth, coverage
    slightly dilated (~0.5 px) because OpenCV also draws the triangle outline)."""
    H, W = idm.shape
    SH = 6
    tri = P[F]
    uv = tri[:, :, :2]
    ok = (uv[:, :, 0].max(1) >= -1) & (uv[:, :, 1].max(1) >= -1) & (uv[:, :, 0].min(1) <= W) & (uv[:, :, 1].min(1) <= H)
    ids = np.nonzero(ok)[0]
    zc = tri[ids, :, 2].mean(1)
    order = ids[np.argsort(-zc)]  # far to near
    pts = np.round(np.clip(uv, -4 * W - 100, 5 * W + 100) * (1 << SH)).astype(np.int32)
    if zb is None:
        img = np.zeros((H, W), np.uint8)
        for i in order:
            cv2.fillConvexPoly(img, pts[i], 255, lineType=cv2.LINE_8, shift=SH)
        idm[img > 0] = 0
        return
    acc = np.full((H, W), -1.0, np.float32)
    for i in order:
        cv2.fillConvexPoly(acc, pts[i], float(i), lineType=cv2.LINE_8, shift=SH)
    idm[:] = acc.astype(np.int32)
    zmean = tri[:, :, 2].mean(1).astype(np.float32)
    zb[:] = np.where(idm >= 0, zmean[np.clip(idm, 0, None)], np.inf)


def render_silhouette(tris, cam, size, supersample=1):
    """Silhouette of the triangles seen by `cam` in an image of `size` = (W, H): uint8 mask, 255 inside.
    With supersample = k > 1 the mask is rendered at k-fold resolution and area-averaged (coverage)."""
    W, H = int(size[0]), int(size[1])
    k = int(supersample)
    if k <= 1:
        idm, _ = render_idz(tris, cam, (W, H), depth=False)
        return ((idm >= 0) * 255).astype(np.uint8)
    idm, _ = render_idz(tris, cam.scaled(k), (W * k, H * k), depth=False)
    cov = (idm >= 0).astype(np.float32).reshape(H, k, W, k).mean((1, 3))
    return np.round(cov * 255).astype(np.uint8)


def render_shaded(tris, cam, size, light=(-0.35, -0.5, -0.8)):
    """Z-buffered render.  Returns dict(depth float32 HxW (inf = background), normals float32 HxWx3
    (camera frame, facing the camera), shade uint8 HxW Lambert image, id int32 HxW, mask bool)."""
    mesh = as_mesh(tris)
    idm, zb = render_idz(mesh, cam, size, depth=True)
    fg = idm >= 0
    n_cam = (mesh.face_normals() @ cam.R.T).astype(np.float32)
    nm = np.zeros(idm.shape + (3,), np.float32)
    nm[fg] = n_cam[idm[fg]]
    flip = nm[..., 2] > 0  # make normals face the camera (camera looks along +z)
    nm[flip] *= -1
    L = np.asarray(light, np.float32)
    L = L / np.linalg.norm(L)
    lam = np.clip(nm @ L, 0, 1)
    shade = np.where(fg, 40 + 215 * (0.25 + 0.75 * lam), 0).astype(np.uint8)
    return {"depth": zb, "normals": nm, "shade": shade, "id": idm, "mask": fg}


def model_edges(depth, normals, mm_per_px=None, crease_deg=35.0, border=False):
    """Label visible model edges: uint8 map, 1 = outer silhouette, 2 = occlusion (depth jump),
    3 = crease (normal jump).  `mm_per_px` (Zc/f) scales the depth-jump threshold."""
    fg = np.isfinite(depth)
    out = np.zeros(depth.shape, np.uint8)
    if not fg.any():
        return out
    if mm_per_px is None:
        mm_per_px = 0.3
    zmed = float(np.median(depth[fg]))
    thr = max(1.2, 6.0 * mm_per_px)
    cosc = math.cos(math.radians(crease_deg))
    z = np.where(fg, depth, zmed).astype(np.float32)
    occ = np.zeros(depth.shape, bool)
    crs = np.zeros(depth.shape, bool)
    sil = np.zeros(depth.shape, bool)
    for ax in (0, 1):
        a = [slice(None)] * 2
        b = [slice(None)] * 2
        a[ax] = slice(0, -1)
        b[ax] = slice(1, None)
        a, b = tuple(a), tuple(b)
        both = fg[a] & fg[b]
        dz = z[b] - z[a]
        jump = both & (np.abs(dz) > thr)
        occ[a] |= jump & (dz > 0)   # mark the nearer pixel
        occ[b] |= jump & (dz < 0)
        dot = (normals[a] * normals[b]).sum(-1)
        crs[a] |= both & ~jump & (dot < cosc)
        sil[a] |= fg[a] & ~fg[b]
        sil[b] |= fg[b] & ~fg[a]
    if border:  # treat the image border as background (off by default: wrong for crops / tiles)
        sil[0, :] |= fg[0, :]
        sil[-1, :] |= fg[-1, :]
        sil[:, 0] |= fg[:, 0]
        sil[:, -1] |= fg[:, -1]
    out[crs] = 3
    out[occ] = 2
    out[sil] = 1
    return out


# --------------------------------------------------------------------------
# masks, signed distances, boundary points
# --------------------------------------------------------------------------
_SIG = 1.0


def mask_to_sdf(mask):
    """Signed distance (px) to the boundary of a boolean mask, negative inside.  Within 2 px of the
    boundary it is refined to sub-pixel accuracy from the Gaussian-blurred mask (edge = 50 % level)."""
    m8 = np.ascontiguousarray(mask, np.uint8)
    if m8.max() == 0:
        return np.full(m8.shape, 1e4, np.float32)
    if m8.min() > 0:
        return np.full(m8.shape, -1e4, np.float32)
    dout = cv2.distanceTransform(1 - m8, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    din = cv2.distanceTransform(m8, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    sdf = np.where(m8 > 0, 0.5 - din, dout - 0.5).astype(np.float32)
    g = cv2.GaussianBlur(m8.astype(np.float32), (0, 0), _SIG)
    near = (np.abs(sdf) < 2.0) & (g > 0.02) & (g < 0.98)
    sdf[near] = (-_SIG * ndtri(g[near].astype(np.float64))).astype(np.float32)
    return sdf


def boundary_points(mask, sdf=None):
    """Sub-pixel boundary points of a boolean mask.  Returns (pts (N,2) u,v ; pix (N,2) int x,y of the
    inside boundary pixel each point came from ; outward normals (N,2))."""
    m8 = np.ascontiguousarray(mask, np.uint8)
    er = cv2.erode(m8, cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3)), borderType=cv2.BORDER_CONSTANT,
                   borderValue=0)
    ys, xs = np.nonzero((m8 > 0) & (er == 0))
    if len(xs) == 0:
        z = np.zeros((0, 2))
        return z, z.astype(int), z
    g = cv2.GaussianBlur(m8.astype(np.float32), (0, 0), _SIG)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)[ys, xs]
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)[ys, xs]
    nrm = np.hypot(gx, gy)
    nrm[nrm < 1e-6] = 1.0
    n = -np.column_stack((gx, gy)) / nrm[:, None]  # outward
    d = _SIG * ndtri(np.clip(g[ys, xs], 0.03, 0.97).astype(np.float64))  # px the centre lies inside
    d = np.clip(d, -1.5, 1.5)
    pts = np.column_stack((xs, ys)).astype(float) + d[:, None] * n
    return pts, np.column_stack((xs, ys)), n


class MaskTarget:
    """An image-side silhouette: mask, ignore region, signed distance and boundary samples."""

    def __init__(self, mask, ignore=None, contour=None, ignore_dilate=3, border=3):
        mask = np.asarray(mask) > 0
        H, W = mask.shape
        self.W, self.H = W, H
        self.Wp, self.Hp = (W + 7) // 8 * 8, (H + 7) // 8 * 8  # padded to a multiple of 8
        self.mask = np.zeros((self.Hp, self.Wp), bool)
        self.mask[:H, :W] = mask
        ign = np.zeros((self.Hp, self.Wp), np.uint8)
        if ignore is not None:
            ign[:H, :W] = np.asarray(ignore) > 0
        self.ignore = ign > 0
        if ignore_dilate > 0:
            k = 2 * int(ignore_dilate) + 1
            ign = cv2.dilate(ign, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        valid = ign == 0
        b = int(border)
        valid[:b, :] = False
        valid[H - b:, :] = False
        valid[:, :b] = False
        valid[:, W - b:] = False
        self.valid = valid
        self.validf = valid.astype(np.float32)
        self.sdf = mask_to_sdf(self.mask)
        self.sdf_clip = np.clip(self.sdf, -60, 60)
        gx = cv2.Sobel(cv2.GaussianBlur(self.sdf_clip, (0, 0), 1.5), cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(cv2.GaussianBlur(self.sdf_clip, (0, 0), 1.5), cv2.CV_32F, 0, 1, ksize=3)
        pts, _, _ = boundary_points(self.mask, self.sdf)
        self.contour_source = "mask"
        if contour is not None and len(contour) > 20 and len(pts) > 20:
            # use the sub-pixel contour file only if it describes the same outline as the mask
            # (the mask is authoritative; verifiers may have replaced one without the other)
            cpts = np.asarray(contour, float).reshape(-1, 2)
            d1 = np.abs(sample(self.sdf, cpts))
            d2, _ = cKDTree(cpts).query(pts)
            self.contour_check = {"contour_to_mask_p995_px": float(np.quantile(d1, 0.995)),
                                  "mask_to_contour_p995_px": float(np.quantile(d2, 0.995))}
            if np.quantile(d1, 0.995) <= 1.5 and np.quantile(d2, 0.995) <= 2.0:
                pts = cpts
                self.contour_source = "contour file"
            else:
                self.contour_source = "mask (contour file inconsistent with the mask)"
        n = np.column_stack((sample(gx, pts), sample(gy, pts))).astype(float)
        ln = np.linalg.norm(n, axis=1)
        ln[ln < 1e-6] = 1.0
        ok = sample(self.validf, pts, cv2.BORDER_CONSTANT) > 0.999
        self.n_boundary = max(len(pts), 1)
        self.bpts_all = pts
        self.bpts = pts[ok]
        self.bnrm = (n / ln[:, None])[ok]
        self.ignored_boundary_fraction = float(1.0 - ok.mean()) if len(ok) else 1.0
        ys, xs = np.nonzero(self.mask & self.valid)
        self.area = float(len(xs))
        self.centroid = np.array([xs.mean(), ys.mean()]) if len(xs) else np.array([W / 2.0, H / 2.0])
        self.bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else (0, 0, W - 1, H - 1)
        self._lv = {}

    def level(self, s):
        """(mask, valid) at scale s in {1, 1/2, 1/4, 1/8} (exact block averaging)."""
        if s not in self._lv:
            if s == 1:
                self._lv[s] = (self.mask, self.valid)
            else:
                size = (int(round(self.Wp * s)), int(round(self.Hp * s)))
                m = cv2.resize(self.mask.astype(np.uint8) * 255, size, interpolation=cv2.INTER_AREA) > 127
                v = cv2.resize(self.valid.astype(np.uint8) * 255, size, interpolation=cv2.INTER_AREA) > 250
                self._lv[s] = (m, v)
        return self._lv[s]


# --------------------------------------------------------------------------
# scenes
# --------------------------------------------------------------------------
class Scene:
    """One view: image, masks and (for photos) hub features.  Build with load_scene()."""

    def __init__(self, sid, kind, image_path, mask, ignore, meta=None, contour=None, hub=None,
                 hub_edges=None, directory=None, ignore_dilate=None, border=None):
        self.id, self.kind, self.image_path, self.dir = sid, kind, image_path, directory
        self.meta = meta or {}
        H, W = np.asarray(mask).shape[:2]
        self.W, self.H = W, H
        if ignore_dilate is None:
            ignore_dilate = 3 if kind == "photo" else 6
        if border is None:
            border = 3 if kind == "photo" else 8
        self.target = MaskTarget(mask, ignore, contour, ignore_dilate, border)
        self.hub = hub or {}
        self.hub_edges = hub_edges or {}
        big = max(W, H)
        if kind == "video":
            self.f_prior, self.f_sigma = 1.0 * W, 0.15
            self.f_bounds = (0.7 * W, 1.3 * W)
        else:
            # weak log-normal prior: f is only weakly observable from silhouettes and runs to a bound
            # with a crude model.  Set scene.f_prior = None to switch it off.
            self.f_prior, self.f_sigma = 1.0 * big, 0.30
            self.f_bounds = (0.5 * big, 2.0 * big)
        fu = self.meta.get("face_up")
        self.face_up = fu if fu in ("closed", "open") else ("closed" if kind == "photo" else None)
        self._image = None

    @property
    def size(self):
        return (self.W, self.H)

    @property
    def cx(self):
        return (self.W - 1) / 2.0

    @property
    def cy(self):
        return (self.H - 1) / 2.0

    def image(self):
        if self._image is None:
            im = cv2.imread(self.image_path, cv2.IMREAD_COLOR) if self.image_path else None
            if im is None:
                im = np.full((self.H, self.W, 3), 90, np.uint8)
                im[self.target.mask[:self.H, :self.W]] = 200
            self._image = im
        return self._image

    def missing_expected(self):
        m = self.meta.get("removed_blade_positions")
        return list(m) if m else []


def _read_mask(path):
    m = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if m is None:
        raise FileNotFoundError(path)
    return m > 127


def _hub_features(hub_json):
    feats = hub_json.get("features", {})
    if isinstance(feats, dict):
        feats = [dict(v, name=k) for k, v in feats.items() if isinstance(v, dict)]
    out = {}
    for ft in feats:
        if ft.get("name"):
            out[ft["name"]] = ft
    return out


def load_scene(sid):
    """Load a photo scene ("01", "02", "05") or a video view ("vNNNN").  Data are read fresh from
    work/ every time (they may be replaced by verifiers)."""
    sid = str(sid)
    if sid in PHOTO_IDS:
        d = os.path.join(WORK, "scene" + sid)
        with open(os.path.join(d, "scene.json")) as fh:
            meta = json.load(fh)
        mask = _read_mask(os.path.join(d, "mask_fan.png"))
        ip = os.path.join(d, "mask_ignore.png")
        ignore = _read_mask(ip) if os.path.exists(ip) else None
        contour = None
        cp = os.path.join(d, "contour_fan.json")
        if os.path.exists(cp):
            with open(cp) as fh:
                c = json.load(fh)
            if isinstance(c, dict):
                c = c.get("points") or c.get("contour")
            try:
                contour = np.asarray(c, float).reshape(-1, 2)
            except Exception:
                contour = None
        hub, edges = {}, {}
        hp = os.path.join(d, "hub.json")
        if os.path.exists(hp):
            with open(hp) as fh:
                hub = _hub_features(json.load(fh))
        ep = os.path.join(d, "hub_edges.npz")
        if os.path.exists(ep):
            with np.load(ep) as z:
                edges = {k: np.asarray(z[k], float).reshape(-1, 2) for k in z.files}
        sc = Scene(sid, "photo", os.path.join(ROOT, "photos", sid + ".png"), mask, ignore, meta, contour,
                   hub, edges, d)
        return sc
    d = os.path.join(WORK, "video", sid)
    with open(os.path.join(d, "scene.json")) as fh:
        meta = json.load(fh)
    mask = _read_mask(os.path.join(d, "mask_fan.png"))
    ip = os.path.join(d, "mask_ignore.png")
    ignore = _read_mask(ip) if os.path.exists(ip) else None
    return Scene(sid, "video", os.path.join(d, meta.get("image", "frame_4x.png")), mask, ignore, meta,
                 directory=d)


def list_views(kind="all"):
    """Ids of the available views.  kind: 'photo' | 'video' (all video views) | 'core' (recommended
    video subset) | 'all' (photos + all video)."""
    vids, core = [], []
    p = os.path.join(WORK, "video", "video_views.json")
    if os.path.exists(p):
        with open(p) as fh:
            vv = json.load(fh)
        vids = [v["id"] for v in vv.get("views", [])]
        core = list(vv.get("core", []))
    if kind == "photo":
        return list(PHOTO_IDS)
    if kind == "video":
        return vids
    if kind == "core":
        return core
    return list(PHOTO_IDS) + vids


# --------------------------------------------------------------------------
# metrics
# --------------------------------------------------------------------------
def _stats(d):
    d = np.abs(np.asarray(d, float))
    if len(d) == 0:
        return {"n": 0, "mean": None, "median": None, "p90": None, "p95": None, "max": None}
    return {"n": int(len(d)), "mean": float(d.mean()), "median": float(np.median(d)),
            "p90": float(np.quantile(d, 0.9)), "p95": float(np.quantile(d, 0.95)), "max": float(d.max())}


def _scale_stats(st, k):
    return {a: (b if a == "n" or b is None else b * k) for a, b in st.items()}


def _model_boundary(target, mesh, cam, s=1.0, need3d=True):
    """Render at scale s; return dict with the model mask (level px), its sub-pixel boundary points
    in FULL-RES pixel coordinates, their fan-frame 3-D positions and visible triangle ids."""
    Ws, Hs = int(round(target.Wp * s)), int(round(target.Hp * s))
    cs = cam.scaled(s)
    idm, zb = render_idz(mesh, cs, (Ws, Hs), depth=need3d)
    mm = idm >= 0
    out = {"mask": mm, "id": idm, "s": s}
    pts, pix, nrm = boundary_points(mm)
    full = (pts + 0.5) / s - 0.5
    out["pts"], out["pix"], out["nrm"] = full, pix, nrm
    if need3d and len(pts):
        z = zb[pix[:, 1], pix[:, 0]]
        out["X"] = cam.backproject(full, z)
        out["tri"] = idm[pix[:, 1], pix[:, 0]]
    else:
        out["X"] = np.zeros((0, 3))
        out["tri"] = np.zeros(0, int)
    return out


def compare(target, mesh, cam, s=1.0, cap=None, maps=False, mb=None):
    """Boundary metrics between the model silhouette and a MaskTarget, excluding the (dilated) ignore
    region and a thin band at the image border.  Distances are in FULL-RES px whatever the scale s.

    Returns dict: iou, m2i / i2m / sym boundary statistics (px), signed arrays (positive = model
    outside the image mask for m2i; positive = image boundary outside the model for i2m), cost."""
    if mb is None:
        mb = _model_boundary(target, mesh, cam, s, need3d=False)
    mm = mb["mask"]
    tm, tv = target.level(s)
    inter = float((mm & tm & tv).sum())
    union = float(((mm | tm) & tv).sum())
    iou = inter / union if union > 0 else 0.0
    q = mb["pts"]
    okq = sample(target.validf, q, cv2.BORDER_CONSTANT) > 0.999 if len(q) else np.zeros(0, bool)
    dA = sample(target.sdf, q[okq]).astype(float)
    sdfM = mask_to_sdf(mm)
    p = target.bpts
    dB = sample(sdfM, (p + 0.5) * s - 0.5).astype(float) / s
    both = np.concatenate([np.abs(dA), np.abs(dB)])
    capv = cap if cap is not None else 30.0
    cost = float(0.5 * (np.minimum(np.abs(dA), capv).mean() if len(dA) else capv) +
                 0.5 * (np.minimum(np.abs(dB), capv).mean() if len(dB) else capv))
    out = {"iou": iou, "m2i": _stats(dA), "i2m": _stats(dB), "sym": _stats(both), "cost": cost,
           "signed_m2i": dA, "signed_i2m": dB, "pts_m2i": q[okq], "pts_i2m": p, "valid_m2i": okq,
           "model_out_area_px": float((mm & ~tm & tv).sum()) / (s * s),
           "image_out_area_px": float((tm & ~mm & tv).sum()) / (s * s)}
    if maps:
        sg = np.zeros(mm.shape, np.int8)
        sg[mm & ~tm] = 1     # model lies outside the image mask
        sg[tm & ~mm] = -1    # image mask not covered by the model
        sg[~tv] = 0
        out["signed_map"] = sg[:int(round(target.H * s)), :int(round(target.W * s))]
        out["model_mask"] = mm[:int(round(target.H * s)), :int(round(target.W * s))]
    return out


def metrics_dict(cmp_, cam):
    """JSON-friendly summary of a compare() result, in px and in mm (mm/px = Zc/f at the fan origin)."""
    k = cam.mm_per_px()
    out = {"iou": cmp_["iou"], "mm_per_px": k, "cost_px": cmp_["cost"],
           "boundary_px": cmp_["sym"], "boundary_mm": _scale_stats(cmp_["sym"], k),
           "model_to_image_px": cmp_["m2i"], "image_to_model_px": cmp_["i2m"],
           "model_to_image_mm": _scale_stats(cmp_["m2i"], k), "image_to_model_mm": _scale_stats(cmp_["i2m"], k),
           "signed_mean_px": {"model_outside_image": float(np.mean(cmp_["signed_m2i"])) if len(cmp_["signed_m2i"]) else None,
                              "image_outside_model": float(np.mean(cmp_["signed_i2m"])) if len(cmp_["signed_i2m"]) else None},
           "model_only_area_px": cmp_["model_out_area_px"], "image_only_area_px": cmp_["image_out_area_px"]}
    return out


# --------------------------------------------------------------------------
# hub feature circles
# --------------------------------------------------------------------------
def circle_residuals(cam, r, z, pts):
    """Signed reprojection residual (px) of image points against the projection of the fan-frame
    circle of radius r (mm) at height z (mm): + = point outside the circle."""
    pts = np.asarray(pts, float).reshape(-1, 2)
    C, D = cam.rays(pts)
    dz = np.where(np.abs(D[:, 2]) < 1e-9, 1e-9, D[:, 2])
    lam = (z - C[2]) / dz
    X = C + lam[:, None] * D
    rho = np.hypot(X[:, 0], X[:, 1])
    Xc = X.copy()
    Xc[:, :2] *= (r / np.maximum(rho, 1e-9))[:, None]
    uv = cam.project(Xc)
    d = np.linalg.norm(uv - pts, axis=1) * np.sign(rho - r)
    return np.where(lam > 0, d, 1e3)


def model_circles(parts, features=None):
    """List of feature circles {name, r, z} of the model (features.json 'circles')."""
    ft = features if features is not None else (parts.get("features") if parts else None)
    if not ft:
        return []
    circ = ft.get("circles", ft) if isinstance(ft, dict) else ft
    out = []
    for c in circ:
        try:
            out.append({"name": str(c["name"]), "r": float(c["r"]), "z": float(c["z"])})
        except Exception:
            pass
    return out


def feature_sets(scene, circles, min_conf=0.3, max_pts=80, sharp_only=True):
    """Match model circles with the scene's hub edge points.  Returns list of dicts
    {name, r, z, pts, conf, used}."""
    out = []
    for c in circles:
        pts = scene.hub_edges.get(c["name"])
        if pts is None or len(pts) < 8:
            continue
        info = scene.hub.get(c["name"], {})
        conf = float(info.get("confidence") or 0.5)
        sharp = bool(info.get("is_sharp_edge", True))
        step = max(1, len(pts) // max_pts)
        out.append({"name": c["name"], "r": c["r"], "z": c["z"], "pts": pts[::step], "conf": conf,
                    "used": conf >= min_conf and (sharp or not sharp_only), "sharp": sharp})
    return out


def feature_report(cam, fsets):
    rep = {}
    for fs in fsets:
        d = circle_residuals(cam, fs["r"], fs["z"], fs["pts"])
        d = d[np.abs(d) < 500]
        rep[fs["name"]] = {"r_mm": fs["r"], "z_mm": fs["z"], "n": int(len(d)), "used_in_fit": bool(fs["used"]),
                           "confidence": fs["conf"],
                           "mean_signed_px": float(d.mean()) if len(d) else None,
                           "rms_px": float(np.sqrt((d ** 2).mean())) if len(d) else None,
                           "max_abs_px": float(np.abs(d).max()) if len(d) else None}
    return rep


# --------------------------------------------------------------------------
# camera fitting
# --------------------------------------------------------------------------
def _unrobust(r, fs):
    """Value whose soft-L1 loss (scale fs) equals r^2/2, so that priors / penalties stay quadratic."""
    r = np.asarray(r, float)
    return np.sign(r) * fs * np.sqrt((1.0 + (r / fs) ** 2 / 2.0) ** 2 - 1.0)


def _icp(target, mesh, cam, s=1.0, n_outer=6, free_f=True, f_bounds=None, f_prior=None, f_sigma=0.15,
         fsets=(), feat_weight=1.0, f_scales=(12.0, 6.0, 3.0), nmax=1500, extra=None, tol_px=0.03,
         n_inner=6):
    """Alternate (render -> boundary correspondences) and (robust least squares on the 7 camera
    parameters).  Residuals (all in full-res px):
      A  signed distance of the image mask at the projected 3-D model-outline points,
      B  normal distance between each image boundary point and its nearest model-outline point,
      C  hub feature-circle reprojection (optional),  D  focal prior (optional),  extra(cam)."""
    cx, cy = cam.cx, cam.cy
    fs_used = [f for f in fsets if f["used"]]
    nfeat = sum(len(f["pts"]) for f in fs_used)
    for it in range(n_outer):
        mpp = cam.mm_per_px() / s
        msh = mesh.for_pixel(mpp)
        mb = _model_boundary(target, msh, cam, s, need3d=True)
        if len(mb["pts"]) < 12:
            break
        q, X = mb["pts"], mb["X"]
        okq = sample(target.validf, q, cv2.BORDER_CONSTANT) > 0.5
        stepA = max(1, int(okq.sum()) // nmax)
        XA = X[okq][::stepA]
        p_all, n_all = target.bpts, target.bnrm
        stepB = max(1, len(p_all) // nmax)
        pB, nB = p_all[::stepB], n_all[::stepB]
        Xq = X[okq] if okq.sum() >= 12 else X
        nref = math.sqrt(max(len(XA) + len(pB), 1) / 2.0)
        wA = nref / math.sqrt(max(len(XA), 1))
        wB = nref / math.sqrt(max(len(pB), 1))
        wC = nref * math.sqrt(feat_weight) / math.sqrt(max(nfeat, 1))
        fsc = f_scales[min(it, len(f_scales) - 1)]
        clipv = 60.0
        cam_it = cam
        for inner in range(n_inner):
            # (re-)associate every image boundary point with the nearest model-outline point
            if len(pB):
                _, nn = cKDTree(cam.project(Xq)).query(pB)
                XB = Xq[nn]
            else:
                XB = np.zeros((0, 3))
            x4, Robj = cam_to_x(cam)

            def resid(dx, x4=x4, Robj=Robj, XB=XB):
                d = np.zeros(7)
                if free_f:
                    d[:] = dx
                else:
                    d[1:] = dx
                c = x_to_cam(x4 + d[:4], Robj, cx, cy, d[4:7])
                res = []
                if len(XA):
                    uv = c.project(XA)
                    res.append(wA * sample(target.sdf_clip, uv) * sample(target.validf, uv, cv2.BORDER_CONSTANT))
                if len(pB):
                    uvb = c.project(XB)
                    res.append(wB * np.clip(((uvb - pB) * nB).sum(1), -clipv, clipv))
                for f_ in fs_used:
                    res.append(wC * math.sqrt(f_["conf"]) * np.clip(circle_residuals(c, f_["r"], f_["z"], f_["pts"]), -clipv, clipv))
                if free_f and f_prior:
                    res.append(_unrobust(np.array([nref * 0.7 * (x4[0] + d[0] - math.log(f_prior)) / f_sigma]), fsc))
                if extra is not None:
                    res.append(_unrobust(np.atleast_1d(extra(c)) * nref, fsc))
                return np.concatenate(res).astype(float)

            n = 7 if free_f else 6
            x0 = np.zeros(n)
            lo, hi = np.full(n, -np.inf), np.full(n, np.inf)
            if free_f and f_bounds:
                lo[0] = math.log(f_bounds[0]) - x4[0]
                hi[0] = math.log(f_bounds[1]) - x4[0]
                if lo[0] > -1e-6:
                    x0[0] = min(lo[0] + 1e-4, hi[0])
                if hi[0] < 1e-6:
                    x0[0] = max(hi[0] - 1e-4, lo[0])
            xs = np.array(([0.05] if free_f else []) + [1.0, 1.0, 0.004, 0.004, 0.004, 0.004])
            try:
                sol = least_squares(resid, x0, bounds=(lo, hi), x_scale=xs, loss="soft_l1", f_scale=fsc,
                                    max_nfev=10, method="trf", ftol=1e-4, xtol=1e-4, gtol=1e-8)
            except Exception:
                return cam
            d = np.zeros(7)
            if free_f:
                d[:] = sol.x
            else:
                d[1:] = sol.x
            new = x_to_cam(x4 + d[:4], Robj, cx, cy, d[4:7])
            mv_in = np.abs(new.project(XA[::8]) - cam.project(XA[::8])).max() if len(XA) else 0.0
            cam = new
            if mv_in < 0.1 / s:
                break
        # convergence: motion of the model outline points over this outer iteration
        mv = np.abs(cam.project(XA[::8]) - cam_it.project(XA[::8])).max() if len(XA) else 0.0
        if mv < tol_px / s and it >= 1:
            break
    return cam


def feature_cost(cam, fsets, cap=10.0):
    """Confidence-weighted mean capped |reprojection residual| (px) of the feature circles used in
    the fit; 0 when there are none.  Added (x 0.5) to the chamfer cost when cameras are ranked, so
    that a start or a polish step that leaves the hub features is not preferred."""
    num = den = 0.0
    for f_ in fsets:
        if f_["used"]:
            d = np.minimum(np.abs(circle_residuals(cam, f_["r"], f_["z"], f_["pts"])), cap)
            num += f_["conf"] * d.sum()
            den += f_["conf"] * len(d)
    return num / den if den > 0 else 0.0


def rank_cost(target, cmp_, cam, fsets=()):
    """Cost used to RANK candidate cameras (px): capped chamfer cost + (1 - IoU) x (mask area /
    boundary length) + 0.5 x feature-circle cost.  The middle term is the mean displacement implied
    by the area mismatch; unlike the capped chamfer it keeps growing for gross errors such as a
    blade lying where the image has none."""
    return float(cmp_["cost"] + (1.0 - cmp_["iou"]) * target.area / target.n_boundary + 0.5 * feature_cost(cam, fsets))


def _polish(target, mesh, cam, s, free_f, f_bounds, f_prior, f_sigma, maxfev=40, fsets=()):
    """Derivative-free polish (Nelder-Mead) of the rendered symmetric capped chamfer cost (plus the
    feature-circle cost and the focal prior)."""
    x4, Robj = cam_to_x(cam)
    cx, cy = cam.cx, cam.cy
    msh = mesh.for_pixel(cam.mm_per_px() / s)
    scale = np.array([0.02, 0.5, 0.5, 0.002, 0.002, 0.002, 0.002])
    if not free_f:
        scale[0] = 0.0

    def mk(y):
        d = y * scale
        if f_bounds:
            d[0] = np.clip(x4[0] + d[0], math.log(f_bounds[0]), math.log(f_bounds[1])) - x4[0]
        return x_to_cam(x4 + d[:4], Robj, cx, cy, d[4:7])

    def cost(y):
        c = mk(y)
        cm = compare(target, msh, c, s, cap=10.0)
        v = rank_cost(target, cm, c, fsets)
        if free_f and f_prior:
            v += 0.02 * ((math.log(c.f) - math.log(f_prior)) / f_sigma) ** 2
        return v

    c0 = cost(np.zeros(7))
    res = minimize(cost, np.zeros(7), method="Nelder-Mead",
                   options={"maxfev": maxfev, "xatol": 0.05, "fatol": 1e-3, "initial_simplex":
                            np.vstack([np.zeros(7)] + [np.eye(7)[k] for k in range(7)])})
    return (mk(res.x), float(res.fun), c0) if res.fun < c0 - 1e-4 else (cam, c0, c0)


def _coarse_iou(target, mesh, cam, s):
    idm, _ = render_idz(mesh, cam.scaled(s), (int(round(target.Wp * s)), int(round(target.Hp * s))), depth=False)
    mm = idm >= 0
    tm, tv = target.level(s)
    u = ((mm | tm) & tv).sum()
    return float((mm & tm & tv).sum()) / u if u else 0.0, mm


def _hub_radius(parts):
    v = parts["hub"].v
    r = np.hypot(v[:, 0], v[:, 1])
    rmax = float(np.quantile(r, 0.995))
    ztop = float(v[r > 0.97 * rmax, 2].max())
    return rmax, ztop


def circle_pose(ell, r, f, cx, cy, sol=+1):
    """Pose (unit normal n and centre c, camera frame) of a circle of radius r whose image is the
    ellipse `ell` {cx, cy, a, b, theta_deg}; sol = +1/-1 selects the tilt solution.  Weak-perspective
    start, refined by least squares on 48 ellipse points.  The normal faces the camera."""
    a, b, th = float(ell["a"]), float(ell["b"]), math.radians(float(ell["theta_deg"]))
    ang = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    ca, sa = math.cos(th), math.sin(th)
    pts = np.column_stack((ell["cx"] + a * np.cos(ang) * ca - b * np.sin(ang) * sa,
                           ell["cy"] + a * np.cos(ang) * sa + b * np.sin(ang) * ca))
    tau = math.acos(min(1.0, b / a))
    d = np.array([(ell["cx"] - cx) / f, (ell["cy"] - cy) / f, 1.0])
    Rr = ray_rot(d)
    minor = np.array([-sa, ca])
    n0 = Rr @ np.array([sol * math.sin(tau) * minor[0], sol * math.sin(tau) * minor[1], -math.cos(tau)])
    c0 = d * (f * r / a)

    def frame(n):
        n = n / np.linalg.norm(n)
        x = np.cross([0.0, 1.0, 0.0], n)
        if np.linalg.norm(x) < 1e-6:
            x = np.cross([1.0, 0.0, 0.0], n)
        x /= np.linalg.norm(x)
        return np.column_stack((x, np.cross(n, x), n))

    R0 = frame(n0)

    def cam_of(p):
        R = rodrigues([p[0], p[1], 0.0]) @ R0
        return Camera.from_Rt(f, cx, cy, R, c0 + p[2:5])

    sol_ = least_squares(lambda p: np.clip(circle_residuals(cam_of(p), r, 0.0, pts), -50, 50), np.zeros(5),
                         x_scale=[0.01, 0.01, 1, 1, 1], max_nfev=40)
    c = cam_of(sol_.x)
    return c.R, c.tvec


def _nms_take(cands, k, key="iou", sep=None):
    cands = sorted(cands, key=lambda c: -c[key])
    out = []
    for c in cands:
        if sep is None or all(sep(c, o) for o in out):
            out.append(c)
        if len(out) >= k:
            break
    return out


def _photo_inits(scene, parts, mesh, circles, az_range, log):
    """Initial cameras from a hub ellipse: f in {0.8, 1.0, 1.3} H, both tilt solutions, azimuth scan."""
    tg = scene.target
    best = None
    for c in circles:  # prefer a real feature circle of the model
        e = scene.hub.get(c["name"], {})
        if e.get("a") and e.get("b") and e.get("cx") is not None:
            sc = float(e.get("confidence") or 0) * min(1.0, float(e.get("arc_coverage_deg") or 0) / 180.0) * (1.0 if e.get("is_sharp_edge", True) else 0.5)
            if best is None or sc > best[0]:
                best = (sc, e, c["r"], c["z"], c["name"])
    if best is None or best[0] < 0.2:
        e = scene.hub.get("wall_silhouette_far", {})
        if e.get("a"):
            r, z = _hub_radius(parts)
            best = (0.1, e, r, z, "wall_silhouette_far~hub_rmax")
    if best is None:
        return None
    _, e, r, zc, name = best
    s = 0.125
    msh = mesh.for_pixel(8.0 * 0.3)
    cands = []
    for fH in (0.8, 1.0, 1.3):
        f = fH * scene.H
        for sol in (+1, -1):
            try:
                R0, c0 = circle_pose(e, r, f, scene.cx, scene.cy, sol)
            except Exception:
                continue
            t = c0 - zc * R0[:, 2]
            row = []
            for az in az_range:
                cam = Camera.from_Rt(f, scene.cx, scene.cy, R0 @ rot_z(math.radians(az)), t)
                iou, _ = _coarse_iou(tg, msh, cam, s)
                row.append({"cam": cam, "iou": iou, "fH": fH, "sol": sol, "az": float(az), "init": name})
            row.sort(key=lambda c: -c["iou"])
            cands.append(row[0])
            # a second, clearly different azimuth of the same family
            for c in row[1:]:
                if abs((c["az"] - row[0]["az"] + 180) % 360 - 180) > 20:
                    cands.append(c)
                    break
    return cands


def _align_scale_shift(tg, msh, cam, s, n_it=2):
    """Adjust (u0, v0, m) so that centroid and area of the rendered mask match the image mask on the
    valid region (cheap 2-D alignment used by the global search)."""
    tm, tv = tg.level(s)
    ys, xs = np.nonzero(tm & tv)
    if len(xs) < 10:
        return cam, 0.0
    ci = np.array([xs.mean(), ys.mean()])
    ai = float(len(xs))
    iou = 0.0
    for _ in range(n_it + 1):
        iou, mm = _coarse_iou(tg, msh, cam, s)
        if _ == n_it:
            break
        ym, xm = np.nonzero(mm & tv)
        if len(xm) < 10:
            break
        cm = np.array([xm.mean(), ym.mean()])
        k = math.sqrt(ai / len(xm))
        x4, Robj = cam_to_x(cam)
        o = (np.array([x4[1], x4[2]]) + 0.5) * s - 0.5       # projected origin at level s
        o_new = ci + (o - cm) * k
        x4[1], x4[2] = (o_new + 0.5) / s - 0.5
        x4[3] += math.log(min(max(k, 0.5), 2.0))
        cam = x_to_cam(x4, Robj, cam.cx, cam.cy)
    return cam, iou


def _video_inits(scene, mesh, log, elevs=None, az_step=10.0, roll_step=15.0, period=60.0):
    """Global multi-start for views without hub ellipses: viewing direction x azimuth x roll grid."""
    tg = scene.target
    s = 0.125
    f = scene.f_prior or 1.0 * max(scene.W, scene.H)
    R_fan = float(np.hypot(mesh.v[:, 0], mesh.v[:, 1]).max())
    bw = max(tg.bbox[2] - tg.bbox[0], tg.bbox[3] - tg.bbox[1], 8)
    m0 = bw / (2.0 * R_fan)
    msh = mesh.for_pixel(1.0 / (m0 * s))
    if elevs is None:
        elevs = (5, 15, 25, 35, 45, 55, 65, 75, 85)
    hemis = {"closed": (+1,), "open": (-1,)}.get(scene.face_up, (+1, -1))
    cands = []
    x4 = np.array([math.log(f), tg.centroid[0], tg.centroid[1], math.log(m0)])
    for hs in hemis:
        for el in elevs:
            e = math.radians(el) * hs
            for az in np.arange(0.0, period, az_step):
                a = math.radians(az)
                cdir = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
                zc = -cdir                                   # camera looks at the origin
                up = np.array([0.0, 0.0, 1.0])
                xc = np.cross(zc, up)                        # image x = right
                if np.linalg.norm(xc) < 1e-6:
                    xc = np.array([1.0, 0.0, 0.0])
                xc /= np.linalg.norm(xc)
                yc = np.cross(zc, xc)                        # image y = down
                Rb = np.vstack((xc, yc, zc))                 # fan -> camera (ray-aligned)
                for roll in np.arange(0.0, 360.0, roll_step):
                    Robj = rot_z(math.radians(roll)) @ Rb
                    cam = x_to_cam(x4, Robj, scene.cx, scene.cy)
                    cam, iou = _align_scale_shift(tg, msh, cam, s)
                    cands.append({"cam": cam, "iou": iou, "elev": el * hs, "az": float(az), "roll": float(roll)})
    return cands


def fit_camera(scene, parts, init=None, missing=None, features=None, polish=True, fast=False,
               n_refine=2, verbose=False, fix_f=False, mesh=None):
    """Find the camera (f, rvec, tvec; 7 dof) that best overlays the model on the scene.

    scene    Scene (load_scene) ; parts: model parts (load_model / parts_from_arrays)
    init     Camera to refine from (skips the global initialisation) or None
    missing  None -> taken from the scene (two adjacent blades for photos 02/05, none otherwise);
             "auto" -> same; tuple of MODEL blade indices otherwise.  Because the fan is 6-fold
             symmetric, the choice of the adjacent pair is absorbed by the camera azimuth, which is
             searched over the full turn; the result reports the missing blades as SCREEN indices.
    features None -> use parts['features'] if present; False -> no feature residuals; or a
             features dict {"circles": [...]}.
    Returns dict: camera, metrics, missing_model, missing_screen, features (residual report),
    starts (per-start table), timing."""
    t0 = time.time()
    nmiss = len(scene.missing_expected())
    if missing is None or missing == "auto":
        missing_model = tuple(range(nmiss)) if nmiss else ()
    else:
        missing_model = tuple(int(k) for k in missing)
    if mesh is None:
        mesh = build_fan(parts, 6, missing_model)
    tg = scene.target
    circles = [] if features is False else model_circles(parts, None if features in (None, True) else features)
    fsets = feature_sets(scene, circles) if (scene.kind == "photo" and circles) else []
    free_f = not fix_f
    kw = dict(free_f=free_f, f_bounds=scene.f_bounds, f_prior=scene.f_prior, f_sigma=scene.f_sigma or 0.15,
              fsets=fsets)
    starts = []
    log = (lambda *a: print(*a, flush=True)) if verbose else (lambda *a: None)

    def refine_full(cam, levels):
        for s, n_out, fsc in levels:
            cam = _icp(tg, mesh, cam, s=s, n_outer=n_out, f_scales=fsc, **kw)
        return cam

    if init is not None:
        cam = init.copy() if isinstance(init, Camera) else Camera.from_dict(init)
        levels = [(1.0, 3, (4.0, 3.0))] if fast else [(0.5, 3, (8.0, 4.0)), (1.0, 4, (4.0, 3.0))]
        cam = refine_full(cam, levels)
        finals = [{"cam": cam, "stage": "refine-from-init"}]
    else:
        if scene.kind == "photo" and scene.hub:
            az_range = np.arange(0, 360, 6.0) if missing_model else np.arange(0, 60, 6.0)
            cands = _photo_inits(scene, parts, mesh, circles, az_range, log)
        else:
            cands = None
        if not cands:
            cands = _video_inits(scene, mesh, log, period=360.0 if missing_model else 60.0)
            sep = lambda a, b: (abs(a["elev"] - b["elev"]) > 12 or abs((a["az"] - b["az"] + 30) % 60 - 30) > 12
                                or abs((a["roll"] - b["roll"] + 180) % 360 - 180) > 20)
            cands = _nms_take(cands, 6, "iou", sep)
        log(f"[{scene.id}] {len(cands)} coarse candidates, best IoU {max(c['iou'] for c in cands):.3f} ({time.time() - t0:.1f}s)")
        if len(cands) > 6:   # keep the 6 best coarse candidates plus the best one of every focal start
            cands.sort(key=lambda c: -c["iou"])
            keep = cands[:6]
            for fH in sorted(set(c.get("fH") for c in cands if c.get("fH"))):
                bf = next(c for c in cands if c.get("fH") == fH)
                if not any(bf is k for k in keep):
                    keep.append(bf)
            cands = keep
        # stage 1: quarter-resolution ICP on every candidate
        for c in cands:
            cam = _icp(tg, mesh, c["cam"], s=0.25, n_outer=5, f_scales=(16.0, 10.0, 6.0), nmax=500, n_inner=3, **kw)
            cm = compare(tg, mesh.for_pixel(cam.mm_per_px() * 4), cam, 0.25)
            c.update(cam1=cam, cost1=rank_cost(tg, cm, cam, fsets), iou1=cm["iou"])
        cands.sort(key=lambda c: c["cost1"])
        finals = []
        for c in cands[:max(1, n_refine)]:
            cam = refine_full(c["cam1"], [(0.5, 4, (8.0, 5.0, 4.0)), (1.0, 4, (4.0, 3.0))])
            finals.append({"cam": cam, "stage": "full", "from": {k: v for k, v in c.items() if k not in ("cam", "cam1")}})
        for c in cands:
            starts.append({k: (v.to_dict() if isinstance(v, Camera) else v) for k, v in c.items() if k != "cam"})
    best = None
    for fz in finals:
        cm = compare(tg, mesh, fz["cam"], 1.0)
        fz["cmp"] = cm
        fz["total"] = rank_cost(tg, cm, fz["cam"], fsets)
        if best is None or fz["total"] < best["total"]:
            best = fz
    cam = best["cam"]
    pol = None
    if polish and not fast:
        ps = 1.0 if scene.kind == "video" else 0.5
        cam2, c1, c0 = _polish(tg, mesh, cam, ps, free_f, scene.f_bounds, scene.f_prior, scene.f_sigma or 0.15,
                               fsets=fsets)
        cm2 = compare(tg, mesh, cam2, 1.0)
        tot2 = rank_cost(tg, cm2, cam2, fsets)
        pol = {"total_cost_before": best["total"], "total_cost_after": tot2, "accepted": bool(tot2 < best["total"]),
               "definition": "rank_cost = cost_px + (1 - IoU) x area / boundary length + 0.5 x feature-circle cost"}
        if tot2 < best["total"]:
            cam, best = cam2, {"cam": cam2, "cmp": cm2, "total": tot2}
    cmp_ = best["cmp"]
    scr = screen_indices(parts, cam)
    out = {"camera": cam, "metrics": metrics_dict(cmp_, cam), "compare": cmp_,
           "feature_cost_px": feature_cost(cam, fsets), "rank_cost_px": best["total"],
           "missing_model": list(missing_model), "missing_screen": sorted(scr[k] for k in missing_model),
           "missing_expected_screen": scene.missing_expected(),
           "features": feature_report(cam, fsets), "starts": starts, "polish": pol,
           "view": cam.view_angles(), "f_over_long_side": cam.f / max(scene.W, scene.H),
           "seconds": time.time() - t0}
    return out


def evaluate_view(scene, parts, cam, missing_model=(), features=None, mesh=None, maps=False):
    """Metrics of a model for a FIXED camera (no fitting).  Fast path for optimisers."""
    if mesh is None:
        mesh = build_fan(parts, 6, tuple(missing_model))
    cmp_ = compare(scene.target, mesh, cam, 1.0, maps=maps)
    circles = [] if features is False else model_circles(parts, None if features in (None, True) else features)
    fsets = feature_sets(scene, circles) if (scene.kind == "photo" and circles) else []
    return {"camera": cam, "metrics": metrics_dict(cmp_, cam), "compare": cmp_,
            "missing_model": list(missing_model),
            "missing_screen": sorted(screen_indices(parts, cam)[k] for k in missing_model),
            "missing_expected_screen": scene.missing_expected(),
            "features": feature_report(cam, fsets), "view": cam.view_angles(),
            "f_over_long_side": cam.f / max(scene.W, scene.H)}


def view_residuals(scene, parts, cam, missing_model=(), clip_px=40.0, mesh=None, units="px"):
    """Per-boundary-point signed residuals of one view for shape optimisation.

    Returns dict:
      r_i2m (N,)   signed distance of the model silhouette at the N FIXED image boundary points
                   (+ = the image outline lies outside the model: model too small there);
      r_m2i (N,)   fixed-length companion: for each image boundary point, the largest-magnitude
                   signed image-mask distance among the model outline points that have this image
                   point as their nearest one (+ = model sticks out of the image mask; 0 if none);
      fixed (2N,)  concatenation of both, clipped to +-clip_px: constant length for a given scene,
                   directly usable as a least-squares residual vector;
      pts_i2m (N,2) the image points; m2i_pts (M,2), m2i_signed (M,), m2i_X (M,3), m2i_part (M,)
                   the raw model outline points (image px, signed distance, fan-frame position and
                   part id: 0 hub, 1+k blade k);  mm_per_px.
    units = "mm" multiplies all distances by Zc/f at the fan origin."""
    if mesh is None:
        mesh = build_fan(parts, 6, tuple(missing_model))
    tg = scene.target
    mb = _model_boundary(tg, mesh, cam, 1.0, need3d=True)
    cm = compare(tg, mesh, cam, 1.0, mb=mb)
    ok = cm["valid_m2i"]
    q, dq = mb["pts"][ok], cm["signed_m2i"]
    p = tg.bpts
    r_m2i = np.zeros(len(p))
    if len(q) and len(p):
        _, nn = cKDTree(p).query(q)
        order = np.argsort(np.abs(dq))
        r_m2i[nn[order]] = dq[order]          # largest magnitude wins
    k = cam.mm_per_px() if units == "mm" else 1.0
    c = clip_px
    tri = mb["tri"][ok] if len(mb["tri"]) else np.zeros(0, int)
    return {"r_i2m": np.clip(cm["signed_i2m"], -c, c) * k, "r_m2i": np.clip(r_m2i, -c, c) * k,
            "fixed": np.concatenate([np.clip(cm["signed_i2m"], -c, c), np.clip(r_m2i, -c, c)]) * k,
            "pts_i2m": p, "m2i_pts": q, "m2i_signed": np.clip(dq, -c, c) * k,
            "m2i_X": mb["X"][ok] if len(mb["X"]) else np.zeros((0, 3)),
            "m2i_part": mesh.part[np.clip(tri, 0, None)] if len(tri) else np.zeros(0, int),
            "mm_per_px": cam.mm_per_px(), "iou": cm["iou"], "units": units}
