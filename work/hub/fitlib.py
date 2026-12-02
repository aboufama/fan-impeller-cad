"""Joint coaxial-circle hub fit: shared axisymmetric hub (r_i, z_i) + one pinhole camera per photo.
Conventions: X_cam = R X_fan + t ; u = f Xc/Zc + cx ; principal point at image centre."""
import numpy as np, json, os, cv2
from scipy.optimize import least_squares
cv2.setNumThreads(1)
W = '/home/user/fan-cad/work'
PH = {'01': dict(scene='scene01', size=(1144, 1572)),
      '02': dict(scene='scene02', size=(800, 1124)),
      '05': dict(scene='scene05', size=(954, 1360))}
R_BT_GAUGE = 12.2          # gauge radius of boss_top_edge in model units (close to mm)

def rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

def R0_from(dxy, tau_deg):
    """fan Z in camera coords: projects toward screen direction dxy, tilted tau from the optical axis, toward camera"""
    d = np.asarray(dxy, float); d = d / np.linalg.norm(d); t = np.radians(tau_deg)
    ez = np.array([d[0] * np.sin(t), d[1] * np.sin(t), -np.cos(t)])
    ex = np.array([1., 0, 0]); ex = ex - ex.dot(ez) * ez; ex /= np.linalg.norm(ex)
    ey = np.cross(ez, ex)
    return np.stack([ex, ey, ez], 1)

class Cam:
    def __init__(s, f, R, t, size):
        s.f, s.R, s.t = f, R, np.asarray(t, float); s.cx = (size[0] - 1) / 2; s.cy = (size[1] - 1) / 2
    def proj(s, X):
        Xc = X @ s.R.T + s.t
        return np.stack([s.f * Xc[:, 0] / Xc[:, 2] + s.cx, s.f * Xc[:, 1] / Xc[:, 2] + s.cy], 1)
    def centre(s): return -s.R.T @ s.t
    def backproj_plane(s, p, z):
        d = np.stack([(p[:, 0] - s.cx) / s.f, (p[:, 1] - s.cy) / s.f, np.ones(len(p))], 1)
        dw = d @ s.R                      # R^T d
        O = s.centre()
        lam = (z - O[2]) / dw[:, 2]
        return O + lam[:, None] * dw

def circle_resid(cam, pts, r, z):
    """signed perpendicular image distance (px) of pts from the projected circle (r,z); + = outside (larger radius)"""
    X = cam.backproj_plane(pts, z)
    phi = np.arctan2(X[:, 1], X[:, 0]); rho = np.hypot(X[:, 0], X[:, 1])
    c, s_ = np.cos(phi), np.sin(phi)
    Xm = np.stack([r * c, r * s_, np.full_like(c, z)], 1)
    pm = cam.proj(Xm)
    dphi = 1e-4
    Xt = np.stack([r * np.cos(phi + dphi), r * np.sin(phi + dphi), np.full_like(c, z)], 1)
    T = cam.proj(Xt) - pm; T /= np.linalg.norm(T, axis=1)[:, None]
    d = pts - pm
    perp = np.abs(d[:, 0] * T[:, 1] - d[:, 1] * T[:, 0])
    return np.sign(rho - r) * perp

_PHI = np.radians(np.arange(0, 360, 1.0))
_C, _S = np.cos(_PHI), np.sin(_PHI)
def body_circles(g, npsi=10, nwall=3):
    """(r,z) circles on the convex outer body: fillet (psi 0..90 deg from wall tangent to top face) + drafted wall + bottom rim"""
    Ro, rho, dr, zb = g['R_out'], g['rho'], np.radians(g['draft_deg']), g['z_bot']
    # fillet tangent to top face z=0 and to the wall cone (normal tilted up by dr); fillet centre (Ro_c, -rho)
    # wall: r(z) = R_out + (z_tan - z) tan(dr), where (R_out, z_tan) is the tangent point: psi0 = dr
    out = []
    rc = Ro - rho * np.cos(dr)          # centre radius such that tangent point radius == R_out
    for psi in np.linspace(dr, np.pi / 2, npsi):
        out.append((rc + rho * np.cos(psi), -rho + rho * np.sin(psi)))
    zt = -rho + rho * np.sin(dr)
    for z in np.linspace(zt, zb, nwall + 1)[1:]:
        out.append((Ro + (zt - z) * np.tan(dr), z))
    return out
def hull_poly(cam, g):
    P = []
    for r, z in body_circles(g):
        P.append(cam.proj(np.stack([r * _C, r * _S, np.full_like(_C, z)], 1)))
    P = np.concatenate(P)
    idx = cv2.convexHull(P.astype(np.float32), returnPoints=False).ravel()
    H = P[idx]
    # orientation -> make counter-clockwise in (u,v) math sense so that outward normal = (dy,-dx)
    area = 0.5 * np.sum(H[:, 0] * np.roll(H[:, 1], -1) - np.roll(H[:, 0], -1) * H[:, 1])
    if area < 0: H = H[::-1]
    return H
def hull_resid(cam, pts, g):
    H = hull_poly(cam, g)
    E = np.roll(H, -1, 0) - H
    L = np.linalg.norm(E, axis=1); ok = L > 1e-9
    H, E, L = H[ok], E[ok], L[ok]
    n = np.stack([E[:, 1], -E[:, 0]], 1) / L[:, None]
    D = (pts[:, None, :] - H[None, :, :]) @ n.T if False else np.einsum('pej,ej->pe', pts[:, None, :] - H[None, :, :], n)
    return D.max(1)

# ---------------------------------------------------------------- data
def load_obs():
    """returns {photo: [dict(name, kind, pts, sigma, key)]} ; loaded fresh from the scene directories"""
    obs = {}
    # ---- photo 01
    z = np.load(f'{W}/scene01/hub_edges.npz')
    o = []
    rt = z['recess_top_edge']; c0 = np.array([481.0, 589.0])
    far = rt[rt[:, 1] < 545]; near = rt[rt[:, 1] > 610]
    o.append(dict(name='recess_top_edge(far arc)', kind='rt', pts=far, sigma=0.6))
    o.append(dict(name='recess_floor_edge(far line)', kind='rf', pts=z['recess_floor_edge'], sigma=0.4))
    o.append(dict(name='recess_floor_edge(near line; scene01 named it recess_top_edge)', kind='rf', pts=near, sigma=0.4))
    o.append(dict(name='boss_base', kind='bb', pts=z['boss_base'], sigma=1.0))
    o.append(dict(name='boss_top_edge', kind='bt', pts=z['boss_top_edge'], sigma=0.35))
    o.append(dict(name='bore', kind='bore', pts=z['bore'], sigma=0.5))
    o.append(dict(name='wall_silhouette_far', kind='hull', pts=z['wall_silhouette_far'], sigma=0.6))
    o.append(dict(name='wall_bottom_rim_left', kind='hull', pts=z['wall_bottom_rim_left'], sigma=1.0))
    o.append(dict(name='wall_bottom_rim_right', kind='hull', pts=z['wall_bottom_rim_right'], sigma=1.0))
    o.append(dict(name='wall_side_left_gap45', kind='hull', pts=z['wall_side_left_gap45'], sigma=1.0))
    obs['01'] = o
    # ---- photo 02
    z = np.load(f'{W}/scene02/hub_edges.npz')
    o = []
    o.append(dict(name='recess_top_edge', kind='rt', pts=z['recess_top_edge'], sigma=0.5))
    o.append(dict(name='recess_floor_edge', kind='rf', pts=z['recess_floor_edge'], sigma=0.3))
    o.append(dict(name='boss_base', kind='bb', pts=z['boss_base'], sigma=0.3))
    o.append(dict(name='boss_top_edge', kind='bt', pts=z['boss_top_edge'], sigma=0.35))
    o.append(dict(name='bore', kind='bore', pts=z['bore'], sigma=0.5))
    o.append(dict(name='wall_silhouette_far', kind='hull', pts=z['wall_silhouette_far'], sigma=0.4))
    wb = z['wall_bottom_rim']
    o.append(dict(name='wall_bottom_rim(bottom arc)', kind='hull', pts=wb[wb[:, 1] > 480], sigma=1.0))
    o.append(dict(name='wall_bottom_rim(right arc, scar zone)', kind='hull', pts=wb[wb[:, 1] <= 480], sigma=2.0))
    o.append(dict(name='side_line_left', kind='hull', pts=z['side_line_left'], sigma=0.6))
    o.append(dict(name='side_line_right(scar zone)', kind='hull', pts=z['side_line_right'], sigma=2.0))
    obs['02'] = o
    # ---- photo 05
    z = np.load(f'{W}/scene05/hub_edges.npz')
    o = []
    o.append(dict(name='recess_top_edge', kind='rt', pts=z['recess_top_edge'], sigma=1.0))
    o.append(dict(name='recess_floor_edge_far_step', kind='rf', pts=z['recess_floor_edge_far_step'], sigma=0.3))
    o.append(dict(name='recess_floor_edge_near_line', kind='rf', pts=z['recess_floor_edge_near_line'], sigma=0.5))
    o.append(dict(name='boss_base', kind='bb', pts=z['boss_base'], sigma=0.5))
    o.append(dict(name='boss_top_edge', kind='bt', pts=z['boss_top_edge'], sigma=0.4))
    o.append(dict(name='bore', kind='bore', pts=z['bore'], sigma=0.5))
    o.append(dict(name='wall_silhouette_far', kind='hull', pts=z['wall_silhouette_far'], sigma=0.4))
    o.append(dict(name='wall_bottom_rim_right_upper', kind='hull', pts=z['wall_bottom_rim_right_upper'], sigma=1.0))
    o.append(dict(name='wall_bottom_rim_right_lower', kind='hull', pts=z['wall_bottom_rim_right_lower'], sigma=1.0))
    o.append(dict(name='wall_bottom_rim_bottom', kind='hull', pts=z['wall_bottom_rim_bottom'], sigma=1.0))
    obs['05'] = o
    for p in obs:
        for f in obs[p]:
            pts = np.asarray(f['pts'], float); f['pts'] = pts
            # effective number of independent points: one per ~3 px of arc
            d = np.linalg.norm(np.diff(pts, axis=0), axis=1); arc = d[d < 6].sum() + 3.0
            f['neff'] = max(arc / 3.0, 3.0)
            f['w'] = np.sqrt(f['neff'] / len(pts)) / f['sigma']
    return obs

INIT_CAM = {'01': dict(dxy=(-0.05, -1.0), tau=22, c=(481, 589), a=91.0, r=27.0),
            '02': dict(dxy=(-0.318, -0.948), tau=19, c=(395.5, 357.5), a=84.2, r=25.5),
            '05': dict(dxy=(-0.459, -0.889), tau=11, c=(499, 468), a=97.3, r=25.5)}
G_NAMES = ['R_out', 'rho', 'draft_deg', 'z_bot', 'r_rt', 'r_rf', 'z_f', 'r_bb', 'z_bt', 'r_bore']
G_INIT = dict(R_out=39.3, rho=4.0, draft_deg=0.5, z_bot=-26.0, r_rt=27.5, r_rf=25.8, z_f=-2.3, r_bb=14.7, z_bt=1.5, r_bore=2.8)

class Problem:
    def __init__(s, obs, f_fixed=None, fix=None, f_init=None, photos=('01', '02', '05'), extra=None):
        """f_fixed: None (free) or dict photo->f ; fix: dict of geometry params held fixed"""
        s.obs, s.photos = obs, list(photos)
        s.f_fixed = f_fixed; s.fix = dict(fix or {}); s.extra = extra or {}
        s.gfree = [n for n in G_NAMES if n not in s.fix]
        s.R0 = {}; s.cam0 = {}
        for p in s.photos:
            ic = INIT_CAM[p]; size = PH[p]['size']
            f0 = (f_fixed[p] if f_fixed else (f_init[p] if f_init else 1.0 * size[1]))
            s.R0[p] = R0_from(ic['dxy'], ic['tau'])
            D = f0 * ic['r'] / ic['a']
            cx, cy = (size[0] - 1) / 2, (size[1] - 1) / 2
            d = np.array([(ic['c'][0] - cx) / f0, (ic['c'][1] - cy) / f0, 1.0])
            s.cam0[p] = dict(f=f0, t=d * D)
    def x0(s):
        x = [G_INIT[n] for n in s.gfree]
        for p in s.photos:
            c = s.cam0[p]
            if not s.f_fixed: x.append(np.log(c['f']))
            x += [0.0, 0.0] + list(c['t'])
        return np.array(x, float)
    def unpack(s, x):
        g = dict(s.fix); i = 0
        for n in s.gfree: g[n] = x[i]; i += 1
        cams = {}
        for p in s.photos:
            if s.f_fixed: f = s.f_fixed[p]
            else: f = np.exp(x[i]); i += 1
            a, b = x[i], x[i + 1]; t = x[i + 2:i + 5]; i += 5
            cams[p] = Cam(f, s.R0[p] @ rx(a) @ ry(b), t, PH[p]['size'])
        return g, cams
    def feat_resid(s, cam, f, g):
        k = f['kind']
        if k == 'rt': return circle_resid(cam, f['pts'], g['r_rt'], 0.0)
        if k == 'rf': return circle_resid(cam, f['pts'], g['r_rf'], g['z_f'])
        if k == 'bb': return circle_resid(cam, f['pts'], g['r_bb'], g['z_f'] + g.get('dz_bb', 0.0))
        if k == 'bt': return circle_resid(cam, f['pts'], R_BT_GAUGE, g['z_bt'])
        if k == 'bore': return circle_resid(cam, f['pts'], g['r_bore'], g['z_bt'] + g.get('dz_bore', 0.0))
        if k == 'hull': return hull_resid(cam, f['pts'], g)
        raise KeyError(k)
    def resid(s, x):
        g, cams = s.unpack(x); out = []
        for p in s.photos:
            for f in s.obs[p]:
                if f.get('skip'): continue
                out.append(s.feat_resid(cams[p], f, g) * f['w'])
        pri = s.extra.get('priors')          # list of (name, value, sigma)
        if pri:
            out.append(np.array([(g[n] - v) / sg for n, v, sg in pri]))
        return np.concatenate(out)
    def solve(s, x0=None, loss='soft_l1', verbose=0):
        x0 = s.x0() if x0 is None else x0
        r = least_squares(s.resid, x0, loss=loss, f_scale=1.5, x_scale='jac', diff_step=1e-6, max_nfev=300, verbose=verbose)
        return r
    def report(s, x):
        g, cams = s.unpack(x); rep = {}
        for p in s.photos:
            rep[p] = {}
            for f in s.obs[p]:
                r = s.feat_resid(cams[p], f, g)
                rep[p][f['name']] = dict(n=len(r), rms=float(np.sqrt(np.mean(r ** 2))), mean=float(np.mean(r)), kind=f['kind'], skipped=bool(f.get('skip', False)))
        return g, cams, rep
