import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from fitlib import *
from polar import dimple_fan, hand_az
obs = load_obs(); P = Problem(obs); x = np.load('x_free.npy'); g, cams, rep = P.report(x)
T = np.load('trace_run1.npz')
fig, ax = plt.subplots(4, 3, figsize=(21, 14), sharey='row')
kinds = {'rf': (g['r_rf'], g['z_f']), 'rt': (g['r_rt'], 0), 'bb': (g['r_bb'], g['z_f']), 'bt': (R_BT_GAUGE, g['z_bt'])}
for j, p in enumerate(cams):
    cam = cams[p]
    # azimuth of the camera (near side) in this photo's frame
    C = cam.centre(); azc = np.degrees(np.arctan2(C[1], C[0])) % 360
    for i, k in enumerate(kinds):
        a = ax[i, j]
        for nm, col in [(f'{k}_min', 'k'), (f'{k}_gneg', 'b'), (f'{k}_gpos', 'r'), (f'{k}_max', 'orange')]:
            key = f'{p}_{nm}'
            if key in T.files and len(T[key]):
                d = circle_resid(cam, T[key], *kinds[k]); a.scatter(T[key + '_az'], d, s=np.clip(T[key + '_st'] / 3, 1, 20), c=col, label=nm)
        for f in obs[p]:
            if f['kind'] == k:
                X = cam.backproj_plane(f['pts'], 0.0); az = np.degrees(np.arctan2(X[:, 1], X[:, 0])) % 360
                a.scatter(az, circle_resid(cam, f['pts'], *kinds[k]), s=3, c='g', label='scene pts: ' + f['name'][:25])
        a.axvline(azc, color='gray', ls='--'); a.axhline(0, color='gray', lw=0.5)
        a.set_ylim(-3, 3); a.set_title(f'{p} {k}: residual (px) vs azimuth; dashed = camera (near) side'); a.legend(fontsize=6); a.grid(alpha=0.3)
plt.tight_layout(); plt.savefig('trace_plot1.png', dpi=70)
