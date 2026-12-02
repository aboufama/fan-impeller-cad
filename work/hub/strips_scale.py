"""Independent scale cross-check: 10 mm cut pitch of the laid-out strips in photos 02/05, back-projected with the jointly fitted cameras
onto a bench plane assumed perpendicular to the fan axis (fan standing on its 4 remaining blades)."""
import numpy as np, json, pickle, sys
from fitlib import *
def strips02():
    s = json.load(open(f'{W}/scene02/strips.json')); out = []
    for pr in s['cut_pitch']['pairs']:
        at = np.array([st['at'] for st in pr['stations']], float); w = np.array([st['width_px'] for st in pr['stations']])
        d = at[-1] - at[0]; d /= np.linalg.norm(d); n = np.array([-d[1], d[0]])
        out.append((at - 0.5 * w[:, None] * n, at + 0.5 * w[:, None] * n))
    return out
def strips05():
    s = json.load(open(f'{W}/scene05/strips.json')); b = s['bands']; keys = ['12', '23', '34', '45', '56', '67']; out = []
    polys = [np.array(b[k]['centre_polyline'], float) for k in keys]
    for i in range(5):
        A, B = polys[i], polys[i + 1]
        u0, u1 = max(A[:, 0].min(), B[:, 0].min()) + 5, min(A[:, 0].max(), B[:, 0].max()) - 5
        us = np.linspace(u0, u1, 7)[1:-1]
        pa = np.stack([us, np.interp(us, A[:, 0], A[:, 1])], 1)
        # foot of perpendicular on B (local line fit of B)
        k, c = np.polyfit(B[:, 0], B[:, 1], 1); d = np.array([1, k]) / np.hypot(1, k); n = np.array([-d[1], d[0]])
        dist = (pa - np.array([0, c])) @ n
        out.append((pa, pa - dist[:, None] * n))
    return out
def pitch_units(cam, pairs, zplane):
    res = []
    for a, b in pairs:
        A = cam.backproj_plane(a, zplane); B = cam.backproj_plane(b, zplane)
        res.append(np.linalg.norm(A - B, axis=1).mean())
    return np.array(res)
if __name__ == '__main__':
    for fn in sys.argv[1:]:
        sol = pickle.load(open(fn, 'rb')); g = sol['g']
        for p, pairs in (('02', strips02()), ('05', strips05())):
            row = []
            for gap in (0, 4, 8):          # bench below hub rim (model units ~ mm)
                for hs in (0, 3):          # strip cut-edge height above bench
                    pu = pitch_units(sol['cams'][p], pairs, g['z_bot'] - gap + hs)
                    row.append((gap, hs, pu.mean()))
            pu = pitch_units(sol['cams'][p], pairs, g['z_bot'] - 4 + 1.5)
            print('%-22s %s pitches(units) %s mean %.3f -> mm/unit if as-laid pitch = 10.0: %.4f ; = 9.5: %.4f ; = 9.0: %.4f | mean pitch over (gap,h): %s' % (
                fn, p, np.round(pu, 2), pu.mean(), 10 / pu.mean(), 9.5 / pu.mean(), 9.0 / pu.mean(), ' '.join('(%d,%d):%.3f' % r for r in row)))
