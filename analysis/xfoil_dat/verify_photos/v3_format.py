"""Verifier: format and order of every photo .dat against the FORMAT RULES (own code, no reuse of photo_cuts.py)."""
import glob, os, re, numpy as np
from shapely.geometry import LineString, LinearRing, Polygon
D = '/home/user/fan-impeller-cad/deliverables/xfoil_dat/photos'
num = re.compile(r'^-?\d+\.\d{6} -?\d+\.\d{6}$')
for f in sorted(glob.glob(D + '/*.dat')):
    raw = open(f, 'rb').read()
    issues = []
    if b'\r' in raw: issues.append('CR line endings')
    if raw.endswith(b'\n\n'): issues.append('trailing blank line')
    if not raw.endswith(b'\n'): issues.append('no final newline')
    lines = raw.decode().split('\n')
    if lines[-1] == '': lines = lines[:-1]
    name = lines[0]
    if re.match(r'^\s*\d', name): issues.append('name starts with digit')
    if len(name) > 48: issues.append('name > 48 chars (XFOIL NAME buffer)')
    bad = [l for l in lines[1:] if not num.match(l)]
    if bad: issues.append('non-%.6f lines: ' + repr(bad[:3]))
    P = np.array([[float(t) for t in l.split()] for l in lines[1:]])
    n = len(P)
    le = np.where((P[:, 0] == 0) & (P[:, 1] == 0))[0]
    if len(le) != 1: issues.append('LE (0,0) count %d' % len(le))
    i = le[0]
    U, L = P[:i + 1], P[i:]
    if not np.all(np.diff(U[:, 0]) < 0): issues.append('upper x not strictly decreasing at %s' % np.where(np.diff(U[:, 0]) >= 0)[0][:5])
    if not np.all(np.diff(L[:, 0]) > 0): issues.append('lower x not strictly increasing at %s' % np.where(np.diff(L[:, 0]) <= 0)[0][:5])
    dup = np.where(np.all(np.diff(P, axis=0) == 0, axis=1))[0]
    if len(dup): issues.append('consecutive duplicates at %s' % dup)
    closed = np.allclose(P[0], P[-1])
    ring = LinearRing(P[:-1] if closed else P)
    if not ring.is_simple: issues.append('self-intersecting')
    # upper above lower
    xx = np.linspace(1e-3, min(U[0, 0], L[-1, 0]) - 1e-3, 2000)
    yu = np.interp(xx, U[::-1, 0], U[::-1, 1]); yl = np.interp(xx, L[:, 0], L[:, 1])
    if np.any(yu <= yl): issues.append('upper not above lower')
    # chord definition: TE point = first point if closed else midpoint of the base; LE = farthest point from it
    TE = P[0] if closed else 0.5 * (P[0] + P[-1])
    d = np.linalg.norm(P - TE, axis=1); k = int(np.argmax(d))
    # spacing: ratio of end panels to mid panels on each surface
    def sp(S):
        ds = np.linalg.norm(np.diff(S, axis=0), axis=1)
        return ds[0], ds[len(ds)//2], ds[-1]
    su, sl = sp(U), sp(L)
    print(os.path.basename(f), '| name %r' % name, '| n %d (upper %d, lower %d)' % (n, len(U), len(L)),
          '| closed %s' % closed, '| TE pt %s gap %.4f' % (np.round(TE, 6), np.linalg.norm(P[0] - P[-1])),
          '| farthest-from-TE idx %d (LE idx %d) dist %.6f' % (k, i, d[k]),
          '| upper panels TE/mid/LE %.4f/%.4f/%.5f lower LE/mid/TE %.5f/%.4f/%.4f' % (su + sl),
          '| x range %.4f..%.4f' % (P[:, 0].min(), P[:, 0].max()),
          '| ISSUES: ' + ('; '.join(issues) if issues else 'none'))
