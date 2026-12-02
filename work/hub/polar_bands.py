import numpy as np, cv2, sys
from fitlib import *
from polar import *
obs = load_obs(); P = Problem(obs); x = np.load(sys.argv[1] if len(sys.argv) > 1 else 'x_free.npy')
tag = sys.argv[2] if len(sys.argv) > 2 else ''
g, cams, rep = P.report(x)
PHI0 = {}
for p in cams:
    r, az = dimple_fan(cams[p], g, p)
    hr, ha = hand_az(cams[p], p)
    d = (az - ha + 180) % 360 - 180
    PHI0[p] = az[np.argmin(np.abs(d))]     # dimple nearest the handwriting -> column 0
print(PHI0)
bands = {'step': (22, 31), 'boss': (8, 18), 'shoulder': (32, 44), 'bore': (0, 6)}
dr, dphi = 0.025, 0.25
for bn, (r0, r1) in bands.items():
    rows_raw, rows_ov = [], []
    for p in cams:
        cam = cams[p]
        im = cv2.imread(f'/home/user/fan-cad/photos/{p}.png')
        rr = np.arange(r0, r1, dr); ph = np.radians(np.arange(0, 360, dphi) + PHI0[p])
        Rg, Pg = np.meshgrid(rr, ph, indexing='ij')
        X = np.stack([Rg * np.cos(Pg), Rg * np.sin(Pg), np.zeros_like(Rg)], -1).reshape(-1, 3)
        uv = cam.proj(X).astype(np.float32)
        pol = cv2.remap(im, uv[:, 0].reshape(Rg.shape), uv[:, 1].reshape(Rg.shape), cv2.INTER_CUBIC)
        vis = pol.copy()
        def to_pol(pts):
            Xb = cam.backproj_plane(pts, 0.0)
            return (np.degrees(np.arctan2(Xb[:, 1], Xb[:, 0])) - PHI0[p]) % 360 / dphi, (np.hypot(Xb[:, 0], Xb[:, 1]) - r0) / dr
        def draw(pts, col, rad=0):
            xs, ys = to_pol(pts)
            for xi, yi in zip(xs, ys):
                xi, yi = int(round(xi)) % vis.shape[1], int(round(yi))
                if 0 <= yi < vis.shape[0]:
                    if rad: cv2.circle(vis, (xi, yi), rad, col, -1)
                    else: vis[yi, xi] = col
        a = np.radians(np.arange(0, 360, 0.05))
        for n, r, zz, col in [('rt', g['r_rt'], 0, (0, 0, 255)), ('rf', g['r_rf'], g['z_f'], (0, 160, 0)), ('bb', g['r_bb'], g['z_f'] + g.get('dz_bb', 0), (255, 0, 255)),
                              ('bt', R_BT_GAUGE, g['z_bt'], (255, 0, 0)), ('bore', g['r_bore'], g['z_bt'], (0, 140, 255))]:
            draw(cam.proj(np.stack([r * np.cos(a), r * np.sin(a), np.full_like(a, zz)], 1)), col)
        H = hull_poly(cam, g)
        Hd = np.concatenate([np.linspace(H[i], H[(i + 1) % len(H)], 12)[:-1] for i in range(len(H))])
        draw(Hd, (0, 200, 255))
        for f in obs[p]: draw(f['pts'], (60, 60, 60), 1)
        for im_, lst in ((pol, rows_raw), (vis, rows_ov)):
            im2 = im_.copy(); cv2.putText(im2, p, (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1, cv2.LINE_AA); lst.append(im2)
    cv2.imwrite(f'pb_{bn}_raw{tag}.png', np.vstack(rows_raw)); cv2.imwrite(f'pb_{bn}_ov{tag}.png', np.vstack(rows_ov))
    print(bn, np.vstack(rows_raw).shape)
