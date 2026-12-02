#!/usr/bin/env python3
"""Procedural fan-like meshes (cup hub + cambered, twisted elliptical plates).

Used by selftest.py (synthetic ground truth) and make_baseline.py (crude placeholder model).
All geometry in the fan frame, mm: +Z out of the closed hub face, origin on the axis in the plane
of the flat top face.  Seen from +Z the blades descend clockwise (counter-clockwise edge is high).
"""
import math

import numpy as np


def _grid_tris(P):
    """Triangles of a (n, m, 3) grid of points."""
    a, b, c, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
    return np.concatenate([np.stack([a, b, c], -2).reshape(-1, 3, 3), np.stack([a, c, d], -2).reshape(-1, 3, 3)])


def revolve(profile, nseg=96):
    """Surface of revolution of an (r, z) polyline about Z -> (N,3,3) triangles."""
    profile = np.asarray(profile, float)
    th = np.linspace(0, 2 * math.pi, nseg + 1)
    P = np.stack([profile[:, None, 0] * np.cos(th)[None, :], profile[:, None, 0] * np.sin(th)[None, :],
                  np.repeat(profile[:, None, 1], nseg + 1, axis=1)], -1)
    t = _grid_tris(P)
    ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    return t[ar > 1e-9]


def hub_cup(R=39.4, height=25.75, wall=2.0, top=2.0, fillet=3.0, recess_r=None, recess_depth=0.0,
            boss_r=None, boss_top=0.0, bore_r=0.0, nseg=96):
    """Closed-top cup: outer wall radius R from z=0 down to z=-height, open at the bottom."""
    prof = []
    r0 = max(bore_r, 0.0)
    if boss_r and recess_r:
        prof += [(r0, boss_top), (boss_r, boss_top), (boss_r + 1.0, -recess_depth), (recess_r, -recess_depth),
                 (recess_r, 0.0)]
    elif recess_r:
        prof += [(r0, -recess_depth), (recess_r, -recess_depth), (recess_r, 0.0)]
    else:
        prof += [(r0, 0.0)]
    n = 8
    for i in range(n + 1):  # rounded shoulder
        a = math.pi / 2 * i / n
        prof.append((R - fillet + fillet * math.sin(a), -fillet + fillet * math.cos(a)))
    prof += [(R, -height), (R - wall, -height), (R - wall, -top - (recess_depth if recess_r else 0.0) - 0.0),
             (r0, -top - (recess_depth if recess_r else 0.0))]
    return revolve(prof, nseg)


def blade_plate(R_root=38.0, R_tip=106.0, half_width=30.0, pitch_deg=25.0, twist_deg=0.0, camber=6.0,
                thickness=1.5, z_mid=-13.0, theta0=0.0, nr=40, nc=24, sweep_deg=0.0):
    """One cambered elliptical plate attached to the hub at R_root.

    Local coordinates: r (radius) and s (tangential arc length, + = counter-clockwise seen from +Z).
    Outline: ellipse ((r-rc)/ar)^2 + (s/half_width)^2 = 1 cut at R_root.  Height:
    z = z_mid + s*tan(pitch(r)) + camber*(1-c^2), pitch(r) = pitch_deg + twist_deg*(r-R_root)/(R_tip-R_root).
    """
    ar = (R_tip - (R_root - 0.25 * (R_tip - R_root))) / 2.0
    rc = R_tip - ar
    # sample r with cosine clustering toward the tip so that the rounded tip is smooth
    t = np.linspace(0, 1, nr)
    r = R_root + (R_tip - R_root) * np.sin(t * math.pi / 2)
    c = np.linspace(-1, 1, nc)
    b = half_width * np.sqrt(np.clip(1 - ((r - rc) / ar) ** 2, 0, 1))
    S = b[:, None] * c[None, :]
    Rr = np.repeat(r[:, None], nc, axis=1)
    pitch = np.radians(pitch_deg + twist_deg * (Rr - R_root) / (R_tip - R_root))
    th = theta0 + np.radians(sweep_deg) * (Rr - R_root) / (R_tip - R_root) + S / Rr
    zc = z_mid + S * np.tan(pitch) + camber * (1 - c[None, :] ** 2)
    top = np.stack([Rr * np.cos(th), Rr * np.sin(th), zc + thickness / 2], -1)
    bot = np.stack([Rr * np.cos(th), Rr * np.sin(th), zc - thickness / 2], -1)
    tris = [_grid_tris(top), _grid_tris(bot)]
    # rim strips joining top and bottom along the four borders
    for a, bb in ((top[0], bot[0]), (top[-1], bot[-1]), (top[:, 0], bot[:, 0]), (top[:, -1], bot[:, -1])):
        tris.append(_grid_tris(np.stack([a, bb], 0)))
    t_ = np.concatenate(tris)
    ar_ = np.linalg.norm(np.cross(t_[:, 1] - t_[:, 0], t_[:, 2] - t_[:, 0]), axis=1)
    return t_[ar_ > 1e-9]


def write_stl(path, tris):
    """Binary STL writer (triangles (N,3,3) in mm)."""
    import os
    tris = np.asarray(tris, np.float32).reshape(-1, 3, 3)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    n = n / np.where(ln < 1e-20, 1, ln)
    rec = np.zeros(len(tris), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tris
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "wb") as fh:
        fh.write(b"fanview synthetic".ljust(80, b" "))
        fh.write(np.uint32(len(tris)).tobytes())
        fh.write(rec.tobytes())
    os.replace(tmp, path)


def synthetic_parts(seed=0, detail=1.0):
    """A fan-like test model that is deliberately NOT the baseline (different numbers)."""
    rng = np.random.default_rng(seed)
    R = 38.0 + 3 * rng.random()
    hub = hub_cup(R=R, height=24 + 4 * rng.random(), recess_r=0.66 * R, recess_depth=2.5, boss_r=0.3 * R,
                  boss_top=1.5, bore_r=3.0, nseg=int(96 * detail))
    blade = blade_plate(R_root=R - 1.0, R_tip=100 + 10 * rng.random(), half_width=27 + 6 * rng.random(),
                        pitch_deg=30 + 6 * rng.random(), twist_deg=-12.0, camber=5 + 3 * rng.random(),
                        z_mid=-13.0, nr=int(40 * detail), nc=int(24 * detail), sweep_deg=8.0)
    feats = {"circles": [{"name": "recess_top_edge", "r": 0.66 * R, "z": 0.0},
                         {"name": "recess_floor_edge", "r": 0.66 * R, "z": -2.5},
                         {"name": "boss_top_edge", "r": 0.3 * R, "z": 1.5}]}
    return hub, blade, feats
