"""Verifier: thin-airfoil zero-lift angle of each .dat camber line vs XFOIL inviscid; TE-region slopes (photo 09 outlier)."""
import json, numpy as np, os
from shapely.geometry import LineString, Point
ROOT = '/home/user/fan-impeller-cad'
inv = {r['label']: r for r in json.load(open(ROOT + '/analysis/xfoil_dat/verify_photos/xfoil_ppar200.json'))}
pc = {r['photo']: r for r in json.load(open(ROOT + '/analysis/xfoil_dat/photo_cuts.json'))['photos']}
for nn, rec in sorted(pc.items()):
    P = np.array([[float(v) for v in l.split()] for l in open(ROOT + '/' + rec['file']).read().split('\n')[1:] if l.strip()])
    i = int(np.where((P[:, 0] == 0) & (P[:, 1] == 0))[0][0])
    up = LineString(P[:i + 1]); M = []
    for q in P[i:]:
        p = up.interpolate(up.project(Point(q))); M.append(0.5 * (q + np.array(p.coords[0])))
    M = np.array(M); M = M[np.argsort(M[:, 0])]
    # thin airfoil: alpha_L0 = -(1/pi) int_0^pi dy/dx (1 - cos th) dth, x = (1 - cos th)/2
    th = np.linspace(1e-4, np.pi - 1e-4, 4000); x = 0.5 * (1 - np.cos(th))
    y = np.interp(x, M[:, 0], M[:, 1]); dy = np.gradient(y, x)
    aL0 = -np.trapezoid(dy * (1 - np.cos(th)), th) / np.pi
    # slope of the camber line over the last 5 % and the first 5 %
    def slope(a, b):
        s = (M[:, 0] > a) & (M[:, 0] < b); return np.degrees(np.arctan(np.polyfit(M[s, 0], M[s, 1], 1)[0]))
    r = inv[nn]; cl0 = [c for a, c, *_ in []]
    print('p%s thin-airfoil alpha_L0 %+6.2f deg | XFOIL inviscid CL4 %.3f -> alpha_L0 ~ %+6.2f deg (2pi slope) | camber slope '
          'x 0.02-0.07 %+6.1f deg, 0.90-0.95 %+6.1f, 0.95-0.99 %+6.1f deg | camber at 0.95 %.4f, at 0.99 %.4f' % (
          nn, np.degrees(aL0), r['inv_CL4'], 4 - np.degrees(r['inv_CL4'] / (2 * np.pi)), slope(0.02, 0.07), slope(0.90, 0.95),
          slope(0.95, 0.99), np.interp(0.95, M[:, 0], M[:, 1]), np.interp(0.99, M[:, 0], M[:, 1])))
