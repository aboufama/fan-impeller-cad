import numpy as np, sys, time, pickle
from fitlib3 import *
from polar import dimple_fan, hand_az
t0 = time.time()
# start from the circles-only solution of fit1 (z_f=-1.49, z_bt=+2.56)
P0 = Problem(load_obs()); x0 = np.load('x_free.npy'); g0, cams0 = P0.unpack(x0)
ph = {}
for p in cams0:
    r, az = dimple_fan(cams0[p], g0, p); hr, ha = hand_az(cams0[p], p); d = (az - ha + 180) % 360 - 180; ph[p] = az[np.argmin(np.abs(d))]
phc = {p: np.radians(ph[p] - ph['01']) for p in ph}
cams = {p: Cam(cams0[p].f, cams0[p].R @ rz(phc[p]), cams0[p].t, PH[p]['size']) for p in cams0}
Pq = Problem2(load_obs2(use_own=False)); X0 = Pq.init_points(g0, cams)
for tag, kw in [('fit1start_nopts', dict(w_points=1e-3)), ('fit1start_pts', dict(w_points=1.0))]:
    R = run('free', start=dict(g=g0, cams=cams, X=X0, phc=phc), n_outer=4, **kw)
    g = R['g']; gg, cc, X, rep, prep = R['P'].report(R['x'])
    perr = np.sqrt(np.mean([e ** 2 for v in prep.values() for ee in v['err_px'].values() for e in ee]))
    print('%-16s cost %7.1f | ' % (tag, R['cost']) + ' '.join('%s=%.2f' % (k, g[k]) for k in G_NAMES) + ' | f/H ' + ' '.join('%.3f' % (cc[p].f / PH[p]['size'][1]) for p in cc) + ' | pt rms %.2f' % perr)
print(time.time() - t0)
