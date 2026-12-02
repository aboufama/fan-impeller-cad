"""Stage 1: boundaries in straightened coordinates (top silhouette T, bottom silhouette Bsil, crease C)."""
import sys, numpy as np, cv2
sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p12_p13_lib import *
from scipy.ndimage import gaussian_filter, label

def subpix_cross(prof, off, level, i0, direction):
    """first index from i0 moving in `direction` where prof crosses `level` downward (prof>=level -> <level); returns off position"""
    i = i0
    n = len(prof)
    while 0 <= i+direction < n and prof[i+direction] >= level:
        i += direction
    j = i + direction
    if j < 0 or j >= n: return np.nan
    a, b = prof[i], prof[j]
    f = (a-level)/(a-b) if a != b else 0.5
    return off[i] + f*(off[j]-off[i])

def dp_path(cost, max_step=2, lam=0.5):
    """minimise sum cost[i, j_i] + lam*|j_i - j_{i-1}| ; cost shape (n_s, n_off)"""
    n, m = cost.shape
    acc = cost.copy(); back = np.zeros((n, m), np.int32)
    steps = np.arange(-max_step, max_step+1)
    for i in range(1, n):
        best = np.full(m, np.inf); arg = np.zeros(m, np.int32)
        for st in steps:
            sh = np.full(m, np.inf)
            if st >= 0: sh[st:] = acc[i-1, :m-st] if st > 0 else acc[i-1]
            else: sh[:st] = acc[i-1, -st:]
            sh = sh + lam*abs(st)
            upd = sh < best
            best[upd] = sh[upd]; arg[upd] = (np.arange(m) - st)[upd]
        acc[i] = cost[i] + best; back[i] = arg
    j = np.zeros(n, np.int32); j[-1] = np.argmin(acc[-1])
    for i in range(n-1, 0, -1): j[i-1] = back[i, j[i]]
    return j

RES = {}
for ph in ['12','13']:
    d = np.load(OUT+f'p{ph}_straight1.npz')
    S, off, s = d['S'], d['off'], d['s']
    W = whiteness(S); L = lab(S); b = L[...,2]-128
    Ws = gaussian_filter(W, (2, 1))       # 0.5 px along, 0.25 px across
    ns, no = W.shape
    # --- body mask: connected component of W>170 containing most pixels
    lab_, n = label(Ws > 165)
    sizes = np.bincount(lab_.ravel()); sizes[0] = 0
    body = lab_ == sizes.argmax()
    cols = body.any(1)
    i_first, i_last = np.where(cols)[0][[0, -1]]
    T = np.full(ns, np.nan); Bs = np.full(ns, np.nan)
    for i in range(i_first, i_last+1):
        jj = np.where(body[i])[0]
        if len(jj) < 4: continue
        jt, jb = jj[0], jj[-1]
        p = Ws[i]
        # top: inside level = median of 1..3 px inside ; outside = median 2..5 px outside
        ins = np.median(p[jt+4:jt+13]); out = np.median(p[max(jt-20,0):max(jt-8,1)])
        T[i] = subpix_cross(p, off, 0.5*(ins+out), jt+6, -1)
        ins = np.median(p[max(jb-12,0):jb-3]); out = np.median(p[jb+8:jb+20]) if jb+20 < no else p[-1]
        Bs[i] = subpix_cross(p, off, 0.5*(ins+out), max(jb-5,0), +1)
    # --- crease by DP on gradient of b* (cream above -> white below: b decreasing with off)
    bs = gaussian_filter(b, (8, 2))       # 2 px along, 0.5 px across
    g = -(np.roll(bs, -2, 1) - np.roll(bs, 2, 1))  # positive where b drops going down
    Wg = gaussian_filter(W, (6, 1.5))
    gw = (np.roll(Wg, -2, 1) - np.roll(Wg, 2, 1))  # positive where W rises going down
    offg = np.broadcast_to(off, W.shape)
    valid = (offg > T[:, None] + 0.75) & (offg < Bs[:, None] - 1.5) & body
    cost = -(g*6.0 + 0.0*gw)
    cost[~valid] = 50.0
    idx = np.arange(i_first, i_last+1)
    j = dp_path(cost[idx], max_step=1, lam=0.6)
    C = np.full(ns, np.nan); C[idx] = off[j]
    gC = np.full(ns, np.nan); gC[idx] = g[idx, j]
    np.savez(OUT+f'p{ph}_edges1.npz', s=s, off=off, T=T, Bs=Bs, C=C, gC=gC, i_first=i_first, i_last=i_last)
    RES[ph] = (T, Bs, C, gC)
    # --- diagnostic overlay (6x)
    z = 6
    vis = np.clip(S, 0, 255).astype(np.uint8).transpose(1, 0, 2)
    j0 = int((32-28)/0.25); j1 = int((32+28)/0.25)
    vis = cv2.resize(vis[j0:j1], None, fx=z*0.25, fy=z*0.25, interpolation=cv2.INTER_CUBIC)
    def draw(arr, col):
        pts = [(int(round(s[i]*z)), int(round((arr[i]+28)*z))) for i in range(ns) if np.isfinite(arr[i])]
        for p in pts[::2]: cv2.circle(vis, p, 0, col, -1)
    draw(T, (0, 0, 255)); draw(Bs, (255, 0, 0)); draw(C, (0, 200, 0))
    for sv in range(0, int(s[-1]), 10):
        x = int(sv*z); cv2.line(vis, (x, 0), (x, 6 if sv % 50 else 14), (0, 255, 255), 1)
        if sv % 50 == 0: cv2.putText(vis, str(sv), (x+2, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    half = vis.shape[1]//2
    cv2.imwrite(OUT+f'p{ph}_edges1_L.png', vis[:, :half+60]); cv2.imwrite(OUT+f'p{ph}_edges1_R.png', vis[:, half-60:])
    np.set_printoptions(precision=1, suppress=True, linewidth=220)
    k = np.arange(i_first, i_last+1, 40)
    print(ph, 's range', s[i_first], s[i_last])
    print(' s  ', s[k]); print(' T  ', T[k]); print(' C  ', C[k]); print(' gC ', gC[k]); print(' Bs ', Bs[k])
