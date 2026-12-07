#!/usr/bin/env python3
"""Tapered tubes (brush-stroke look) from work/strokes.npz and the impeller from deliverables/fan.stl, packed as
binary buffers for web/vortex.html.  Colour follows the distance from the axis: orange/tan and slate in the core,
blue in the jet, cyan/teal for the outer air."""
import os, sys, json
import numpy as np
from scipy.interpolate import splprep, splev

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "deliverables")); sys.path.insert(0, os.path.join(ROOT, "harness")); sys.path.insert(0, os.path.join(ROOT, "model"))
rng = np.random.default_rng(11)

PAL = {
    "orange": ["#e9a055", "#f1b46f", "#dc9248", "#eaa865", "#f4bf84", "#d28c50"],
    "brown": ["#a87c63", "#9c7a6c", "#b98a6a"],
    "slate": ["#8b8fa9", "#7c84a4", "#9a95a8", "#6f7896", "#a49ca6"],
    "blue": ["#2e6fd8", "#3a83e3", "#2459c2", "#4a8fe6", "#1f4fae", "#3f7dd8", "#5b9be7", "#2a64cc"],
    "cyan": ["#3cc0d6", "#2fb3c9", "#55cfe0", "#2aa2b6", "#4bbfd0", "#66d4e2", "#22a0b8", "#35b9c4"],
}


def hexrgb(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def pick_colour(rbar):
    u = rng.random()
    if rbar < 24: fam = "orange" if u < 0.66 else ("slate" if u < 0.88 else "brown")
    elif rbar < 40: fam = "slate" if u < 0.30 else ("blue" if u < 0.62 else ("orange" if u < 0.9 else "brown"))
    elif rbar < 92: fam = "blue" if u < 0.80 else ("cyan" if u < 0.93 else "slate")
    else: fam = "cyan" if u < 0.86 else "blue"
    return fam, hexrgb(PAL[fam][rng.integers(len(PAL[fam]))])


def resample(P, step):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    keep = np.r_[True, np.diff(d) > 1e-6]; P, d = P[keep], d[keep]
    n = max(int(d[-1] / step), 8)
    k = min(3, len(P) - 1)
    tck, _ = splprep(P.T, u=d / d[-1], s=len(P) * 0.15 ** 2, k=k)
    return np.array(splev(np.linspace(0, 1, n), tck)).T


def tube(P, rmax, flat, seg, bias):
    n = len(P)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    # frame: a = the axial direction (z) made normal to the tangent, b = T x a (parallel-transport fallback)
    z = np.array([0, 0, 1.0]); A = np.zeros_like(P)
    a = z - T[0] * (T[0] @ z)
    if np.linalg.norm(a) < 1e-3: a = np.cross(T[0], [1, 0, 0])
    a /= np.linalg.norm(a)
    for i in range(n):
        ai = z - T[i] * (T[i] @ z)
        if np.linalg.norm(ai) < 0.2:                # tangent nearly axial: transport the previous frame
            ai = a - T[i] * (T[i] @ a)
        ai /= np.linalg.norm(ai)
        if ai @ a < 0: ai = -ai
        A[i] = a = ai
    B = np.cross(T, A)
    u = np.linspace(0, 1, n) ** bias
    prof = np.sin(np.pi * u) ** 0.62
    prof = np.maximum(prof, 0.012)
    ra, rb = rmax * prof, rmax * prof * flat           # a: across (axial), b: the flat side
    ph = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    c, s = np.cos(ph), np.sin(ph)
    V = P[:, None, :] + ra[:, None, None] * c[None, :, None] * A[:, None, :] + rb[:, None, None] * s[None, :, None] * B[:, None, :]
    Nn = (c[None, :, None] / ra[:, None, None]) * A[:, None, :] + (s[None, :, None] / rb[:, None, None]) * B[:, None, :]
    Nn /= np.linalg.norm(Nn, axis=2, keepdims=True)
    i = np.arange(n - 1)[:, None]; j = np.arange(seg)[None, :]; j1 = (j + 1) % seg
    q0, q1, q2, q3 = i * seg + j, i * seg + j1, (i + 1) * seg + j1, (i + 1) * seg + j
    F = np.concatenate([np.stack([q0, q1, q2], -1).reshape(-1, 3), np.stack([q0, q2, q3], -1).reshape(-1, 3)])
    return V.reshape(-1, 3), Nn.reshape(-1, 3), F


CAM_AZ = np.radians(float(os.environ.get("CAM_AZ", -38)))
CAMDIR = np.array([np.cos(CAM_AZ), np.sin(CAM_AZ)])


def open_front(P, keep_front):
    """Split a stroke where it passes in front of the impeller as seen by the camera, so the wheel stays in view.
    Returns the pieces that remain (each is tapered on its own)."""
    r = np.hypot(P[:, 0], P[:, 1])
    facing = (P[:, :2] @ CAMDIR) / np.maximum(r, 1e-9)
    hide = (facing > np.cos(np.radians(50))) & (P[:, 2] > -22) & (P[:, 2] < 125) & (r > 48)
    if keep_front:
        hide[:] = False
    pieces, cur = [], []
    for k in range(len(P)):
        if hide[k]:
            if len(cur) > 1: pieces.append(np.array(cur))
            cur = []
        else:
            cur.append(P[k])
    if len(cur) > 1: pieces.append(np.array(cur))
    return [q for q in pieces if np.linalg.norm(np.diff(q, axis=0), axis=1).sum() > 45]


S = np.load(os.path.join(HERE, "work", "strokes.npz"))
pos, nor, col, idx = [], [], [], []
base = 0; fams = {}
for i in range(int(S["n"])):
    P = S[f"s{i}"]
    rbar = float(np.mean(np.hypot(P[:, 0], P[:, 1])))
    fam, rgb = pick_colour(rbar)
    fams[fam] = fams.get(fam, 0) + 1
    u = rng.random()
    if fam in ("orange", "brown"):
        rmax, flat = (rng.uniform(1.4, 2.2), rng.uniform(0.3, 0.5)) if u > 0.88 else (rng.uniform(0.45, 1.15), rng.uniform(0.7, 1.0))
    elif u < 0.52: rmax, flat = rng.uniform(0.45, 1.0), 1.0
    elif u < 0.87: rmax, flat = rng.uniform(1.0, 2.1), rng.uniform(0.6, 1.0)
    else: rmax, flat = rng.uniform(2.2, 3.4), rng.uniform(0.28, 0.45)    # wide flat ribbons
    for piece in open_front(P, keep_front=(rmax < 1.0 and rng.random() < 0.3)):
        Q = resample(piece, 1.6)
        seg = 14 if rmax > 1.5 else 10
        V, N, F = tube(Q, rmax, flat, seg, bias=rng.uniform(0.75, 1.35))
        pos.append(V); nor.append(N); col.append(np.tile(rgb, (len(V), 1))); idx.append(F + base); base += len(V)
pos = np.concatenate(pos).astype(np.float32); nor = np.concatenate(nor).astype(np.float32)
col = np.concatenate(col).astype(np.float32); idx = np.concatenate(idx).astype(np.uint32)
W = os.path.join(HERE, "web")
pos.tofile(os.path.join(W, "s_pos.bin")); nor.tofile(os.path.join(W, "s_nor.bin")); col.tofile(os.path.join(W, "s_col.bin")); idx.tofile(os.path.join(W, "s_idx.bin"))

import render_cad as rc
mesh, cn = rc.load_mesh(os.path.join(ROOT, "deliverables", "fan.stl"))
fp = mesh.v[mesh.f].reshape(-1, 3).astype(np.float32); fn = cn.reshape(-1, 3).astype(np.float32)
fp.tofile(os.path.join(W, "f_pos.bin")); fn.tofile(os.path.join(W, "f_nor.bin"))
json.dump({"stroke_vertices": int(len(pos)), "stroke_triangles": int(len(idx)), "fan_vertices": int(len(fp)), "families": fams},
          open(os.path.join(W, "meta.json"), "w"))
print(json.load(open(os.path.join(W, "meta.json"))))
