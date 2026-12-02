"""Final solver configuration: Fast (fitlib3) + optional log-normal priors on focal lengths + configurable rim weight."""
import numpy as np, time, pickle
from fitlib3 import *
import fitlib3, fitlib2

class Fast2(Fast):
    def blocks(s, x, **kw):
        out = super().blocks(x, **kw)
        fp = s.extra.get('f_priors') if s.extra else None
        if fp and not s.f_fixed:
            out[('fprior',)] = np.array([(x[s.i_cam[p][0]] - np.log(f0)) / sg for p, (f0, sg) in fp.items()])
        return out
    def assemble_index(s, x):
        super().assemble_index(x)
        b = s.blocks(x)
        if ('fprior',) in b:
            s.idx[('fprior',)] = slice(s.m, s.m + len(b[('fprior',)])); s.m += len(b[('fprior',)])
    def resid(s, x):
        b = s.blocks(x); r = np.zeros(s.m)
        for p in s.photos: r[s.idx[('e', p)]] = b[('e', p)]
        for n in s.pnames:
            for j, p in enumerate(s.points[n]['uv']): r[s.idx[('p', n, p)]] = b[('p', n)][j]
        if ('prior',) in b: r[s.idx[('prior',)]] = b[('prior',)]
        if ('fprior',) in b: r[s.idx[('fprior',)]] = b[('fprior',)]
        return r
    def jac(s, x):
        J = super().jac(x)
        fp = s.extra.get('f_priors') if s.extra else None
        if fp and not s.f_fixed:
            sl = s.idx[('fprior',)]
            for k, (p, (f0, sg)) in enumerate(fp.items()): J[sl.start + k, s.i_cam[p][0]] = 1.0 / sg
        return J

def obs_cfg(rim_sigma=0.5, rf_mode='min_or_gneg', bb01_sigma=1.5, scene_sets=False):
    """observation sets, loaded FRESH from the scene directories on every call.
    scene_sets=False: recess step (all photos) and boss base of 01 from own polar traces; True: all from the (verified) scene hub_edges.npz"""
    def fn(cb, g):
        if not scene_sets:
            obs = load_obs2(cb, g, rf_mode)
        else:
            obs = load_obs2(None, None, use_own=True)      # only the common sets (bt, bore, hull, bb of 02/05)
            z = np.load(f'{W}/scene01/hub_edges.npz')
            obs['01'] += [fitlib2._feat('recess_floor_edge(scene, verified)', 'rf', z['recess_floor_edge'], 0.4), fitlib2._feat('recess_top_edge(scene, verified, soft)', 'rt', z['recess_top_edge'], 1.0),
                          fitlib2._feat('boss_base(scene, verified; cast shadow on the left)', 'bb', z['boss_base'], bb01_sigma)]
            z = np.load(f'{W}/scene02/hub_edges.npz')
            obs['02'] += [fitlib2._feat('recess_floor_edge(scene)', 'rf', z['recess_floor_edge'], 0.4), fitlib2._feat('recess_top_edge(scene, soft)', 'rt', z['recess_top_edge'], 1.0)]
            z = np.load(f'{W}/scene05/hub_edges.npz')
            obs['05'] += [fitlib2._feat('recess_floor_edge_far_step(scene)', 'rf', z['recess_floor_edge_far_step'], 0.4), fitlib2._feat('recess_floor_edge_near_line(scene)', 'rf', z['recess_floor_edge_near_line'], 0.4),
                          fitlib2._feat('recess_top_edge(scene, soft)', 'rt', z['recess_top_edge'], 1.0)]
        for p in obs:
            for f in obs[p]:
                if 'bottom_rim' in f['name'] and 'scar' not in f['name']:
                    f['w'] *= f['sigma'] / rim_sigma; f['sigma'] = rim_sigma
                if p == '01' and f['kind'] == 'bb' and 'own trace' in f['name']:
                    f['w'] *= f['sigma'] / bb01_sigma; f['sigma'] = bb01_sigma
        return obs
    return fn

def run2(f_mode='free', start=None, n_outer=3, rim_sigma=0.5, rf_mode='min_or_gneg', points=POINTS, w_points=1.0, f_priors=None, fix=None, priors=None, scene_sets=False):
    f_fixed = None if f_mode == 'free' else {p: f_mode * PH[p]['size'][1] for p in PH}
    g, cams, X, phc = start['g'], start['cams'], start['X'], start['phc']
    obs_fn = obs_cfg(rim_sigma, rf_mode, scene_sets=scene_sets)
    for it in range(n_outer):
        obs = obs_fn(cams, g)
        P = Fast2(obs, points=points, w_points=w_points, f_fixed=f_fixed, fix=fix, extra=dict(priors=priors, f_priors=f_priors))
        P.phase0 = dict(phc); xs = [g[n] for n in P.gfree]
        for p in P.photos:
            P.R0[p] = cams[p].R @ rz(-phc[p])
            if f_fixed is None: xs.append(np.log(cams[p].f)); t = cams[p].t.copy()
            else:
                t = cams[p].t.copy(); t[2] *= f_fixed[p] / cams[p].f
            xs += [0.0, 0.0] + list(t)
        xs += [phc[p] for p in P.photos[1:]] + list(np.asarray(X).ravel())
        r = P.solve(np.array(xs, float))
        g, cams, X = P.unpack2(r.x)
        phc = {P.photos[0]: P.phase0[P.photos[0]]}
        for i, p in enumerate(P.photos[1:]): phc[p] = r.x[P.nb() + i]
    return dict(P=P, x=r.x, g=g, cams=cams, X=X, phc=phc, cost=r.cost, res=r)

def line(tag, R):
    g = R['g']; gg, cc, X, rep, prep = R['P'].report(R['x'])
    perr = np.sqrt(np.mean([e ** 2 for v in prep.values() for ee in v['err_px'].values() for e in ee]))
    return '%-18s cost %7.1f | ' % (tag, R['cost']) + ' '.join('%s=%.2f' % (k, g[k]) for k in G_NAMES) + ' | f/H ' + ' '.join('%.3f' % (cc[p].f / PH[p]['size'][1]) for p in cc) + ' | pt rms %.2f' % perr
def save(tag, R):
    gg, cc, X, rep, prep = R['P'].report(R['x'])
    pickle.dump(dict(x=R['x'], g=R['g'], cams=R['cams'], X=R['X'], phc=R['phc'], cost=R['cost'], rep=rep, prep=prep,
                     obs={p: [dict(name=f['name'], kind=f['kind'], pts=f['pts'], sigma=f['sigma']) for f in R['P'].obs[p]] for p in R['P'].obs}), open(f'sol_{tag}.pkl', 'wb'))
