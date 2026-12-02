"""Fast joint solver: same model as fitlib2.Problem2 but with a block-structured finite-difference Jacobian."""
import numpy as np, time
from scipy.optimize import least_squares
import fitlib
from fitlib import *
from fitlib2 import *
# lighter hull sampling (2 deg, 8 fillet circles): polygon error < 0.03 px
fitlib._PHI = np.radians(np.arange(0, 360, 2.0)); fitlib._C, fitlib._S = np.cos(fitlib._PHI), np.sin(fitlib._PHI)

class Fast(Problem2):
    """x = [geom(gfree) | per photo: (logf) a b tx ty tz | phases of photos[1:] | points xyz]"""
    def layout(s):
        ng = len(s.gfree); nc = 5 if s.f_fixed else 6
        s.i_g = np.arange(ng); s.i_cam = {p: ng + i * nc + np.arange(nc) for i, p in enumerate(s.photos)}
        nb = ng + nc * len(s.photos)
        s.i_ph = {p: nb + i for i, p in enumerate(s.photos[1:])}
        s.i_pt = {n: nb + len(s.photos) - 1 + 3 * i + np.arange(3) for i, n in enumerate(s.pnames)}
        s.n = nb + len(s.photos) - 1 + 3 * len(s.pnames)
    def blocks(s, x, only_photo=None, only_point=None, edges=True, points=True):
        """returns dict key -> residual array ; keys ('e',photo) and ('p',name)"""
        g, cams, X = s.unpack2(x); out = {}
        if edges:
            for p in s.photos:
                if only_photo and p != only_photo: continue
                rr = [s.feat_resid(cams[p], f, g) * f['w'] for f in s.obs[p] if len(f['pts'])]
                out[('e', p)] = np.concatenate(rr)
        if points:
            for i, n in enumerate(s.pnames):
                if only_point and n != only_point: continue
                pt = s.points[n]; rr = []
                for p, uv in pt['uv'].items():
                    if only_photo and p != only_photo: rr.append(None); continue
                    rr.append((cams[p].proj(X[i:i + 1])[0] - np.array(uv)) / pt['sigma'] * s.w_points)
                out[('p', n)] = rr
        pri = s.extra.get('priors')
        if pri: out[('prior',)] = np.array([(g[n] - v) / sg for n, v, sg in pri])
        return out
    def assemble_index(s, x):
        b = s.blocks(x); s.idx = {}; k = 0
        for p in s.photos: m = len(b[('e', p)]); s.idx[('e', p)] = slice(k, k + m); k += m
        for n in s.pnames:
            for j, p in enumerate(s.points[n]['uv']): s.idx[('p', n, p)] = slice(k, k + 2); k += 2
        if ('prior',) in b: s.idx[('prior',)] = slice(k, k + len(b[('prior',)])); k += len(b[('prior',)])
        s.m = k
    def resid(s, x):
        b = s.blocks(x); r = np.zeros(s.m)
        for p in s.photos: r[s.idx[('e', p)]] = b[('e', p)]
        for n in s.pnames:
            for j, p in enumerate(s.points[n]['uv']): r[s.idx[('p', n, p)]] = b[('p', n)][j]
        if ('prior',) in b: r[s.idx[('prior',)]] = b[('prior',)]
        return r
    def jac(s, x):
        J = np.zeros((s.m, s.n)); b0 = s.blocks(x)
        def h(i): return 1e-6 * max(1.0, abs(x[i]))
        for i in s.i_g:                                  # geometry: all edge blocks (+ priors); points unaffected
            xp = x.copy(); xp[i] += h(i); b = s.blocks(xp, points=False)
            for p in s.photos: J[s.idx[('e', p)], i] = (b[('e', p)] - b0[('e', p)]) / h(i)
            if ('prior',) in b: J[s.idx[('prior',)], i] = (b[('prior',)] - b0[('prior',)]) / h(i)
        for p in s.photos:                               # camera + phase: only photo p
            ii = list(s.i_cam[p]) + ([s.i_ph[p]] if p in s.i_ph else [])
            for i in ii:
                xp = x.copy(); xp[i] += h(i); b = s.blocks(xp, only_photo=p, edges=(i != s.i_ph.get(p, -1)))
                if ('e', p) in b: J[s.idx[('e', p)], i] = (b[('e', p)] - b0[('e', p)]) / h(i)
                for n in s.pnames:
                    for j, q in enumerate(s.points[n]['uv']):
                        if q == p: J[s.idx[('p', n, p)], i] = (b[('p', n)][j] - b0[('p', n)][j]) / h(i)
        for n in s.pnames:                               # points
            for i in s.i_pt[n]:
                xp = x.copy(); xp[i] += h(i); b = s.blocks(xp, only_point=n, edges=False)
                for j, q in enumerate(s.points[n]['uv']): J[s.idx[('p', n, q)], i] = (b[('p', n)][j] - b0[('p', n)][j]) / h(i)
            if s.points[n]['tie'] == 'ink': J[:, s.i_pt[n][2]] = 0.0
        return J
    def solve(s, x0, loss='soft_l1', verbose=0, max_nfev=100):
        s.layout(); s.assemble_index(x0)
        # tied (unused) parameters: freeze by bounds trick -> keep, the jac column is zero; add tiny regularisation via x_scale
        r = least_squares(s.resid, x0, jac=s.jac, loss=loss, f_scale=1.5, x_scale=1.0, max_nfev=max_nfev, verbose=verbose, method='trf')
        return r

def x_scale_fix(P, x0):
    pass

def run(f_mode='free', fix=None, rf_mode='min_or_gneg', start=None, n_outer=2, points=POINTS, w_points=1.0, verbose=False, priors=None, obs_fn=None):
    """f_mode: 'free' or a float k -> f = k * image height for every photo. start: dict(x, phc, P) from an earlier run"""
    import pickle
    f_fixed = None if f_mode == 'free' else {p: f_mode * PH[p]['size'][1] for p in PH}
    if start is None:
        st = pickle.load(open('x2_free.pkl', 'rb'))
        P00 = Problem2(load_obs2(use_own=False)); P00.phase0 = st['phc']
        g, cams, X = P00.unpack2(st['x']); phc = st['phc']
    else:
        g, cams, X, phc = start['g'], start['cams'], start['X'], start['phc']
    t0 = time.time()
    for it in range(n_outer):
        cb = {p: cams[p] for p in cams}
        obs = load_obs2(cb, g, rf_mode) if obs_fn is None else obs_fn(cb, g)
        P = Fast(obs, points=points, w_points=w_points, f_fixed=f_fixed, fix=fix, extra=dict(priors=priors) if priors else None)
        # build x from current estimate: R0 := current R (phase removed), a=b=0
        P.phase0 = dict(phc)
        xs = []
        for n in P.gfree: xs.append(g[n])
        for p in P.photos:
            P.R0[p] = cams[p].R @ rz(-phc[p])
            if f_fixed is None: xs.append(np.log(cams[p].f))
            t = cams[p].t.copy()
            if f_fixed is not None and abs(cams[p].f - f_fixed[p]) > 1e-6: t = t * np.array([1, 1, f_fixed[p] / cams[p].f]) ; t[:2] = cams[p].t[:2] * 1.0
            xs += [0.0, 0.0] + list(t)
        xs += [phc[p] for p in P.photos[1:]]
        xs += list(np.asarray(X).ravel())
        r = P.solve(np.array(xs, float))
        g, cams, X = P.unpack2(r.x)
        phc = {P.photos[0]: P.phase0[P.photos[0]]}
        for i, p in enumerate(P.photos[1:]): phc[p] = r.x[P.nb() + i]
        if verbose: print('  outer %d cost %.1f nfev %d  %.0fs' % (it, r.cost, r.nfev, time.time() - t0))
    return dict(P=P, x=r.x, g=g, cams=cams, X=X, phc=phc, cost=r.cost, res=r)
