"""Stage 2: crease candidates (Cw: end of the smooth cream plateau in luminance; Cb: yellowness threshold)."""
import sys, numpy as np, cv2
sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p12_p13_lib import *
from scipy.ndimage import gaussian_filter
BTHR = {'12': 7.5, '13': 5.5}
for ph in ['12','13']:
    d = np.load(OUT+f'p{ph}_straight1.npz'); e = np.load(OUT+f'p{ph}_edges1.npz')
    S, off, s = d['S'], d['off'], d['s']; T, Bs = e['T'], e['Bs']
    W = whiteness(S); L = lab(S); b = L[...,2]-128
    p = gaussian_filter(W, (4, 1)); q = gaussian_filter(b, (8, 2))
    ns = len(s); Cw = np.full(ns, np.nan); Cb = np.full(ns, np.nan); kind = np.zeros(ns, int)
    def idx(o): return int(round((o - off[0]) / 0.25))
    for i in range(ns):
        if not np.isfinite(T[i]) or not np.isfinite(Bs[i]) or Bs[i]-T[i] < 5: continue
        j0 = idx(T[i]+1.5); j1 = idx(T[i]+3.5); jend = idx(min(Bs[i]-1.0, T[i]+26))
        Wc = np.median(p[i, j0:j1+1]); Wtop = np.percentile(p[i, j0:jend+1], 95)
        if Wc >= 0.94*Wtop:        # plateau reached immediately: no face visible
            Cw[i] = T[i]; kind[i] = 0
        else:
            # search for end of cream plateau
            for j in range(j1, jend):
                v = p[i, j]
                if v >= Wc + 12:
                    pk = p[i, j:min(j+16, jend+1)].max(); lev = 0.5*(Wc+pk)
                    jj = j
                    while jj < jend and p[i, jj] < lev: jj += 1
                    f = (lev - p[i, jj-1]) / max(p[i, jj]-p[i, jj-1], 1e-6)
                    Cw[i] = off[jj-1] + f*0.25; kind[i] = 1; break
                if v <= Wc - 10:
                    Cw[i] = off[j]; kind[i] = 2; break
        # yellowness crossing
        j0b = idx(T[i]+2.5)
        if q[i, j0b:idx(T[i]+5)].max() >= BTHR[ph] + 1.0:
            for j in range(j0b, jend):
                if q[i, j] < BTHR[ph]:
                    f = (q[i, j-1]-BTHR[ph]) / max(q[i, j-1]-q[i, j], 1e-6)
                    Cb[i] = off[j-1] + f*0.25; break
    np.savez(OUT+f'p{ph}_edges2.npz', s=s, Cw=Cw, Cb=Cb, kind=kind)
    z = 6
    vis = np.clip(S, 0, 255).astype(np.uint8).transpose(1, 0, 2)
    j0 = int((32-28)/0.25); j1 = int((32+28)/0.25)
    vis = cv2.resize(vis[j0:j1], None, fx=z*0.25, fy=z*0.25, interpolation=cv2.INTER_CUBIC)
    vis = np.vstack([vis, vis])   # top: clean, bottom: with marks
    H = vis.shape[0]//2
    def draw(arr, col, step=2):
        for i in range(0, ns, step):
            if np.isfinite(arr[i]): cv2.circle(vis, (int(round(s[i]*z)), H+int(round((arr[i]+28)*z))), 0, col, -1)
    draw(T, (0, 0, 255)); draw(Bs, (255, 0, 0)); draw(Cw, (0, 220, 0)); draw(Cb, (255, 0, 255))
    for sv in range(0, int(s[-1]), 10):
        x = int(sv*z); cv2.line(vis, (x, 0), (x, 6 if sv % 50 else 14), (0, 255, 255), 1)
        if sv % 50 == 0: cv2.putText(vis, str(sv), (x+2, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    half = vis.shape[1]//2
    cv2.imwrite(OUT+f'p{ph}_edges2_L.png', vis[:, :half+60]); cv2.imwrite(OUT+f'p{ph}_edges2_R.png', vis[:, half-60:])
    np.set_printoptions(precision=1, suppress=True, linewidth=220)
    k = np.arange(40, ns, 40)
    print(ph); print(' s  ', s[k]); print(' T  ', T[k]); print(' Cw ', Cw[k]); print(' Cb ', Cb[k]); print(' kind', kind[k]); print(' Bs ', Bs[k])
