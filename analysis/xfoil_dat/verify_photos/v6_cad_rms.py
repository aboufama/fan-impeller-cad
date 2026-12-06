"""Verifier: CAD mid-surface camber at the cut lines (own extraction) and rms vs the photo camber for photos 07, 10, 12,
for the R1 reading (A: free end = TE, +y = +Z, hidden part at the LE) and the 180-deg reading (B: free end = LE,
+y = -Z, hidden part at the TE). Also Re = W c / nu."""
import sys, json, math, numpy as np
sys.path.insert(0, '/home/user/fan-impeller-cad/model'); sys.path.insert(0, '/home/user/fan-impeller-cad/deliverables')
import fanmodel as fm, cad, round_rim as rr, build_cad as bc
from shapely.geometry import Polygon, LineString
ROOT = '/home/user/fan-impeller-cad'
p = fm.load_params(ROOT + '/deliverables/fan_params.json')
blade = fm.Blade(cad._no_azimuth(p))
rr.OUTLINE_GROW = bc.EDGE['outline_compensation']
c, _, _ = rr.smooth_outline(blade, n=2000)
poly = Polygon(c)
ab = np.array(p['meta']['marker_lines_ab'], float).reshape(-1, 2)
names = ['6|7', '5|6', '4|5', '3|4', '2|3', '1|2']
lines = {'root': (float(p['blade'].get('y_cut', 0.0)), 0.0)}
lines.update({n: tuple(v) for n, v in zip(names, ab)})
def section(name):
    a, b = lines[name]
    I = LineString([(-200, a - 200 * b), (200, a + 200 * b)]).intersection(poly)
    if I.geom_type != 'LineString': I = max(I.geoms, key=lambda g: g.length)
    xs = np.array(I.coords)[:, 0]
    x = np.linspace(xs.min(), xs.max(), 3001); y = a + b * x
    S = blade.eval(x, y)[0]
    if S[0, 2] < S[-1, 2]: S = S[::-1]                      # LE (high z) first
    TE = S[-1]; LE = S[np.argmax(np.linalg.norm(S - TE, axis=1))]
    ch = np.linalg.norm(TE - LE); ex = (TE - LE) / ch
    _, _, Vt = np.linalg.svd(S - S.mean(0)); m = Vt[2]
    ey = np.cross(m, ex); ey /= np.linalg.norm(ey)
    if ey[2] < 0: ey = -ey                                   # +y toward +Z
    P2 = np.column_stack([(S - LE) @ ex, (S - LE) @ ey])       # mm, LE at 0
    r = np.hypot(S[:, 0], S[:, 1])
    kmid = np.argmin(np.abs(P2[:, 0] - ch / 2))
    W = math.hypot(1250 * 2 * math.pi / 60 * r[kmid] / 1000, 3.3)
    return dict(P2=P2, chord=ch, r_mid=r[kmid], Re=W * ch / 1000 / 1.5e-5, zLE=S[0, 2], zTE=S[-1, 2], rr=(r.min(), r.max()))
def piece(P2, vis, hidden_at):
    """part of the CAD camber line that the photo shows, renormalised to its own chord, x from LE side, +y toward +Z"""
    end = P2[-1] if hidden_at == 'LE' else P2[0]
    d = np.linalg.norm(P2 - end, axis=1)
    keep = d <= vis
    Q = P2[keep] if keep.sum() > 2 else P2
    A, B = Q[0], Q[-1]
    L = np.linalg.norm(B - A); e = (B - A) / L; n = np.array([-e[1], e[0]])
    return (Q - A) @ e / L, (Q - A) @ n / L
g = np.linspace(0, 1, 401)
for nn, cut in [('07', '3|4'), ('10', '6|7'), ('12', 'root')]:
    s = section(cut)
    d = json.load(open(ROOT + '/work/profiles/p%s.json' % nn))
    cam = np.array(d['normalised']['camber_norm'], float)
    vis = d['normalised']['chord_px'] / d['scale']['px_per_mm_estimate']
    # A: x_dat = 1 - x_norm, y = +y_norm ; B: x_dat = x_norm, y = -y_norm
    XA, YA = 1 - cam[::-1, 0], cam[::-1, 1]
    XB, YB = cam[:, 0], -cam[:, 1]
    xa, ya = piece(s['P2'], min(vis, s['chord']), 'LE')
    xb, yb = piece(s['P2'], min(vis, s['chord']), 'TE')
    rA = np.sqrt(np.mean((np.interp(g, XA, YA) - np.interp(g, xa, ya)) ** 2))
    rB = np.sqrt(np.mean((np.interp(g, XB, YB) - np.interp(g, xb, yb)) ** 2))
    xc, yc = s['P2'][:, 0] / s['chord'], s['P2'][:, 1] / s['chord']
    print('p%s cut %-4s CAD chord %.2f r %.1f-%.1f r_mid %.2f Re %.0f | CAD camber max %+.2f%%@%.2f min %+.2f%%@%.2f | '
          'vis %.1f mm | rms A(R1) %.2f%% c, B(180 deg) %.2f%% c' % (nn, cut, s['chord'], *s['rr'], s['r_mid'], s['Re'],
          100*yc.max(), xc[np.argmax(yc)], 100*yc.min(), xc[np.argmin(yc)], vis, 100*rA, 100*rB))
