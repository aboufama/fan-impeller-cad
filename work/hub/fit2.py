import numpy as np, sys, time, pickle
from fitlib2 import *
t0 = time.time()
# stage 0: base circles-only solution as the start (scene points)
P0 = Problem(load_obs()); x0 = np.load('x_free.npy'); g0, cams0 = P0.unpack(x0)
# phases from dimples: photo 01 = 0, others aligned (az01 - azp)
from polar import dimple_fan, hand_az
ph = {}
for p in cams0:
    r, az = dimple_fan(cams0[p], g0, p); hr, ha = hand_az(cams0[p], p); d = (az - ha + 180) % 360 - 180; ph[p] = az[np.argmin(np.abs(d))]
phases = {p: np.radians(ph[p] - ph['01']) for p in ph}
xb = x0
for it in range(3):
    gb, cb = Problem.unpack(P0, xb[:P0.nb()] if hasattr(P0, 'nb') else xb) if it == 0 else (g, {p: Cam(cams[p].f, cams[p].R @ rz(-phc[p]), cams[p].t, PH[p]['size']) for p in cams})
    obs = load_obs2(cb, gb)
    P = Problem2(obs)
    x = P.x0(xcirc=xb[:P.nb()], phases=phases if it == 0 else phc)
    r = P.solve(x)
    g, cams, X = P.unpack2(r.x)
    phc = {P.photos[0]: P.phase0[P.photos[0]]}; 
    for i, p in enumerate(P.photos[1:]): phc[p] = r.x[P.nb() + i]
    xb = r.x
    print('iter', it, 'cost %.1f nfev %d time %.0fs' % (r.cost, r.nfev, time.time() - t0))
print_report(P, r.x, 'free f, v2')
pickle.dump(dict(x=r.x, phc=phc), open('x2_free.pkl', 'wb'))
