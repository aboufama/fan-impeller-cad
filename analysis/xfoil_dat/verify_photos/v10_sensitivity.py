"""Verifier: XFOIL sensitivity to the unsettled free-end (TE) zones: photo 09 with p09.json alternative centre line A,
photo 07 with normalised_excluding_free_end_zone. Outlines built with the v5 rebuild method (R1 mapping, blunt TE)."""
import json, os, re, shutil, subprocess, tempfile, numpy as np
from scipy.interpolate import make_interp_spline
ROOT = '/home/user/fan-impeller-cad'; V = ROOT + '/analysis/xfoil_dat/verify_photos'
def outline(cam, tau):
    X = 1 - cam[::-1, 0]; Y = cam[::-1, 1]; X[0], X[-1] = 0, 1
    o = np.argsort(X); X, Y = X[o], Y[o]; keep = np.r_[True, np.diff(X) > 1e-9]; X, Y = X[keep], Y[keep]
    sp = make_interp_spline(X, Y, k=3, bc_type='natural')
    u = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 4001)))
    C = np.column_stack([u, sp(u)]); T = np.column_stack([np.ones_like(u), sp.derivative()(u)])
    T /= np.linalg.norm(T, axis=1)[:, None]; N = np.column_stack([-T[:, 1], T[:, 0]]); r = tau / 2
    a0 = np.arctan2(N[0, 1], N[0, 0]); ph = np.linspace(0, np.pi, 801)[1:-1]
    cap = C[0] + r * np.column_stack([np.cos(a0 + ph), np.sin(a0 + ph)])
    up, lo = C + r * N, C - r * N
    TE = 0.5 * (up[-1] + lo[-1]); allp = np.vstack([up[::-1], cap, lo])
    k = np.argmax(np.linalg.norm(allp - TE, axis=1)); LE = allp[k]
    ex = (TE - LE) / np.linalg.norm(TE - LE); ey = np.array([-ex[1], ex[0]])
    Q = np.column_stack([(allp - LE) @ ex, (allp - LE) @ ey]) / np.linalg.norm(TE - LE); Q[k] = 0
    def rs(P, n=100):
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = s[-1] * 0.5 * (1 - np.cos(np.linspace(0, np.pi, n + 1)))
        return np.column_stack([np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])])
    U = rs(Q[:k + 1]); L = rs(Q[k:]); U[-1] = 0; L[0] = 0
    return np.vstack([U, L[1:]])
def xf(P, Re):
    w = tempfile.mkdtemp(prefix='vsen_')
    with open(w + '/a.dat', 'w') as f:
        f.write('sens\n' + '\n'.join('%.6f %.6f' % tuple(p) for p in P) + '\n')
    cmd = ['PLOP', 'G F', '', 'LOAD a.dat', 'PPAR', 'N 200', '', '', 'PANE', 'OPER', 'PACC', 'i.pol', '', 'ASEQ -4 12 1', 'PACC',
           'VPAR', 'N 5', '', 'VISC %.0f' % Re, 'ITER 200', 'PACC', 'v.pol', '', 'ASEQ -4 12 0.5', 'PACC', '', 'QUIT', '']
    env = dict(os.environ, LD_PRELOAD=ROOT + '/analysis/xfoil_b/nofpe.so'); env.pop('DISPLAY', None)
    subprocess.run(['timeout', '-s', 'KILL', '600', '/usr/bin/xfoil'], input='\n'.join(cmd).encode(), cwd=w, env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    def pol(fn):
        R, go = [], False
        for l in open(w + '/' + fn):
            if l.strip().startswith('----'): go = True; continue
            if go and l.strip(): R.append([float(t) for t in l.split()[:3]])
        return np.array(R).reshape(-1, 3)
    I, Vp = pol('i.pol'), pol('v.pol'); shutil.rmtree(w, ignore_errors=True)
    i4 = I[np.abs(I[:, 0] - 4) < 1e-6, 1]; v4 = Vp[np.abs(Vp[:, 0] - 4) < 1e-6, 1]
    return dict(inv_CL4=float(i4[0]) if len(i4) else None, inv_CL0=float(I[np.abs(I[:, 0]) < 1e-6, 1][0]),
                conv=len(Vp), CL4=float(v4[0]) if len(v4) else None, CLmax=float(Vp[:, 1].max()), CDmin=float(Vp[:, 2].min()))
pc = {r['photo']: r for r in json.load(open(ROOT + '/analysis/xfoil_dat/photo_cuts.json'))['photos']}
d9 = json.load(open(ROOT + '/work/profiles/p09.json')); d7 = json.load(open(ROOT + '/work/profiles/p07.json'))
camA = np.load(V + '/p09_altA_camber.npy')
cases = [('09 as delivered (primary trace)', np.array(d9['normalised']['camber_norm']), pc['09']['t_over_visible_chord'], pc['09']['reynolds']['Re']),
         ('09 alt centre line A', camA[::3], pc['09']['t_over_visible_chord'], pc['09']['reynolds']['Re']),
         ('07 as delivered (with free-end zone)', np.array(d7['normalised']['camber_norm']), pc['07']['t_over_visible_chord'], pc['07']['reynolds']['Re']),
         ('07 excluding free-end zone', np.array(d7['normalised_excluding_free_end_zone']['camber_norm']),
          2.06 / (d7['normalised_excluding_free_end_zone']['chord_px'] / 7.26), pc['07']['reynolds']['Re'])]
for name, cam, tau, Re in cases:
    r = xf(outline(cam, tau), Re)
    print('%-38s inv CL0 %.3f CL4 %.3f | visc conv %d/33 CL4 %s CLmax %.3f CDmin %.4f' % (name, r['inv_CL0'], r['inv_CL4'], r['conv'], r['CL4'], r['CLmax'], r['CDmin']))
