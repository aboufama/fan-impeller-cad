#!/usr/bin/env python3
"""Geometry for the animation (web/flow.html): every air path from work/flow_paths.npz becomes one tube whose
cross-section is scaled in the vertex shader, so a tapered brush stroke travels along the path at the air's own speed
(path time = integration time of the streamline).  The clip loops: each stroke repeats a whole number of times."""
import os, sys, json
import numpy as np
from scipy.interpolate import splprep, splev

HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, "web")
rng = np.random.default_rng(11)
CLIP = float(os.environ.get("CLIP", 16.0))      # seconds of video
K = float(os.environ.get("KSPEED", 0.012))      # seconds of air travel per second of video (about 83x slow motion)
PAL = {
    "orange": ["#e9a055", "#f1b46f", "#dc9248", "#eaa865", "#f4bf84", "#d28c50"],
    "brown": ["#a87c63", "#9c7a6c", "#b98a6a"],
    "slate": ["#8b8fa9", "#7c84a4", "#9a95a8", "#6f7896", "#a49ca6"],
    "blue": ["#2e6fd8", "#3a83e3", "#2459c2", "#4a8fe6", "#1f4fae", "#3f7dd8", "#5b9be7", "#2a64cc"],
    "cyan": ["#3cc0d6", "#2fb3c9", "#55cfe0", "#2aa2b6", "#4bbfd0", "#66d4e2", "#22a0b8", "#35b9c4"],
}


def pick(rbar):
    u = rng.random()
    if rbar < 24: fam = "orange" if u < 0.66 else ("slate" if u < 0.88 else "brown")
    elif rbar < 40: fam = "slate" if u < 0.30 else ("blue" if u < 0.62 else ("orange" if u < 0.9 else "brown"))
    elif rbar < 92: fam = "blue" if u < 0.80 else ("cyan" if u < 0.93 else "slate")
    else: fam = "cyan" if u < 0.86 else "blue"
    h = PAL[fam][rng.integers(len(PAL[fam]))]
    return fam, [int(h[i:i + 2], 16) for i in (1, 3, 5)]


S = np.load(os.path.join(HERE, "work", "flow_paths.npz"))
cen, off, nor, sarr, par, ext, col, idx = [], [], [], [], [], [], [], []
base = 0; budget = CLIP * K; nrep = []
for i in range(int(S["n"])):
    P, T = S[f"p{i}"], S[f"t{i}"]
    fam, rgb = pick(float(S["rseed"][i]))
    u = rng.random()
    if fam in ("orange", "brown"):
        rmax, flat = (rng.uniform(1.4, 2.2), rng.uniform(0.3, 0.5)) if u > 0.88 else (rng.uniform(0.45, 1.15), rng.uniform(0.7, 1.0))
    elif u < 0.52: rmax, flat = rng.uniform(0.45, 1.0), 1.0
    elif u < 0.87: rmax, flat = rng.uniform(1.0, 2.1), rng.uniform(0.6, 1.0)
    else: rmax, flat = rng.uniform(2.2, 3.4), rng.uniform(0.28, 0.45)
    # window length (path time) ~ the stroke's number of turns about the axis
    th = np.unwrap(np.arctan2(P[:, 1], P[:, 0])); rate = abs(th[-1] - th[0]) / max(T[-1], 1e-6)
    Lw = float(S["turns"][i]) * 2 * np.pi / max(rate, 1e-6)
    Lw = float(np.clip(Lw, 0.004, min(0.55 * T[-1], 0.4 * budget)))
    # the path must fit in one period of the loop: crop long paths around their middle
    if T[-1] + Lw > budget * 0.98:
        h = (budget * 0.98 - Lw) / 2; tc = T[-1] / 2
        m = (T >= tc - h) & (T <= tc + h); P, T = P[m], T[m] - T[m][0]
        if len(P) < 5: continue
    n = max(1, int(budget // (T[-1] + Lw)))
    period = budget / n; nrep.append(n)
    # resample by arc length (2.2 mm), time interpolated
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    keep = np.r_[True, np.diff(d) > 1e-6]; P, T, d = P[keep], T[keep], d[keep]
    m_ = max(int(d[-1] / 2.2), 8)
    tck, _ = splprep(P.T, u=d / d[-1], s=len(P) * 0.15 ** 2, k=min(3, len(P) - 1))
    uu = np.linspace(0, 1, m_); Q = np.array(splev(uu, tck)).T; TQ = np.interp(uu * d[-1], d, T)
    Tg = np.gradient(Q, axis=0); Tg /= np.linalg.norm(Tg, axis=1)[:, None]
    z = np.array([0, 0, 1.0]); A = np.zeros_like(Q)
    a = z - Tg[0] * (Tg[0] @ z); a = a if np.linalg.norm(a) > 1e-3 else np.cross(Tg[0], [1, 0, 0]); a /= np.linalg.norm(a)
    for j in range(m_):
        aj = z - Tg[j] * (Tg[j] @ z)
        if np.linalg.norm(aj) < 0.2: aj = a - Tg[j] * (Tg[j] @ a)
        aj /= np.linalg.norm(aj)
        if aj @ a < 0: aj = -aj
        A[j] = a = aj
    B = np.cross(Tg, A)
    seg = 12 if rmax > 1.5 else 8
    ph = np.linspace(0, 2 * np.pi, seg, endpoint=False); c, s = np.cos(ph), np.sin(ph)
    O = c[None, :, None] * A[:, None, :] + flat * s[None, :, None] * B[:, None, :]
    N = c[None, :, None] * A[:, None, :] + (s[None, :, None] / flat) * B[:, None, :]; N /= np.linalg.norm(N, axis=2, keepdims=True)
    nv = m_ * seg
    cen.append(np.repeat(Q, seg, axis=0)); off.append(O.reshape(-1, 3)); nor.append(N.reshape(-1, 3))
    sarr.append(np.repeat(TQ, seg))
    keepf = 1.0 if (rmax < 1.0 and rng.random() < 0.3) else 0.0
    par.append(np.tile([rmax, period, rng.uniform(0, period), Lw], (nv, 1)))
    ext.append(np.tile([rng.uniform(0.75, 1.35), keepf], (nv, 1)))
    col.append(np.tile(rgb, (nv, 1)))
    jj = np.arange(m_ - 1)[:, None]; kk = np.arange(seg)[None, :]; k1 = (kk + 1) % seg
    q0, q1, q2, q3 = jj * seg + kk, jj * seg + k1, (jj + 1) * seg + k1, (jj + 1) * seg + kk
    idx.append(np.concatenate([np.stack([q0, q1, q2], -1).reshape(-1, 3), np.stack([q0, q2, q3], -1).reshape(-1, 3)]) + base)
    base += nv
arrs = {"c_pos": (np.concatenate(cen), np.float32), "c_off": (np.concatenate(off) * 32767, np.int16),
        "c_nor": (np.concatenate(nor) * 32767, np.int16), "c_s": (np.concatenate(sarr), np.float32),
        "c_par": (np.concatenate(par), np.float32), "c_ext": (np.concatenate(ext), np.float32),
        "c_col": (np.concatenate(col), np.uint8), "c_idx": (np.concatenate(idx), np.uint32)}
for k_, (v, t) in arrs.items():
    np.round(v).astype(t).tofile(os.path.join(W, k_ + ".bin")) if t in (np.int16,) else v.astype(t).tofile(os.path.join(W, k_ + ".bin"))
meta = {"clip_s": CLIP, "k": K, "vertices": int(base), "triangles": int(len(arrs["c_idx"][0])), "paths": len(nrep),
        "repeats_per_clip": np.bincount(nrep).tolist()}
json.dump(meta, open(os.path.join(W, "flow_meta.json"), "w")); print(meta)
