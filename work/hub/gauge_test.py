"""Independent test of the z gauge (height of the annular top face relative to recess floor / boss top):
cameras from SHARP coaxial circles only (boss top, boss base, recess floor edge, bore) + multi-view points, NO recess-top edge, NO silhouette;
all point features free in 3D (ink NOT tied to z=0).  The triangulated z of the ink strokes (on the annular face) relative to z_f measures the recess depth."""
import numpy as np, sys, time, pickle, copy
from fitlib4 import *
nom = pickle.load(open('sol_F_nominal.pkl', 'rb'))
PTS = copy.deepcopy(POINTS)
for n in PTS: PTS[n]['tie'] = None
def go(scene_sets, f_mode='free', start=nom, zf=None, tag=''):
    g0 = dict(start['g']); cams, X, phc = start['cams'], np.array(start['X']), start['phc']
    fix = {k: g0[k] for k in ('R_out', 'rho', 'draft_deg', 'z_bot', 'r_rt', 'z_f')}
    if zf is not None: fix['z_f'] = zf
    f_fixed = None if f_mode == 'free' else {p: f_mode * PH[p]['size'][1] for p in PH}
    g = dict(g0); g.update(fix)
    for it in range(3):
        obs = obs_cfg(scene_sets=scene_sets)(cams, g)
        obs = {p: [f for f in obs[p] if f['kind'] in ('bt', 'bb', 'rf', 'bore')] for p in obs}
        P = Fast2(obs, points=PTS, f_fixed=f_fixed, fix=fix, extra=dict(f_priors={'01': (1060.0, 0.075)}))
        P.phase0 = dict(phc); xs = [g[n] for n in P.gfree]
        for p in P.photos:
            P.R0[p] = cams[p].R @ rz(-phc[p])
            if f_fixed is None: xs.append(np.log(cams[p].f)); t = cams[p].t.copy()
            else: t = cams[p].t.copy(); t[2] *= f_fixed[p] / cams[p].f
            xs += [0.0, 0.0] + list(t)
        xs += [phc[p] for p in P.photos[1:]] + list(np.asarray(X).ravel())
        r = P.solve(np.array(xs, float)); g, cams, X = P.unpack2(r.x)
        phc = {P.photos[0]: P.phase0[P.photos[0]]}
        for i, p in enumerate(P.photos[1:]): phc[p] = r.x[P.nb() + i]
    gg, cc, XX, rep, prep = P.report(r.x)
    zi = [prep[n]['z'] for n in ('ink_stroke1', 'ink_stroke2', 'ink_scribble')]
    zs = {n: round(prep[n]['z'], 2) for n in prep if prep[n]['surf'] == 'shoulder'}
    zd = [prep[n]['z'] for n in ('dirt_176', 'dirt_262', 'dirt_028')]; zdm = [prep[n]['z'] for n in ('dimple_0', 'dimple_120', 'dimple_240')]
    perr = np.sqrt(np.mean([e ** 2 for v in prep.values() for ee in v['err_px'].values() for e in ee]))
    print('%-28s f/H %s | z_f(fixed)=%.2f z_bt=%.2f | ink z: %s -> face above floor = %.2f | boss top above face = %.2f | dirt z %s dimple z %s | shoulder dots z %s | pt rms %.2f' % (
        tag, ' '.join('%.3f' % (cc[p].f / PH[p]['size'][1]) for p in cc), g['z_f'], g['z_bt'], np.round(zi, 2), np.mean(zi) - g['z_f'], g['z_bt'] - np.mean(zi), np.round(zd, 2), np.round(zdm, 2), zs, perr))
    return dict(face_above_floor=float(np.mean(zi) - g['z_f']), boss_above_face=float(g['z_bt'] - np.mean(zi)), ink_z=[float(v) for v in zi], f_over_H={p: float(cc[p].f / PH[p]['size'][1]) for p in cc}, pt_rms=float(perr))
out = {}
t0 = time.time()
out['own_traces_free_f'] = go(False, tag='own traces, free f')
out['scene_sets_free_f'] = go(True, tag='scene sets, free f')
out['own_traces_f0.8H'] = go(False, 0.8, tag='own traces, f=0.8H')
out['own_traces_f1.0H'] = go(False, 1.0, tag='own traces, f=1.0H')
out['scene_sets_f1.0H'] = go(True, 1.0, tag='scene sets, f=1.0H')
out['own_traces_f1.3H'] = go(False, 1.3, tag='own traces, f=1.3H')
pickle.dump(out, open('gauge_test.pkl', 'wb')); print('time %.0f' % (time.time() - t0))
