"""Verifier: fidelity of every photo .dat to its pNN.json camber line and thickness.
Expected (R1 mapping stated by the builder): visible frame X = 1 - x_norm, Y = +y_norm; the .dat frame puts the TE base
midpoint at the camber end (X=1) and the LE at the far point of the LE semicircle, (-r, 0), r = t / (2 vis_mm), so
x_dat = (X + r)/(1 + r), y_dat = Y/(1 + r).  Own implementation: camber recovered from the .dat as midpoints between
each lower point and its nearest point on the upper polyline; thickness = that distance."""
import json, numpy as np, glob, os
from scipy.interpolate import CubicSpline
from shapely.geometry import LineString, Point
ROOT = '/home/user/fan-impeller-cad'
pc = {r['photo']: r for r in json.load(open(ROOT + '/analysis/xfoil_dat/photo_cuts.json'))['photos']}
def load(f):
    L = open(f).read().split('\n')
    return np.array([[float(t) for t in l.split()] for l in L[1:] if l.strip()])
out = {}
for nn, rec in sorted(pc.items()):
    d = json.load(open(ROOT + '/work/profiles/p%s.json' % nn))
    cam = np.array(d['normalised']['camber_norm'], float)
    vis_mm = d['normalised']['chord_px'] / d['scale']['px_per_mm_estimate']
    t_json = d['scale'].get('blade_thickness_mm')
    t_used = rec['thickness_mm']
    r = t_used / (2 * vis_mm)
    X, Y = 1 - cam[::-1, 0], cam[::-1, 1]
    cs = CubicSpline(X, Y)
    P = load(ROOT + '/' + rec['file'])
    i = int(np.where((P[:, 0] == 0) & (P[:, 1] == 0))[0][0])
    U, Lw = P[:i + 1], P[i:]
    up = LineString(U)
    mids, th = [], []
    for q in Lw:
        p = up.interpolate(up.project(Point(q)))
        mids.append(0.5 * (q + np.array(p.coords[0]))); th.append(Point(q).distance(p))
    mids, th = np.array(mids), np.array(th)
    sel = (mids[:, 0] > 3 * r) & (mids[:, 0] < 0.97)
    xd, yd = mids[sel, 0], mids[sel, 1]
    Xv = xd * (1 + r) - r                       # back to visible frame
    y_exp = cs(Xv) / (1 + r)
    err = yd - y_exp
    # thickness in mm: dat thickness * dat chord in mm (vis_mm*(1+r))
    t_dat_mm = np.median(th[sel]) * vis_mm * (1 + r)
    out[nn] = dict(rms=float(np.sqrt(np.mean(err**2))), maxabs=float(np.abs(err).max()), t_dat_mm=float(t_dat_mm))
    # camber extrema in dat frame
    print('p%s %-22s camber err rms %.4f%% max %.4f%% c | thickness .dat %.3f mm, used %.3f, pNN.json %s, CAD %.3f | '
          'max camber .dat %.2f%% at x %.3f (json %.2f%% at x_norm %.3f -> x_dat %.3f)' % (
        nn, os.path.basename(rec['file']), 100*out[nn]['rms'], 100*out[nn]['maxabs'], t_dat_mm, t_used, t_json,
        rec['thickness_cad_mm'], 100*yd.max(), xd[np.argmax(yd)], 100*cam[:,1].max(), cam[np.argmax(cam[:,1]),0],
        (1 - cam[np.argmax(cam[:,1]),0] + r)/(1+r)))
