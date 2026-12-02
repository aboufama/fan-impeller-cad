import numpy as np, cv2, pickle, sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from skimage import measure
from fitlib import *
cv2.setNumThreads(1)
sol = pickle.load(open(sys.argv[1], 'rb')); g = sol['g']; cams = sol['cams']
fig, ax = plt.subplots(1, 2, figsize=(14, 7))
res = {}
for p, col in zip(cams, ['r', 'g', 'b']):
    cam = cams[p]
    im = cv2.imread(f'/home/user/fan-cad/photos/{p}.png'); L = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    c0 = cam.proj(np.array([[0, 0, g['z_bt']]]))[0]
    # top-view resample of the boss-top plane z=z_bt: 0.02 unit grid, +-5 units
    xs = np.arange(-5, 5, 0.02); Xg, Yg = np.meshgrid(xs, xs)
    uv = cam.proj(np.stack([Xg.ravel(), Yg.ravel(), np.full(Xg.size, g['z_bt'])], 1)).astype(np.float32)
    T = cv2.remap(L, uv[:, 0].reshape(Xg.shape), uv[:, 1].reshape(Xg.shape), cv2.INTER_CUBIC)
    T = cv2.GaussianBlur(T, (0, 0), 3)
    dark = np.percentile(T[(np.hypot(Xg, Yg) < 1.5)], 20); bright = np.median(T[(np.hypot(Xg, Yg) > 4.0) & (np.hypot(Xg, Yg) < 4.8)])
    lvl = 0.5 * (dark + bright)
    cs = measure.find_contours(T, lvl); cmax = max(cs, key=len)
    cx = xs[0] + cmax[:, 1] * 0.02; cy = xs[0] + cmax[:, 0] * 0.02
    C = cam.centre(); azc = np.degrees(np.arctan2(C[1], C[0]))
    ax[0].plot(cx, cy, col, label=f'photo {p} half-level contour (dark {dark:.0f}, bright {bright:.0f}); camera az {azc:.0f}')
    ax[0].arrow(0, 0, 4.5 * np.cos(np.radians(azc)), 4.5 * np.sin(np.radians(azc)), color=col, width=0.02, alpha=0.4)
    res[p] = np.stack([cx, cy], 1)
    ax[1].plot(np.degrees(np.arctan2(cy, cx)), np.hypot(cx, cy), col + '.', ms=2, label=p)
t = np.linspace(0, 2 * np.pi, 200); ax[0].plot(g['r_bore'] * np.cos(t), g['r_bore'] * np.sin(t), 'k--', lw=0.8, label='fitted bore circle r=%.2f' % g['r_bore'])
ax[0].set_aspect('equal'); ax[0].legend(fontsize=7); ax[0].grid(alpha=0.3); ax[0].set_title('bore opening back-projected on the boss-top plane, common fan frame (model units)')
ax[1].set_xlabel('fan azimuth (deg)'); ax[1].set_ylabel('radius of opening contour'); ax[1].grid(alpha=0.3); ax[1].legend()
plt.tight_layout(); plt.savefig('bore_fanframe.png', dpi=80)
np.savez('bore_contours.npz', **{f'c{p}': v for p, v in res.items()})
for p in res:
    r = np.hypot(res[p][:, 0], res[p][:, 1]); print(p, 'r min %.2f max %.2f mean %.2f' % (r.min(), r.max(), r.mean()))
