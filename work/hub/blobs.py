"""Detect dark point-like features (ink strokes, specks, dimples) in the aligned polar unwraps; list for cross-photo matching."""
import numpy as np, cv2, sys, json
from fitlib import *
cv2.setNumThreads(1)
obs = load_obs(); P = Problem(obs); x = np.load(sys.argv[1] if len(sys.argv) > 1 else 'x_free.npy')
g, cams, rep = P.report(x)
Z = np.load('polar_full.npz'); phi0 = dict(zip(['01', '02', '05'], Z['phi0']))
dr, dphi = 0.05, 0.25
out = {}
for p in cams:
    pol = Z[f'pol_{p}']; L = cv2.cvtColor(pol, cv2.COLOR_BGR2GRAY).astype(np.float32)
    Lw = np.hstack([L[:, -200:], L, L[:, :200]])
    bg = cv2.medianBlur(np.clip(Lw, 0, 255).astype(np.uint8), 61).astype(np.float32)
    diff = (bg - Lw)[:, 200:-200]
    m = (diff > 22).astype(np.uint8)
    m[:int(4 / dr)] = 0   # skip bore region
    n, lab, st, cen = cv2.connectedComponentsWithStats(m, connectivity=8)
    bl = []
    for i in range(1, n):
        a = st[i, cv2.CC_STAT_AREA]
        if a < 25 or a > 6000: continue
        ys, xs = np.nonzero(lab == i)
        if xs.min() == 0 or xs.max() == m.shape[1] - 1: continue
        w = diff[ys, xs]; r = ys * dr; az = np.radians(xs * dphi + phi0[p])
        X = np.stack([r * np.cos(az), r * np.sin(az), np.zeros_like(r)], 1)
        uv = cams[p].proj(X); ww = w * np.maximum(r, 0.5)
        c = (uv * ww[:, None]).sum(0) / ww.sum()
        bl.append(dict(az=float((xs * dphi).mean()), r=float(r.mean()), area=int(a), peak=float(w.max()), u=float(c[0]), v=float(c[1]),
                       w_az=float((xs.max() - xs.min()) * dphi), w_r=float((ys.max() - ys.min()) * dr)))
    bl.sort(key=lambda b: (round(b['r'] / 3), b['az']))
    out[p] = bl
    print('=====', p, len(bl))
    for b in bl: print('  az %6.1f r %5.2f  size %4.1fdeg x %4.2f  area %5d peak %5.1f  uv (%.2f, %.2f)' % (b['az'], b['r'], b['w_az'], b['w_r'], b['area'], b['peak'], b['u'], b['v']))
json.dump(out, open('blobs.json', 'w'), indent=1)
