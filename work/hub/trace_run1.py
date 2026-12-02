import numpy as np, sys
from fitlib import *
from trace import *
obs = load_obs(); P = Problem(obs); x = np.load('x_free.npy'); g, cams, rep = P.report(x)
res = {}
for p in cams:
    cam = cams[p]
    for nm, r, z, mode, thr in [('rf_min', g['r_rf'], g['z_f'], 'min', 5.0), ('rf_gneg', g['r_rf'], g['z_f'], 'gneg', 12.0), ('rt_gpos', g['r_rt'], 0.0, 'gpos', 10.0),
                           ('rt_max', g['r_rt'], 0.0, 'max', 4.0),
                           ('bb_gpos', g['r_bb'], g['z_f'], 'gpos', 10.0), ('bt_gneg', R_BT_GAUGE, g['z_bt'], 'gneg', 10.0)]:
        pts, az, st = trace(p, cam, r, z, mode, thr=thr)
        res[f'{p}_{nm}'] = pts; res[f'{p}_{nm}_az'] = az; res[f'{p}_{nm}_st'] = st
        kind = nm.split('_')[0]
        rr_ = {'rf': (g['r_rf'], g['z_f']), 'rt': (g['r_rt'], 0), 'bb': (g['r_bb'], g['z_f']), 'bt': (R_BT_GAUGE, g['z_bt'])}[kind]
        d = circle_resid(cam, pts, *rr_) if len(pts) else np.zeros(0)
        print(p, nm, len(pts), 'resid mean %.2f rms %.2f' % (d.mean() if len(d) else 0, np.sqrt((d**2).mean()) if len(d) else 0), 'strength med %.1f' % (np.median(st) if len(st) else 0))
np.savez('trace_run1.npz', **res)
