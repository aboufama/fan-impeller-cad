import numpy as np, json, sys, time
from fitlib import *
obs = load_obs()
t0=time.time()
P = Problem(obs)
x0 = P.x0()
print('initial cost', 0.5*np.sum(P.resid(x0)**2), 'n resid', len(P.resid(x0)))
r = P.solve(verbose=1)
print('time', time.time()-t0, r.cost, r.status, r.message)
g, cams, rep = P.report(r.x)
print({k: round(float(v), 3) for k, v in g.items()})
for p in cams:
    c = cams[p]; print(p, 'f=%.1f (%.3f H)' % (c.f, c.f / PH[p]['size'][1]), 't=', np.round(c.t, 2), 'ez=', np.round(c.R[:, 2], 4))
    for n, v in rep[p].items(): print('    %-62s n=%4d rms=%.2f mean=%+.2f' % (n, v['n'], v['rms'], v['mean']))
np.save('x_free.npy', r.x)
