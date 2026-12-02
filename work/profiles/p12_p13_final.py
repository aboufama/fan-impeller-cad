"""Stage 3: assemble the convex-side edge U(s) of the sawn face, centre line, lower boundary; map to image; normalise;
overlay; JSON pieces saved to p12_trace.npz / p13_trace.npz (JSON is written by p12_p13_report.py)."""
import sys, numpy as np, cv2
sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p12_p13_lib import *
from scipy.interpolate import LSQUnivariateSpline, UnivariateSpline

CFG = {
 '12': dict(s_start=14.0, s_N=250.0, s_face0=100.0, s_thin1=132.0, s_cw1=178.0, t_px=8.0, cb_bias=0.0,
            # crease read from the smoothed min(B,G,R) profiles across the strip (end of the smooth cream plateau:
            # bright crease line or first saw mark below it); (s, off) in straightened coordinates, sigma ~1.5 px
            anchors=[(180,-5.7),(186,-5.5),(192,-5.0),(198,-3.0),(204,-2.8),(210,-2.0),(216,-1.5),(222,2.5),(228,3.7),(234,2.5),(240,3.5),(246,5.0)]),
 '13': dict(s_start=14.0, s_N=256.0, s_face0=131.0, s_thin1=176.0, s_cw1=214.0, t_px=8.5, cb_bias=2.0,
            anchors=[(214,-10.3),(220,-9.5),(226,-7.5),(232,-6.5),(238,-4.5),(244,-4.6),(250,-2.8)]),
}

def robust_spline(x, y, w, knots, n_iter=6, c=1.5):
    ww = w.copy()
    for _ in range(n_iter):
        sp = LSQUnivariateSpline(x, y, knots, w=ww, k=3)
        r = (y - sp(x)) * w
        sc = 1.4826*np.median(np.abs(r)) + 1e-6
        u = np.abs(r)/(c*sc)
        ww = w*np.where(u <= 1, 1.0, 1.0/u)
    return sp, r

for ph in ['12','13']:
    cfg = CFG[ph]
    d = np.load(OUT+f'p{ph}_straight1.npz'); e1 = np.load(OUT+f'p{ph}_edges1.npz'); e2 = np.load(OUT+f'p{ph}_edges2.npz')
    xy, nrm, s, off, S = d['xy'], d['n'], d['s'], d['off'], d['S']
    T, Bs, Cw, Cb, kind = e1['T'], e1['Bs'], e2['Cw'], e2['Cb'], e2['kind']
    xs, ys, ws, src = [], [], [], []
    slope = None
    # face-width model in the thin-face zone: w = slope*(s - s_face0), slope from Cw-T at s_thin1..s_thin1+30
    m = (s >= cfg['s_thin1']) & (s <= cfg['s_thin1']+30) & (kind == 1) & np.isfinite(Cw)
    slope = np.median((Cw[m]-T[m])/(s[m]-cfg['s_face0']))
    for i in range(len(s)):
        si = s[i]
        if si < cfg['s_start'] or si > cfg['s_N'] or not np.isfinite(T[i]): continue
        if si < cfg['s_face0']:
            xs.append(si); ys.append(T[i]); ws.append(1/0.5); src.append(0)
        elif si < cfg['s_thin1']:
            xs.append(si); ys.append(T[i] + slope*(si-cfg['s_face0'])); ws.append(1/0.8); src.append(1)
        elif si < cfg['s_cw1']:
            if kind[i] == 1 and np.isfinite(Cw[i]) and 1.5 < Cw[i]-T[i] < 12:
                xs.append(si); ys.append(Cw[i]); ws.append(1/0.8); src.append(2)
        else:
            if np.isfinite(Cb[i]) and abs(Cb[i]) < 1e3 and Cb[i]-T[i] > 4 and Cb[i] < Bs[i]+3:
                xs.append(si); ys.append(Cb[i]-cfg['cb_bias']); ws.append(1/2.5); src.append(3)
    # anchors: replicate as dense pseudo-observations by linear interpolation between anchors (weight sigma 1.5 px over 4 samples/px)
    an = np.array(cfg['anchors'], float)
    sa = np.arange(an[0,0], an[-1,0]+1e-9, 0.25)
    xs += list(sa); ys += list(np.interp(sa, an[:,0], an[:,1])); ws += [1/1.5]*len(sa); src += [4]*len(sa)
    xs, ys, ws, src = map(np.array, (xs, ys, ws, src))
    o = np.argsort(xs, kind='stable'); xs, ys, ws, src = xs[o], ys[o], ws[o], src[o]
    knots = np.arange(cfg['s_start']+30, cfg['s_N']-20, 30.0)
    sp, r = robust_spline(xs, ys, ws, knots)
    sg = np.arange(cfg['s_start'], cfg['s_N']+1e-9, 0.25)
    U = sp(sg)
    resid = ys - sp(xs)
    print(ph, 'face-width slope px/px', round(float(slope),4), 'n obs', len(xs), 'rms resid by source:',
          {int(k): round(float(np.sqrt(np.mean(resid[src==k]**2))),2) for k in np.unique(src)})
    t = cfg['t_px']
    Cc = U + t/2; Lo = U + t
    # map to image
    def to_img(sv, ov):
        x = np.interp(sv, s, xy[:,0]) + ov*np.interp(sv, s, nrm[:,0])
        y = np.interp(sv, s, xy[:,1]) + ov*np.interp(sv, s, nrm[:,1])
        return np.stack([x, y], 1)
    Uim, Cim, Lim = to_img(sg, U), to_img(sg, Cc), to_img(sg, Lo)
    Tim = to_img(s[np.isfinite(T)], T[np.isfinite(T)]); Bim = to_img(s[np.isfinite(Bs)], Bs[np.isfinite(Bs)])
    np.savez(OUT+f'p{ph}_trace.npz', sg=sg, U=U, C=Cc, L=Lo, Uim=Uim, Cim=Cim, Lim=Lim, Tim=Tim, Bim=Bim,
             T=T, Bs=Bs, s=s, obs_s=xs, obs_off=ys, obs_src=src, slope=slope, t_px=t)
    # quick check print
    k = np.arange(0, len(sg), 80)
    np.set_printoptions(precision=1, suppress=True, linewidth=200)
    print(' s', sg[k]); print(' U', U[k])
