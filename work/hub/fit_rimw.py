import numpy as np, sys, time, pickle
from fitlib3 import *
import fitlib2
t0 = time.time()
base = pickle.load(open('sol_free.pkl', 'rb'))
def obs_rim(sig):
    def fn(cb, g):
        obs = load_obs2(cb, g)
        for p in obs:
            for f in obs[p]:
                if 'bottom_rim' in f['name'] and 'scar' not in f['name']:
                    f['w'] *= f['sigma'] / sig; f['sigma'] = sig
        return obs
    return fn
for tag, kw in [('rim0.5_free', dict(f_mode='free', obs_fn=obs_rim(0.5))), ('rim0.3_free', dict(f_mode='free', obs_fn=obs_rim(0.3))),
                ('rim0.5_f0.8', dict(f_mode=0.8, obs_fn=obs_rim(0.5))), ('rim0.5_f1.0', dict(f_mode=1.0, obs_fn=obs_rim(0.5))), ('rim0.5_f1.3', dict(f_mode=1.3, obs_fn=obs_rim(0.5)))]:
    R = run(start=dict(g=base['g'], cams=base['cams'], X=base['X'], phc=base['phc']), n_outer=3, **kw)
    g = R['g']; gg, cc, X, rep, prep = R['P'].report(R['x'])
    perr = np.sqrt(np.mean([e ** 2 for v in prep.values() for ee in v['err_px'].values() for e in ee]))
    print('%-14s cost %7.1f | ' % (tag, R['cost']) + ' '.join('%s=%.2f' % (k, g[k]) for k in G_NAMES) + ' | f/H ' + ' '.join('%.3f' % (cc[p].f / PH[p]['size'][1]) for p in cc) + ' | pt rms %.2f' % perr)
    for p in rep:
        print('     ', p, ' '.join('%s:%+.2f/%.2f' % (n[:22], v['mean'], v['rms']) for n, v in rep[p].items()))
    pickle.dump({k: R[k] for k in ('x', 'g', 'cams', 'X', 'phc', 'cost')}, open(f'sol_{tag}.pkl', 'wb'))
print(time.time() - t0)
