"""Own sub-pixel edge tracing in a polar unwrap of the hub top plane (z=0), guided by the current model.
Used to replace doubtful point sets of photo 01 (and to cross-check 02/05)."""
import numpy as np, cv2
from scipy.ndimage import gaussian_filter1d
from fitlib import *
cv2.setNumThreads(1)
DR, DPHI = 0.025, 0.25
def polar_L(p, cam, r0, r1):
    im = cv2.imread(f'/home/user/fan-cad/photos/{p}.png')
    L = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    rr = np.arange(r0, r1, DR); ph = np.radians(np.arange(0, 360, DPHI))
    Rg, Pg = np.meshgrid(rr, ph, indexing='ij')
    X = np.stack([Rg * np.cos(Pg), Rg * np.sin(Pg), np.zeros_like(Rg)], -1).reshape(-1, 3)
    uv = cam.proj(X).astype(np.float32)
    return cv2.remap(L, uv[:, 0].reshape(Rg.shape), uv[:, 1].reshape(Rg.shape), cv2.INTER_CUBIC), rr
def model_curve(cam, r, z):
    """radius at which circle (r,z) appears in the z=0 unwrap, as function of unwrap azimuth (deg, 0.25 step)"""
    a = np.radians(np.arange(0, 360, 0.1))
    pts = cam.proj(np.stack([r * np.cos(a), r * np.sin(a), np.full_like(a, z)], 1))
    X = cam.backproj_plane(pts, 0.0)
    az = np.degrees(np.arctan2(X[:, 1], X[:, 0])) % 360; rad = np.hypot(X[:, 0], X[:, 1])
    o = np.argsort(az)
    return np.interp(np.arange(0, 360, DPHI), az[o], rad[o], period=360)
def trace(p, cam, r_model, z_model, mode, win=0.6, thr=4.0, step_deg=1.0, avg_deg=1.0, sig_r=0.12, az_ranges=None):
    """mode: 'min' (dark line), 'gpos' (brightness rises outward), 'gneg' (brightness falls outward), 'max' (bright ridge)
    returns pixel points (N,2), az (deg, cam frame), strength"""
    rc = model_curve(cam, r_model, z_model)
    r0, r1 = rc.min() - win - 1.0, rc.max() + win + 1.0
    Lp, rr = polar_L(p, cam, r0, r1)
    k = int(round(avg_deg / DPHI)); st = int(round(step_deg / DPHI))
    Ls = gaussian_filter1d(Lp, sig_r / DR, axis=0)
    G = gaussian_filter1d(Lp, sig_r / DR, axis=0, order=1) / DR          # dL/dr per unit
    out = []
    ncol = Lp.shape[1]
    for c in range(0, ncol, st):
        az = c * DPHI
        if az_ranges is not None and not any((az - a0) % 360 <= (a1 - a0) % 360 for a0, a1 in az_ranges): continue
        cols = [(c + j) % ncol for j in range(-(k // 2), k // 2 + 1)]
        prof = Ls[:, cols].mean(1); g = G[:, cols].mean(1)
        rp = rc[c]; i0 = int((rp - win - r0) / DR); i1 = int((rp + win - r0) / DR) + 1
        if mode in ('min', 'max'):
            seg = prof[i0:i1] if mode == 'min' else -prof[i0:i1]
            j = int(np.argmin(seg))
            if j == 0 or j == len(seg) - 1: continue
            i = i0 + j
            n3, n6 = int(0.25 / DR), int(0.7 / DR)
            side = min(np.max(seg[max(0, j - n6):max(1, j - n3)]) if j - n3 > 0 else -1e9, np.max(seg[j + n3:j + n6]) if j + n3 < len(seg) else -1e9)
            strength = side - seg[j]
            y0, y1, y2 = seg[j - 1], seg[j], seg[j + 1]; den = y0 - 2 * y1 + y2
            off = 0.5 * (y0 - y2) / den if abs(den) > 1e-9 else 0.0
        else:
            seg = g[i0:i1] if mode == 'gpos' else -g[i0:i1]
            j = int(np.argmax(seg))
            if j == 0 or j == len(seg) - 1: continue
            i = i0 + j; strength = seg[j]
            y0, y1, y2 = seg[j - 1], seg[j], seg[j + 1]; den = y0 - 2 * y1 + y2
            off = 0.5 * (y0 - y2) / den if abs(den) > 1e-9 else 0.0
        if strength < thr: continue
        r = rr[i] + off * DR
        out.append((az, r, strength))
    if not out: return np.zeros((0, 2)), np.zeros(0), np.zeros(0)
    out = np.array(out); a = np.radians(out[:, 0])
    pts = cam.proj(np.stack([out[:, 1] * np.cos(a), out[:, 1] * np.sin(a), np.zeros(len(a))], 1))
    return pts, out[:, 0], out[:, 2]
