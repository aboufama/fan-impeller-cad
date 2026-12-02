"""Residuals of the (verified) scene hub_edges.npz point sets against a fitted model: independent check of the model / of feature identity."""
import numpy as np, pickle, sys, json
from fitlib import *
import fitlib
def check(sol, verbose=True):
    g = sol['g']; cams = sol['cams']; out = {}
    kinds = {'rt': (g['r_rt'], 0.0), 'rf': (g['r_rf'], g['z_f']), 'bb': (g['r_bb'], g['z_f']), 'bt': (R_BT_GAUGE, g['z_bt']), 'bore': (g['r_bore'], g['z_bt'])}
    MAP = {'recess_top_edge': 'rt', 'recess_floor_edge': 'rf', 'recess_floor_edge_far_step': 'rf', 'recess_floor_edge_near_line': 'rf', 'boss_base': 'bb', 'boss_base_near': 'bb', 'boss_top_edge': 'bt', 'bore': 'bore',
           'wall_silhouette_far': 'hull', 'wall_bottom_rim': 'hull', 'wall_bottom_rim_left': 'hull', 'wall_bottom_rim_right': 'hull', 'wall_side_left_gap45': 'hull', 'silhouette_gap50_contour': 'hull', 'silhouette_gap01_contour': 'hull',
           'side_line_left': 'hull', 'side_line_right': 'hull', 'wall_bottom_rim_right_upper': 'hull', 'wall_bottom_rim_right_lower': 'hull', 'wall_bottom_rim_bottom': 'hull'}
    for p in cams:
        z = np.load(f"{W}/{PH[p]['scene']}/hub_edges.npz"); out[p] = {}
        for k in z.files:
            if k not in MAP or len(z[k]) == 0: continue
            pts = np.asarray(z[k], float)
            r = fitlib.hull_resid(cams[p], pts, g) if MAP[k] == 'hull' else circle_resid(cams[p], pts, *kinds[MAP[k]])
            out[p][k] = dict(model_feature=MAP[k], n=int(len(r)), rms_px=round(float(np.sqrt(np.mean(r ** 2))), 3), mean_px=round(float(np.mean(r)), 3), p95_abs_px=round(float(np.percentile(np.abs(r), 95)), 3))
            if verbose: print('  %s %-30s -> %-5s n=%4d rms=%.2f mean=%+.2f p95=%.2f' % (p, k, MAP[k], len(r), out[p][k]['rms_px'], out[p][k]['mean_px'], out[p][k]['p95_abs_px']))
    return out
if __name__ == '__main__':
    check(pickle.load(open(sys.argv[1], 'rb')))
