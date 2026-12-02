#!/usr/bin/env python3
"""render.py - tiny painter's-algorithm rasteriser for previews of the kernel meshes.

Camera model = the team convention: ideal pinhole, OpenCV axes,
X_cam = R @ X_fan + t, u = f*Xc/Zc + cx, v = f*Yc/Zc + cy, principal point at the
image centre ((W-1)/2, (H-1)/2).  Preview quality only (no z-buffer: triangles are depth
sorted, back faces culled)."""
import math
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fanmodel as fm  # noqa: E402

cv2.setNumThreads(1)


def look_at(cam_pos, target=(0, 0, 0), up=(0, 0, 1)):
    """R, t of a camera at cam_pos looking at target; 'up' appears up-screen."""
    c = np.asarray(cam_pos, float); tg = np.asarray(target, float)
    zc = tg - c; zc /= np.linalg.norm(zc)
    xc = np.cross(zc, np.asarray(up, float))
    if np.linalg.norm(xc) < 1e-9:
        xc = np.array([1.0, 0, 0])
    xc /= np.linalg.norm(xc)
    yc = np.cross(zc, xc)
    R = np.vstack([xc, yc, zc])
    return R, -R @ c


def camera_tilted(tilt_deg, dist, azim_deg=-90.0, up=(0, 1, 0), below=False):
    """Camera at distance dist from the origin, its optical axis tilted tilt_deg from the
    fan axis (seen from +Z, or from -Z if below), standing at azimuth azim_deg."""
    t = math.radians(tilt_deg); a = math.radians(azim_deg)
    s = -1.0 if below else 1.0
    pos = dist * np.array([math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), s * math.cos(t)])
    return look_at(pos, up=up)


def project(X, R, t, f, size):
    W, H = size
    Xc = X @ R.T + t
    u = f * Xc[..., 0] / Xc[..., 2] + (W - 1) / 2
    v = f * Xc[..., 1] / Xc[..., 2] + (H - 1) / 2
    return np.stack([u, v], axis=-1), Xc[..., 2]


def render(tris, R, t, f, size=(900, 900), part=None, bg=(150, 175, 200), light=(0.3, 0.5, 0.8),
           edges=False):
    """Flat-shaded image (BGR uint8) of triangles (M,3,3) in the fan frame."""
    W, H = size
    img = np.empty((H, W, 3), np.uint8); img[:] = bg
    Xc = tris @ R.T + t
    n = np.cross(Xc[:, 1] - Xc[:, 0], Xc[:, 2] - Xc[:, 0])
    ln = np.linalg.norm(n, axis=1)
    ok = ln > 1e-12
    n[ok] /= ln[ok, None]
    view = -Xc.mean(axis=1); view /= np.linalg.norm(view, axis=1, keepdims=True)
    front = ok & (np.einsum("ij,ij->i", n, view) > 0) & (Xc[:, :, 2].min(axis=1) > 1e-3)
    L = -np.asarray(light, float); L /= np.linalg.norm(L)
    shade = 0.35 + 0.65 * np.clip(n @ L, 0, 1) * 0.8 + 0.13 * np.clip(np.einsum("ij,ij->i", n, view), 0, 1)
    uv = np.stack([f * Xc[..., 0] / Xc[..., 2] + (W - 1) / 2, f * Xc[..., 1] / Xc[..., 2] + (H - 1) / 2], axis=-1)
    order = np.argsort(-Xc[:, :, 2].mean(axis=1))
    base = np.array([238, 240, 240], float)
    pts = np.round(uv * 16).astype(np.int32)
    for i in order:
        if not front[i]:
            continue
        col = base * shade[i]
        if part is not None and part[i] >= 0 and part[i] % 2:
            col = col * np.array([0.97, 0.97, 1.0])
        cv2.fillConvexPoly(img, pts[i], tuple(int(min(c, 255)) for c in col), lineType=cv2.LINE_AA, shift=4)
        if edges:
            cv2.polylines(img, [pts[i]], True, (90, 90, 90), 1, cv2.LINE_AA, shift=4)
    return img


def silhouette_mask(tris, R, t, f, size):
    W, H = size
    mask = np.zeros((H, W), np.uint8)
    uv, z = project(tris, R, t, f, size)
    pts = np.round(uv * 16).astype(np.int32)
    for i in range(len(pts)):
        if z[i].min() > 1e-3:
            cv2.fillConvexPoly(mask, pts[i], 255, shift=4)
    return mask


def previews(params, out_dir, prefix="preview"):
    os.makedirs(out_dir, exist_ok=True)
    fan = fm.fan_mesh(params, underside=True)
    T, part = fan["tris"], fan["part"]
    out = {}
    views = {
        "top": (camera_tilted(0.0, 600.0), 1800.0, (900, 900)),
        # photo 01: 1144x1572, f ~ 1123 px, fan ~ 400 mm away, axis tilted ~28 deg, camera on the near (-Y) side
        "oblique28": (camera_tilted(28.0, 430.0, azim_deg=-90.0, up=(0, 0, 1)), 1123.0, (760, 760)),
        "side": (camera_tilted(88.0, 600.0, azim_deg=-90.0, up=(0, 0, 1)), 1800.0, (900, 500)),
        "underside": (camera_tilted(25.0, 500.0, azim_deg=-90.0, up=(0, 0, -1), below=True), 1500.0, (900, 900)),
    }
    for name, ((R, t), f, size) in views.items():
        img = render(T, R, t, f, size, part)
        path = os.path.join(out_dir, f"{prefix}_{name}.png")
        cv2.imwrite(path, img)
        out[name] = path
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--params")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "default"))
    a = ap.parse_args()
    p = fm.load_params(a.params) if a.params else fm.default_params()
    print(previews(p, a.out))
