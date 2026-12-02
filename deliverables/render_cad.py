#!/usr/bin/env python3
"""Shaded previews and turntable frames of deliverables/fan.stl.

    python3 deliverables/render_cad.py             # stills -> deliverables/renders/
    python3 deliverables/render_cad.py turntable   # + 90 turntable frames -> deliverables/renders/turn/

Uses the z-buffer rasteriser of harness/fanview.py (2x supersampled, two lights + specular, crease lines)."""
import math, os, sys
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "harness"))
sys.path.insert(0, os.path.join(ROOT, "model"))
import fanview as fv
import render as rd

OUT = os.path.join(ROOT, "deliverables", "renders")
PLASTIC = np.array([228, 233, 238], np.float32)          # BGR, off-white


def _dirn(v):
    v = np.asarray(v, np.float32)
    return v / np.linalg.norm(v)


def load_mesh(path):
    """STL -> (fanview mesh with merged vertices, per-corner normals: smooth except across creases)."""
    import trimesh
    tm = trimesh.load(path, process=True)
    V, F = np.asarray(tm.vertices, float), np.asarray(tm.faces, np.int32)
    mesh = fv.Mesh(V, F)
    cr = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    fn = cr / np.maximum(np.linalg.norm(cr, axis=1), 1e-12)[:, None]
    # per-corner normal = area-weighted mean of the faces around the vertex within 30 deg of this face
    flat = F.ravel()
    order = np.argsort(flat, kind="stable")
    vs, fs = flat[order], order // 3
    start = np.searchsorted(vs, np.arange(len(V)))
    deg = np.diff(np.r_[start, len(vs)])
    rep = deg[vs]
    I = np.repeat(np.arange(len(vs)), rep)
    J = start[vs][I] + (np.arange(len(I)) - np.repeat(np.cumsum(rep) - rep, rep))
    ok = np.einsum("ij,ij->i", fn[fs[I]], fn[fs[J]]) > math.cos(math.radians(30))
    acc = np.zeros((len(vs), 3))
    for k in range(3):
        acc[:, k] = np.bincount(I[ok], weights=cr[fs[J[ok]], k], minlength=len(vs))
    acc /= np.maximum(np.linalg.norm(acc, axis=1), 1e-12)[:, None]
    cn = np.empty((len(F) * 3, 3))
    cn[order] = acc
    cn = cn.reshape(len(F), 3, 3)
    return mesh, cn.astype(np.float32)


def shade(model, R, t, f_rel, size, ss=2, lines=True):
    """f_rel = focal length / image height."""
    mesh, cn = model
    W, H = size
    big = (W * ss, H * ss)
    cam = fv.Camera.for_size(f_rel * H * ss, big, R, t)
    idm, zb = fv.render_idz(mesh, cam, big)
    fg = idm >= 0
    ids = idm[fg]
    P = cam.project(mesh.v)[:, :2]
    tri = mesh.f[ids]
    pa, pb, pc = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
    yx = np.argwhere(fg)
    v0, v1, v2 = pb - pa, pc - pa, yx[:, ::-1].astype(float) - pa
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.where(np.abs(d00 * d11 - d01 * d01) < 1e-12, 1.0, d00 * d11 - d01 * d01)
    w1 = np.clip((d11 * d20 - d01 * d21) / den, 0, 1)
    w2 = np.clip((d00 * d21 - d01 * d20) / den, 0, 1)
    w0 = np.clip(1 - w1 - w2, 0, 1)
    nw = w0[:, None] * cn[ids, 0] + w1[:, None] * cn[ids, 1] + w2[:, None] * cn[ids, 2]
    nw = (nw @ cam.R.T).astype(np.float32)
    nw /= np.maximum(np.linalg.norm(nw, axis=1), 1e-9)[:, None]
    nm = np.zeros(idm.shape + (3,), np.float32)
    nm[fg] = nw
    nm[nm[..., 2] > 0] *= -1
    key, fill = _dirn((-0.45, -0.65, -0.62)), _dirn((0.7, 0.25, -0.55))
    half = _dirn(key + np.array([0, 0, -1], np.float32))
    lam = 0.22 + 0.62 * np.clip(nm @ key, 0, 1) + 0.22 * np.clip(nm @ fill, 0, 1)
    spec = 0.25 * np.clip(nm @ half, 0, 1) ** 40
    img = np.clip(lam[..., None] * PLASTIC + 255 * spec[..., None], 0, 255)
    yy = np.linspace(0, 1, big[1], dtype=np.float32)[:, None, None]
    bg = (1 - yy) * np.array([62, 54, 48], np.float32) + yy * np.array([30, 26, 24], np.float32)
    img = np.where(fg[..., None], img, np.broadcast_to(bg, img.shape))
    if lines:                                             # silhouette / crease lines, like a CAD view
        z = np.where(fg, zb, 2 * zb[fg].max()).astype(np.float32)     # depth steps (2nd difference: none on planes)
        d2 = np.zeros_like(z)
        d2[1:-1] = np.abs(z[2:] - 2 * z[1:-1] + z[:-2])
        d2[:, 1:-1] = np.maximum(d2[:, 1:-1], np.abs(z[:, 2:] - 2 * z[:, 1:-1] + z[:, :-2]))
        dn = np.maximum(np.linalg.norm(np.diff(nm, axis=0, prepend=nm[:1]), axis=2),
                        np.linalg.norm(np.diff(nm, axis=1, prepend=nm[:, :1]), axis=2))
        e = ((d2 > 0.004 * z) | (dn > 0.6)) & fg
        e = cv2.dilate(e.astype(np.uint8), np.ones((ss, ss), np.uint8)).astype(np.float32)
        img = img * (1 - 0.55 * e[..., None])
    return cv2.resize(img.astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA)


def orbit(az_deg, el_deg, dist, target=(0, 0, -12)):
    a, e = math.radians(az_deg), math.radians(el_deg)
    pos = np.asarray(target, float) + dist * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    up = (0, 0, 1) if abs(el_deg) < 89 else (0, 1, 0)
    return rd.look_at(pos, target, up=up)


def label(img, text, sub=None):
    cv2.putText(img, text, (24, 44), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
    if sub:
        cv2.putText(img, sub, (24, 76), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 210, 220), 1, cv2.LINE_AA)
    return img


def main(argv):
    os.makedirs(OUT, exist_ok=True)
    mesh = load_mesh(os.path.join(ROOT, "deliverables", "fan.stl"))
    S = (1600, 1200)
    stills = {
        "iso_top": (orbit(-62, 38, 520), 1.9),
        "top": (orbit(-90, 90, 600), 2.45),
        "side": (orbit(-90, 4, 600), 2.3),
        "iso_underside": (orbit(-62, -38, 520), 1.9),
        "detail_blade_root": (orbit(-58, 22, 150, target=(40 * math.cos(math.radians(-58)), 40 * math.sin(math.radians(-58)), -16)), 1.7),
        "detail_blade_tip": (orbit(-20, 12, 120, target=(96 * math.cos(math.radians(-20)), 96 * math.sin(math.radians(-20)), -18)), 2.0),
        "detail_hub_top": (orbit(-70, 48, 150, target=(0, 0, -2)), 1.9),
        "detail_root_above": (orbit(-100, 55, 110, target=(42 * math.cos(math.radians(-75)), 42 * math.sin(math.radians(-75)), -14)), 1.7),
        "detail_root_below": (orbit(-50, -40, 110, target=(42 * math.cos(math.radians(-75)), 42 * math.sin(math.radians(-75)), -20)), 1.7),
        "detail_bottom_rim": (orbit(-62, -30, 150, target=(38 * math.cos(math.radians(-62)), 38 * math.sin(math.radians(-62)), -26)), 1.9),
    }
    for name, ((R, t), f) in stills.items():
        cv2.imwrite(os.path.join(OUT, name + ".png"), shade(mesh, R, t, f, S))
    if "turntable" in argv:
        os.makedirs(os.path.join(OUT, "turn"), exist_ok=True)
        n = 90
        for i in range(n):
            el = 30 + 14 * math.sin(2 * math.pi * i / n)
            R, t = orbit(-62 + 360.0 * i / n, el, 520)
            cv2.imwrite(os.path.join(OUT, "turn", f"{i:03d}.png"), shade(mesh, R, t, 1.9, (1280, 720)))


if __name__ == "__main__":
    main(sys.argv[1:])
