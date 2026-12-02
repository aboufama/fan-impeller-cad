"""Joint fit v2: coaxial hub circles + convex-body silhouette + multi-view point features (ink strokes, specks, dimples, dirt patches).
Edge sets: scene hub_edges.npz where verified good; own polar traces (trace.py) for the recess step in all photos and boss base in 01."""
import numpy as np, json, os, cv2
from scipy.optimize import least_squares
from fitlib import *
from trace import trace

# ---- multi-view point features (full-res px).  z_tie: None = free 3D point, 'ink' = on the annular top face (z=0, the gauge)
POINTS = {
 'ink_stroke1':  dict(uv={'01': (505.38, 687.22), '02': (500.48, 331.28), '05': (616.88, 431.46)}, sigma=0.6, tie='ink', surf='top'),
 'ink_stroke2':  dict(uv={'01': (516.00, 685.80), '02': (499.50, 322.76), '05': (615.28, 420.73)}, sigma=0.6, tie='ink', surf='top'),
 'ink_scribble': dict(uv={'01': (537.70, 677.77), '02': (492.76, 304.52), '05': (606.34, 398.25)}, sigma=0.8, tie='ink', surf='top'),
 'speck_boss_top': dict(uv={'01': (486.01, 617.03), '02': (429.62, 344.24), '05': (536.57, 452.89)}, sigma=0.6, tie=None, surf='boss_top'),
 'dot_shoulder_az5': dict(uv={'01': (481.52, 708.76), '02': (519.99, 353.05), '05': (640.64, 456.79)}, sigma=0.6, tie=None, surf='shoulder'),
 'dimple_0':   dict(uv={'01': (475.06, 656.94), '02': (463.3, 361.1), '05': (577.3, 470.0)}, sigma=1.2, tie=None, surf='floor'),
 'dimple_120': dict(uv={'01': (543.2, 562.5), '02': (369.8, 304.1), '05': (463.9, 402.7)}, sigma=1.2, tie=None, surf='floor'),
 'dimple_240': dict(uv={'01': (420.84, 557.51), '02': (352.9, 409.6), '05': (455.6, 534.6)}, sigma=1.2, tie=None, surf='floor'),
 'dirt_176': dict(uv={'01': (494.44, 513.85), '02': (313.97, 345.30), '05': (404.03, 457.11)}, sigma=1.2, tie=None, surf='floor_edge'),
 'dirt_262': dict(uv={'01': (393.55, 573.81), '02': (369.66, 433.07), '05': (475.30, 561.33)}, sigma=1.2, tie=None, surf='floor_edge'),
 'dirt_028': dict(uv={'01': (518.02, 663.70), '02': (474.15, 325.10), '05': (586.29, 423.04)}, sigma=1.8, tie=None, surf='floor_edge'),
 'speck_r15': dict(uv={'02': (350.94, 380.18), '05': (449.76, 498.24)}, sigma=0.6, tie=None, surf='boss_flank'),
 'dot_sh_50': dict(uv={'02': (483.19, 275.38), '05': (593.35, 361.85)}, sigma=0.7, tie=None, surf='shoulder'),
 'dot_sh_53': dict(uv={'02': (478.24, 271.21), '05': (587.02, 357.09)}, sigma=0.7, tie=None, surf='shoulder'),
 'dot_sh_61': dict(uv={'02': (464.98, 264.02), '05': (571.85, 348.20)}, sigma=0.7, tie=None, surf='shoulder'),
 'dot_sh_68': dict(uv={'02': (452.65, 257.33), '05': (556.75, 339.43)}, sigma=0.7, tie=None, surf='shoulder'),
 'dot_sh_71': dict(uv={'02': (447.42, 254.13), '05': (550.32, 336.67)}, sigma=0.7, tie=None, surf='shoulder'),
}

def _feat(name, kind, pts, sigma):
    pts = np.asarray(pts, float)
    d = np.linalg.norm(np.diff(pts, axis=0), axis=1) if len(pts) > 1 else np.zeros(0)
    arc = d[d < 6].sum() + 3.0; neff = max(arc / 3.0, 3.0)
    return dict(name=name, kind=kind, pts=pts, sigma=sigma, neff=neff, w=np.sqrt(neff / max(len(pts), 1)) / sigma)

def own_step_traces(p, cam, g, rf_mode='min_or_gneg'):
    """floor edge: dirt-line minimum where a dark line exists, else band gradient; recess top: outer band boundary (gpos)"""
    pm, am, sm = trace(p, cam, g['r_rf'], g['z_f'], 'min', thr=7.0, win=0.5)
    pg, ag, sg = trace(p, cam, g['r_rf'], g['z_f'], 'gneg', thr=25.0, win=0.5)
    if rf_mode == 'gneg': rf = pg
    else:
        keep = np.array([np.min(np.abs((a - am + 180) % 360 - 180)) > 1.5 if len(am) else True for a in ag], bool)
        rf = np.concatenate([pm, pg[keep]]) if len(pg) else pm
        if rf_mode == 'min': rf = pm
    pt, at, st = trace(p, cam, g['r_rt'], 0.0, 'gpos', thr=14.0, win=0.7)
    return rf, pt, (am, ag[keep] if rf_mode == 'min_or_gneg' else ag, at)

def load_obs2(cams=None, g=None, rf_mode='min_or_gneg', use_own=True):
    """cams,g: current estimate used to guide the own traces (search windows only)"""
    obs = {}
    z = np.load(f'{W}/scene01/hub_edges.npz'); o = []
    o.append(_feat('boss_top_edge', 'bt', z['boss_top_edge'], 0.35))
    o.append(_feat('bore', 'bore', z['bore'], 0.6))
    o.append(_feat('silhouette_gap50_contour', 'hull', z['silhouette_gap50_contour'], 0.4))
    o.append(_feat('silhouette_gap01_contour', 'hull', z['silhouette_gap01_contour'], 0.4))
    o.append(_feat('wall_side_left_gap45', 'hull', z['wall_side_left_gap45'], 0.5))
    o.append(_feat('wall_silhouette_far(against blades)', 'hull', z['wall_silhouette_far'], 1.5))
    o.append(_feat('wall_bottom_rim_left', 'hull', z['wall_bottom_rim_left'], 1.0))
    o.append(_feat('wall_bottom_rim_right', 'hull', z['wall_bottom_rim_right'], 1.0))
    obs['01'] = o
    z = np.load(f'{W}/scene02/hub_edges.npz'); o = []
    o.append(_feat('boss_base', 'bb', z['boss_base'], 0.3))
    o.append(_feat('boss_top_edge', 'bt', z['boss_top_edge'], 0.35))
    o.append(_feat('bore', 'bore', z['bore'], 0.6))
    o.append(_feat('wall_silhouette_far', 'hull', z['wall_silhouette_far'], 0.4))
    wb = z['wall_bottom_rim']
    o.append(_feat('wall_bottom_rim(bottom arc)', 'hull', wb[wb[:, 1] > 480], 1.0))
    o.append(_feat('wall_bottom_rim(right arc, scar zone)', 'hull', wb[wb[:, 1] <= 480], 3.0))
    o.append(_feat('side_line_left', 'hull', z['side_line_left'], 0.6))
    o.append(_feat('side_line_right(scar zone)', 'hull', z['side_line_right'], 3.0))
    obs['02'] = o
    z = np.load(f'{W}/scene05/hub_edges.npz'); o = []
    o.append(_feat('boss_base', 'bb', z['boss_base'], 0.5))
    o.append(_feat('boss_top_edge', 'bt', z['boss_top_edge'], 0.4))
    o.append(_feat('bore', 'bore', z['bore'], 0.6))
    o.append(_feat('wall_silhouette_far', 'hull', z['wall_silhouette_far'], 0.4))
    o.append(_feat('wall_bottom_rim_right_upper', 'hull', z['wall_bottom_rim_right_upper'], 1.0))
    o.append(_feat('wall_bottom_rim_right_lower', 'hull', z['wall_bottom_rim_right_lower'], 1.0))
    o.append(_feat('wall_bottom_rim_bottom', 'hull', z['wall_bottom_rim_bottom'], 1.0))
    obs['05'] = o
    if use_own and cams is not None:
        for p in obs:
            rf, rt, _ = own_step_traces(p, cams[p], g, rf_mode)
            obs[p].append(_feat('recess_floor_edge(own trace: %s)' % rf_mode, 'rf', rf, 0.4))
            obs[p].append(_feat('recess_top_edge(own trace: outer boundary of shaded step band, soft)', 'rt', rt, 1.0))
        # boss base of photo 01: own trace on the camera-side half only (shaded flank visible there)
        cam = cams['01']; C = cam.centre(); azc = np.degrees(np.arctan2(C[1], C[0])) % 360
        pb, ab, sb = trace('01', cam, g['r_bb'], g['z_f'] + g.get('dz_bb', 0), 'gpos', thr=14.0, win=0.7, az_ranges=[((azc - 80) % 360, (azc + 80) % 360)])
        obs['01'].append(_feat('boss_base(own trace, camera-side half)', 'bb', pb, 0.6))
    elif not use_own:      # legacy (pre-verification scene sets, photo-01 recess_top_edge split by image row): only used for the early exploratory fits
        o1 = load_obs()
        for p in obs:
            obs[p] += [f for f in o1[p] if f['kind'] in ('rf', 'rt') or (p == '01' and f['kind'] == 'bb')]
    return obs

class Problem2(Problem):
    def __init__(s, obs, points=POINTS, w_points=1.0, **kw):
        super().__init__(obs, **kw)
        s.points = {k: v for k, v in points.items()}; s.pnames = list(s.points); s.w_points = w_points
        s.Xp0 = None
    def init_points(s, g, cams):
        """initial 3D positions: back-project the first available observation onto the nominal surface height"""
        X0 = []
        for n in s.pnames:
            pt = s.points[n]; z0 = {'top': 0.0, 'boss_top': g['z_bt'], 'floor': g['z_f'], 'floor_edge': g['z_f'], 'shoulder': -1.0, 'boss_flank': g['z_f'] + 1}[pt['surf']]
            acc = []
            for p, uv in pt['uv'].items():
                X = cams[p].backproj_plane(np.array([uv], float), z0)[0]
                Xr = rz(-s.c0[p]) @ X if False else X
                acc.append(X)
            X0.append(np.mean(acc, 0))
        return np.array(X0)
    def x0(s, xcirc=None, phases=None):
        """xcirc: solution vector of a base Problem (same f mode) to start from"""
        xb = super().x0() if xcirc is None else xcirc
        g, cams = Problem.unpack(s, xb)
        s.phase0 = phases or {p: 0.0 for p in s.photos}
        # cameras with phase applied
        cams2 = {p: Cam(cams[p].f, cams[p].R @ rz(s.phase0[p]), cams[p].t, PH[p]['size']) for p in cams}
        X0 = s.init_points(g, cams2)
        ph = [s.phase0[p] for p in s.photos[1:]]
        return np.concatenate([xb, ph, X0.ravel()])
    def nb(s): return len(s.gfree) + len(s.photos) * (5 if s.f_fixed else 6)
    def unpack2(s, x):
        nb = s.nb(); g, cams = Problem.unpack(s, x[:nb])
        ph = {s.photos[0]: s.phase0[s.photos[0]]}
        for i, p in enumerate(s.photos[1:]): ph[p] = x[nb + i]
        cams = {p: Cam(cams[p].f, cams[p].R @ rz(ph[p]), cams[p].t, PH[p]['size']) for p in cams}
        X = x[nb + len(s.photos) - 1:].reshape(-1, 3).copy()
        for i, n in enumerate(s.pnames):
            if s.points[n]['tie'] == 'ink': X[i, 2] = 0.0
        return g, cams, X
    def resid(s, x):
        g, cams, X = s.unpack2(x); out = []
        for p in s.photos:
            for f in s.obs[p]:
                if len(f['pts']) == 0: continue
                out.append(s.feat_resid(cams[p], f, g) * f['w'])
        for i, n in enumerate(s.pnames):
            pt = s.points[n]
            for p, uv in pt['uv'].items():
                out.append((cams[p].proj(X[i:i + 1])[0] - np.array(uv)) / pt['sigma'] * s.w_points)
            if pt['tie'] == 'ink': out.append(np.array([x[s.nb() + len(s.photos) - 1 + 3 * i + 2] * 1e-3]))   # keep unused param tame
        pri = s.extra.get('priors')
        if pri: out.append(np.array([(g[n] - v) / sg for n, v, sg in pri]))
        return np.concatenate(out)
    def solve(s, x0, loss='soft_l1', verbose=0, max_nfev=200):
        return least_squares(s.resid, x0, loss=loss, f_scale=1.5, x_scale='jac', diff_step=1e-6, max_nfev=max_nfev, verbose=verbose)
    def report(s, x):
        g, cams, X = s.unpack2(x); rep = {}
        for p in s.photos:
            rep[p] = {}
            for f in s.obs[p]:
                if len(f['pts']) == 0: continue
                r = s.feat_resid(cams[p], f, g)
                rep[p][f['name']] = dict(n=len(r), rms=float(np.sqrt(np.mean(r ** 2))), mean=float(np.mean(r)), kind=f['kind'])
        prep = {}
        for i, n in enumerate(s.pnames):
            pt = s.points[n]; d = {}
            for p, uv in pt['uv'].items():
                e = cams[p].proj(X[i:i + 1])[0] - np.array(uv); d[p] = [float(e[0]), float(e[1])]
            prep[n] = dict(X=X[i].tolist(), r=float(np.hypot(X[i, 0], X[i, 1])), az=float(np.degrees(np.arctan2(X[i, 1], X[i, 0]))), z=float(X[i, 2]), err_px=d, surf=pt['surf'])
        return g, cams, X, rep, prep

def print_report(P, x, title=''):
    g, cams, X, rep, prep = P.report(x)
    print('=====', title); print('  geom', {k: round(float(v), 3) for k, v in g.items()})
    for p in cams:
        c = cams[p]; print('  %s f=%.1f (%.3f H) t=%s ez=%s' % (p, c.f, c.f / PH[p]['size'][1], np.round(c.t, 2), np.round(c.R[:, 2], 4)))
        for n, v in rep[p].items(): print('      %-70s n=%4d rms=%.2f mean=%+.2f' % (n[:70], v['n'], v['rms'], v['mean']))
    for n, v in prep.items():
        print('  pt %-18s r=%6.2f az=%7.1f z=%+6.2f (%s)  err ' % (n, v['r'], v['az'], v['z'], v['surf']) + ' '.join('%s:(%+.2f,%+.2f)' % (p, e[0], e[1]) for p, e in v['err_px'].items()))
    return g, cams, X, rep, prep
