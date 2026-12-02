import numpy as np, cv2, sys, pickle
import fitlib
from fitlib import *
from fitlib2 import POINTS
cv2.setNumThreads(1)
CROP = {'01': (325, 445, 645, 765), '02': (255, 225, 545, 525), '05': (335, 300, 680, 660)}
COL = dict(rt=(0, 0, 255), rf=(0, 170, 0), bb=(255, 0, 255), bt=(255, 80, 0), bore=(0, 140, 255), hull=(0, 220, 255), sh_in=(200, 200, 0), sh_w=(150, 150, 0), rim=(0, 100, 200), dim=(180, 0, 180))
def circ(cam, r, z, n=1440):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return cam.proj(np.stack([r * np.cos(a), r * np.sin(a), np.full_like(a, z)], 1))
def visible_mask_circle(cam, r, z, g):
    """crude visibility: hide the part of a circle that lies behind the outer body hull (for the bottom rim: far half)"""
    return None
def draw_poly(img, pts, col, S, u0, v0, closed=True, th=1):
    q = ((pts - [u0, v0] + 0.5) * S - 0.5)
    cv2.polylines(img, [np.round(q * 16).astype(np.int32)], closed, col, th, cv2.LINE_AA, shift=4)
def model_curves(cam, g):
    dr = np.radians(g['draft_deg']); rho = g['rho']
    rc = g['R_out'] - rho * np.cos(dr); zt = -rho + rho * np.sin(dr)
    rb = g['R_out'] + (zt - g['z_bot']) * np.tan(dr)
    cur = dict(rt=(g['r_rt'], 0.0), rf=(g['r_rf'], g['z_f']), bb=(g['r_bb'], g['z_f'] + g.get('dz_bb', 0)), bt=(R_BT_GAUGE, g['z_bt']), bore=(g['r_bore'], g['z_bt']),
               sh_in=(rc, 0.0), sh_w=(g['R_out'], zt), rim=(rb, g['z_bot']))
    return cur
def overlay(p, cam, g, X=None, S=4, out=None, pts_obs=None, names=True, extra=None):
    u0, v0, u1, v1 = CROP[p]
    im = cv2.imread(f'/home/user/fan-cad/photos/{p}.png')
    c = cv2.resize(im[v0:v1, u0:u1], None, fx=S, fy=S, interpolation=cv2.INTER_LANCZOS4)
    cur = model_curves(cam, g)
    C = cam.centre()
    for k, (r, z) in cur.items():
        P = circ(cam, r, z)
        if k == 'rim':        # draw only the camera-facing half (the far half is hidden behind the hub)
            a = np.linspace(0, 2 * np.pi, len(P), endpoint=False); azc = np.arctan2(C[1], C[0])
            vis = np.cos(a - azc) > (rb_over := r / np.hypot(C[0], C[1]))
            idx = np.nonzero(vis)[0]
            # contiguous run
            sp = np.nonzero(np.diff(idx) > 1)[0]
            if len(sp): idx = np.concatenate([idx[sp[0] + 1:], idx[:sp[0] + 1]])
            draw_poly(c, P[idx], COL[k], S, u0, v0, closed=False)
        else:
            draw_poly(c, P, COL[k], S, u0, v0)
    H = fitlib.hull_poly(cam, g); draw_poly(c, H, COL['hull'], S, u0, v0)
    if X is not None:
        for i, n in enumerate(POINTS):
            if p in POINTS[n]['uv']:
                uv = np.array(POINTS[n]['uv'][p]); q = (uv - [u0, v0] + 0.5) * S - 0.5
                cv2.circle(c, (int(round(q[0])), int(round(q[1]))), 7, (0, 0, 0), 1, cv2.LINE_AA)
                pr = cam.proj(np.asarray(X)[i:i + 1])[0]; q2 = (pr - [u0, v0] + 0.5) * S - 0.5
                cv2.drawMarker(c, (int(round(q2[0])), int(round(q2[1]))), (0, 0, 255), cv2.MARKER_CROSS, 9, 1, cv2.LINE_AA)
    if pts_obs is not None:
        for f in pts_obs:
            for (u, v) in f['pts'][::2]:
                q = (np.array([u, v]) - [u0, v0] + 0.5) * S - 0.5
                cv2.circle(c, (int(round(q[0])), int(round(q[1]))), 1, (40, 40, 40), -1)
    if extra is not None: extra(c, S, u0, v0)
    if names:
        items = [('hull', 'outer body silhouette (shoulder fillet torus + drafted wall + bottom rim)'), ('sh_in', 'fillet / top-face tangent circle (outer limit of flat face)'), ('sh_w', 'fillet / wall tangent circle'),
                 ('rt', 'recess top edge (z = 0, soft)'), ('rf', 'recess floor edge'), ('bb', 'boss base'), ('bt', 'boss top edge'), ('bore', 'bore, round part (D-flat not drawn)')]
        cv2.rectangle(c, (0, 0), (470, 16 * len(items) + 24), (30, 30, 30), -1)
        y = 16
        for k, t in items:
            cv2.putText(c, t, (6, y), cv2.FONT_HERSHEY_SIMPLEX, 0.42, COL[k], 1, cv2.LINE_AA); y += 16
        cv2.putText(c, 'o = observed point feature, + = reprojected 3D landmark', (6, y), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (230, 230, 230), 1, cv2.LINE_AA)
    if out: cv2.imwrite(out, c)
    return c
if __name__ == '__main__':
    sol = pickle.load(open(sys.argv[1], 'rb')); tag = sys.argv[2] if len(sys.argv) > 2 else 'tmp'
    for p in sol['cams']:
        overlay(p, sol['cams'][p], sol['g'], sol['X'], out=f'ov_{tag}_{p}.png')
        print(p)
