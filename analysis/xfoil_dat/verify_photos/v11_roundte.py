"""Verifier: closed round-TE control (as-built TE cap, first point = last point) for photos 07 and 12, own construction."""
import json, os, shutil, subprocess, tempfile, numpy as np
from scipy.interpolate import CubicSpline
from concurrent.futures import ThreadPoolExecutor
ROOT = '/home/user/fan-impeller-cad'
pc = {r['photo']: r for r in json.load(open(ROOT + '/analysis/xfoil_dat/photo_cuts.json'))['photos']}
def closed(nn):
    d = json.load(open(ROOT + '/work/profiles/p%s.json' % nn)); cam = np.array(d['normalised']['camber_norm'])
    X = 1 - cam[::-1, 0]; Y = cam[::-1, 1]; X[0], X[-1] = 0, 1
    cs = CubicSpline(X, Y); u = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 4001)))
    C = np.column_stack([u, cs(u)]); T = np.column_stack([np.ones_like(u), cs(u, 1)]); T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.column_stack([-T[:, 1], T[:, 0]]); r = pc[nn]['t_over_visible_chord'] / 2
    ph = np.linspace(0, np.pi, 801)[1:-1]
    a0 = np.arctan2(N[0, 1], N[0, 0]); le = C[0] + r * np.column_stack([np.cos(a0 + ph), np.sin(a0 + ph)])
    a1 = np.arctan2(-N[-1, 1], -N[-1, 0]); te = C[-1] + r * np.column_stack([np.cos(a1 + ph), np.sin(a1 + ph)])
    loop = np.vstack([(C + r * N)[::-1], le, C - r * N, te])
    # TE = loop point farthest from LE and vice versa (iterate)
    iT = len(loop) - len(te) // 2
    for _ in range(10):
        iL = np.argmax(np.linalg.norm(loop - loop[iT], axis=1)); iT2 = np.argmax(np.linalg.norm(loop - loop[iL], axis=1))
        if iT2 == iT: break
        iT = iT2
    loop = np.roll(loop, -iT, axis=0); iL = np.argmax(np.linalg.norm(loop - loop[0], axis=1))
    TEp, LEp = loop[0], loop[iL]; ex = (TEp - LEp) / np.linalg.norm(TEp - LEp); ey = np.array([-ex[1], ex[0]])
    Q = np.column_stack([(loop - LEp) @ ex, (loop - LEp) @ ey]) / np.linalg.norm(TEp - LEp)
    def rs(P, n=100):
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = s[-1] * 0.5 * (1 - np.cos(np.linspace(0, np.pi, n + 1)))
        return np.column_stack([np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])])
    U = rs(Q[:iL + 1]); L = rs(np.vstack([Q[iL:], Q[:1]])); U[0] = [1, 0]; U[-1] = 0; L[0] = 0; L[-1] = [1, 0]
    return np.vstack([U, L[1:]])
def run(nn):
    P = closed(nn); w = tempfile.mkdtemp(prefix='vrte_')
    open(w + '/a.dat', 'w').write('rte\n' + '\n'.join('%.6f %.6f' % tuple(p) for p in P) + '\n')
    cmd = ['PLOP', 'G F', '', 'LOAD a.dat', 'PANE', 'OPER', 'PACC', 'i.pol', '', 'ASEQ -4 12 1', 'PACC', 'VPAR', 'N 5', '',
           'VISC %.0f' % pc[nn]['reynolds']['Re'], 'ITER 200', 'PACC', 'v.pol', '', 'ASEQ -4 12 0.5', 'PACC', '', 'QUIT', '']
    env = dict(os.environ, LD_PRELOAD=ROOT + '/analysis/xfoil_b/nofpe.so'); env.pop('DISPLAY', None)
    pr = subprocess.run(['timeout', '-s', 'KILL', '600', '/usr/bin/xfoil'], input='\n'.join(cmd).encode(), cwd=w, env=env,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = pr.stdout.decode('latin1')
    def n(fn):
        if not os.path.exists(w + '/' + fn): return 0, None
        L = [l for l in open(w + '/' + fn)]; k = [i for i, l in enumerate(L) if l.strip().startswith('----')]
        rows = [l.split() for l in L[k[0] + 1:] if l.strip()] if k else []
        c4 = [float(r[1]) for r in rows if abs(float(r[0]) - 4) < 1e-6]
        return len(rows), (c4[0] if c4 else None)
    res = (nn, pr.returncode, 'Sharp' in out, n('i.pol'), n('v.pol'), out.count('Convergence failed'))
    shutil.rmtree(w, ignore_errors=True); return res
with ThreadPoolExecutor(2) as ex:
    for nn, rc, sharp, inv, vis, nf in ex.map(run, ['07', '12']):
        print('p%s closed round TE: rc %s, XFOIL says sharp TE %s, inviscid %d pts CL4 %s, viscous converged %d/33 CL4 %s, conv-failed msgs %d' % (nn, rc, sharp, inv[0], inv[1], vis[0], vis[1], nf))
