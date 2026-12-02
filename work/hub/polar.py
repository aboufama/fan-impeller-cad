import numpy as np, cv2, json, sys
from fitlib import *
cv2.setNumThreads(1)
DIMP = {'01': [(420.84, 557.51), (543.2, 562.5), (475.06, 656.94)],
        '02': [(369.8, 304.1), (463.3, 361.1), (352.9, 409.6)],
        '05': [(463.9, 402.7), (577.3, 470.0), (455.6, 534.6)]}
HAND = {'01': (495, 687), '02': (495, 327), '05': (617, 444)}   # centre of the handwritten text
def dimple_fan(cam, g, p):
    X = cam.backproj_plane(np.array(DIMP[p], float), g['z_f'])
    return np.hypot(X[:, 0], X[:, 1]), np.degrees(np.arctan2(X[:, 1], X[:, 0]))
def hand_az(cam, p):
    X = cam.backproj_plane(np.array([HAND[p]], float), 0.0)[0]
    return np.hypot(X[0], X[1]), np.degrees(np.arctan2(X[1], X[0]))
def unwrap(p, cam, g, obs=None, rmax=46.0, dr=0.05, dphi=0.5, z=0.0, phi0=0.0, out=None, curves=True):
    im = cv2.imread(f'/home/user/fan-cad/photos/{p}.png')
    rr = np.arange(0, rmax, dr); ph = np.radians(np.arange(0, 360, dphi) + phi0)
    Rg, Pg = np.meshgrid(rr, ph, indexing='ij')
    X = np.stack([Rg * np.cos(Pg), Rg * np.sin(Pg), np.full_like(Rg, z)], -1).reshape(-1, 3)
    uv = cam.proj(X).astype(np.float32)
    pol = cv2.remap(im, uv[:, 0].reshape(Rg.shape), uv[:, 1].reshape(Rg.shape), cv2.INTER_LANCZOS4)
    if out is None: return pol
    vis = pol.copy()
    def to_pol(pts, zz):
        X = cam.backproj_plane(pts, z)  # where the pixel lands in the unwrap plane
        return (np.degrees(np.arctan2(X[:, 1], X[:, 0])) - phi0) % 360 / dphi, np.hypot(X[:, 0], X[:, 1]) / dr
    if curves:
        feats = [('rt', g['r_rt'], 0, (0, 0, 255)), ('rf', g['r_rf'], g['z_f'], (0, 160, 0)), ('bb', g['r_bb'], g['z_f'], (255, 0, 255)),
                 ('bt', R_BT_GAUGE, g['z_bt'], (255, 0, 0)), ('bore', g['r_bore'], g['z_bt'], (0, 140, 255))]
        for n, r, zz, col in feats:
            a = np.radians(np.arange(0, 360, 0.25))
            pts = cam.proj(np.stack([r * np.cos(a), r * np.sin(a), np.full_like(a, zz)], 1))
            x, y = to_pol(pts, zz)
            for xi, yi in zip(x, y):
                if 0 <= int(yi) < vis.shape[0]: vis[int(round(yi)) % vis.shape[0], int(round(xi)) % vis.shape[1]] = col
        H = hull_poly(cam, g)
        Hd = np.concatenate([np.linspace(H[i], H[(i + 1) % len(H)], 6)[:-1] for i in range(len(H))])
        x, y = to_pol(Hd, 0)
        for xi, yi in zip(x, y):
            if 0 <= int(round(yi)) < vis.shape[0]: vis[int(round(yi)), int(round(xi)) % vis.shape[1]] = (0, 255, 255)
    if obs is not None:
        for f in obs:
            x, y = to_pol(f['pts'], 0)
            for xi, yi in zip(x, y):
                if 0 <= int(round(yi)) < vis.shape[0]: cv2.circle(vis, (int(round(xi)) % vis.shape[1], int(round(yi))), 1, (0, 0, 0), -1)
    cv2.imwrite(out, np.vstack([pol, vis]) if curves else vis)
    return pol
if __name__ == '__main__':
    obs = load_obs(); P = Problem(obs); x = np.load(sys.argv[1] if len(sys.argv) > 1 else 'x_free.npy')
    g, cams, rep = P.report(x)
    for p in cams:
        r, az = dimple_fan(cams[p], g, p); hr, ha = hand_az(cams[p], p)
        print(p, 'dimple r', np.round(r, 2), 'az', np.round(az, 1), 'diffs', np.round(np.diff(np.sort(az % 360)), 1), 'hand az %.1f r %.1f' % (ha, hr))
        unwrap(p, cams[p], g, obs[p], out=f'polar_{p}.png')
