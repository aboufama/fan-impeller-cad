"""Verifier: independent rebuild of two .dat outlines (07, 12) from pNN.json and comparison with the delivered files."""
import json, numpy as np
from scipy.interpolate import make_interp_spline
from shapely.geometry import LineString, Point
ROOT = '/home/user/fan-impeller-cad'
def rebuild(nn, t_mm):
    d = json.load(open(ROOT + '/work/profiles/p%s.json' % nn))
    cam = np.array(d['normalised']['camber_norm'], float)
    vis = d['normalised']['chord_px'] / d['scale']['px_per_mm_estimate']
    X = 1 - cam[::-1, 0]; Y = cam[::-1, 1]          # R1: free end -> TE (x=1), +y_norm -> +Z (upper)
    X[0], X[-1] = 0.0, 1.0
    sp = make_interp_spline(X, Y, k=3, bc_type='natural')
    u = np.linspace(0, 1, 20001)
    C = np.column_stack([u, sp(u)]); dy = sp.derivative()(u)
    T = np.column_stack([np.ones_like(u), dy]); T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.column_stack([-T[:, 1], T[:, 0]])
    r = t_mm / vis / 2
    up = C + r * N; lo = C - r * N
    ph = np.linspace(0, np.pi, 2001)
    a0 = np.arctan2(N[0, 1], N[0, 0])
    cap = C[0] + r * np.column_stack([np.cos(a0 + ph), np.sin(a0 + ph)])
    outline = np.vstack([up[::-1], cap, lo])
    TE = 0.5 * (up[-1] + lo[-1])
    k = np.argmax(np.linalg.norm(outline - TE, axis=1)); LE = outline[k]
    ex = (TE - LE) / np.linalg.norm(TE - LE); ey = np.array([-ex[1], ex[0]])
    Q = np.column_stack([(outline - LE) @ ex, (outline - LE) @ ey]) / np.linalg.norm(TE - LE)
    return Q
for nn, f, t in [('07', 'photo07_cut_3-4.dat', 2.06), ('12', 'photo12_cut_root.dat', 1.25)]:
    Q = rebuild(nn, t)
    P = np.array([[float(v) for v in l.split()] for l in open(ROOT + '/deliverables/xfoil_dat/photos/' + f).read().split('\n')[1:] if l.strip()])
    mine = LineString(Q); theirs = LineString(P)
    d1 = np.array([mine.distance(Point(p)) for p in P])
    d2 = np.array([theirs.distance(Point(q)) for q in Q[::20]])
    print('p%s: delivered points to my outline max %.5f rms %.5f | my outline to delivered polyline max %.5f (chord units); '
          'first pt %s vs mine %s; last pt %s vs mine %s' % (nn, d1.max(), np.sqrt(np.mean(d1**2)), d2.max(),
          P[0].round(5), Q[0].round(5), P[-1].round(5), Q[-1].round(5)))
