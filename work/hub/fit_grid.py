import numpy as np, sys, time, pickle
from fitlib3 import *
t0 = time.time()
sol = {}
base = pickle.load(open('sol_free.pkl', 'rb'))
def summ(tag, R):
    g = R['g']; P = R['P']; gg, cams, X, rep, prep = P.report(R['x'])
    rm = {p: {n: (round(v['rms'], 2), round(v['mean'], 2)) for n, v in rep[p].items()} for p in rep}
    perr = np.sqrt(np.mean([e ** 2 for v in prep.values() for ee in v['err_px'].values() for e in ee]))
    print('%-14s cost %7.1f | ' % (tag, R['cost']) + ' '.join('%s=%.2f' % (k, g[k]) for k in G_NAMES) + ' | f/H ' + ' '.join('%.3f' % (cams[p].f / PH[p]['size'][1]) for p in cams) + ' | pt rms %.2f' % perr)
    return dict(g={k: float(v) for k, v in g.items()}, cams={p: dict(f=float(cams[p].f), R=cams[p].R.tolist(), t=cams[p].t.tolist()) for p in cams}, X=np.asarray(X).tolist(),
                phc={p: float(v) for p, v in R['phc'].items()}, cost=float(R['cost']), rep=rep, prep=prep)
for tag, kw in [('free', dict(f_mode='free')), ('f0.8H', dict(f_mode=0.8)), ('f1.0H', dict(f_mode=1.0)), ('f1.3H', dict(f_mode=1.3)),
                ('free_gneg', dict(f_mode='free', rf_mode='gneg')), ('free_min', dict(f_mode='free', rf_mode='min')),
                ('free_nopts', dict(f_mode='free', w_points=1e-3)), ('free_ptsx3', dict(f_mode='free', w_points=3.0))]:
    R = run(start=dict(g=base['g'], cams=base['cams'], X=base['X'], phc=base['phc']), n_outer=3, **kw)
    sol[tag] = summ(tag, R)
    if tag in ('free', 'f0.8H', 'f1.0H', 'f1.3H'): pickle.dump({k: R[k] for k in ('x', 'g', 'cams', 'X', 'phc', 'cost')}, open(f'sol_{tag}.pkl', 'wb'))
pickle.dump(sol, open('grid1.pkl', 'wb'))
print('time', time.time() - t0)
