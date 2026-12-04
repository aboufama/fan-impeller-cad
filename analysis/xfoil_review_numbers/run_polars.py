#!/usr/bin/env python3
"""Reviewer: re-run XFOIL on 12 sections of each builder, from the builders' coordinate files, with rxf.py.

    python3 run_polars.py            # all cases, 3 worker processes, restartable (finished polars are skipped)

Output: mypolars/<builder>_<case>_<section>[_lo|_hi].json
Cases (builder A coordinates: sections_a.json profile_x/y;  builder B: sections_b.npz prof_k)
    base   the builder's own settings (A: 220 panels, Re of A's polar file, -12..18 deg step 0.5;
           B: 160 panels, Re lo and hi of B's polar files, -14..20 deg step 0.25), Ncrit 5, free transition
    baseq  A only: the same on a 0.25-degree grid (covers A's quarter-degree second-pass points)
    pan    other panel count: A with 160 (B's choice), B with 220 (A's choice)
    p300   300 panels (four sections each)
    n9     Ncrit 9
    trip   XTR 0.05 0.05
"""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, 'tmp'), exist_ok=True)
os.environ['RXF_TMP'] = os.path.join(HERE, 'tmp')
sys.path.insert(0, HERE)
import rxf  # noqa: E402

AN = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'mypolars')
SEC_A = [0, 5, 35, 65, 95, 120, 125, 155, 185, 205, 230, 235]
SEC_B = [0, 5, 35, 75, 105, 125, 130, 155, 175, 215, 225, 247]
P300_A = [5, 125, 205, 235]
P300_B = [5, 125, 215, 225]
WORKERS = 3

_A = None
_B = None


def secA():
    global _A
    if _A is None:
        _A = json.load(open(os.path.join(AN, 'xfoil_a', 'sections_a.json')))['sections']
    return _A


def secB():
    global _B
    if _B is None:
        z = np.load(os.path.join(AN, 'xfoil_b', 'sections_b.npz'))
        _B = {k: np.array(z['prof_%d' % k]) for k in SEC_B}
    return _B


def jobs():
    J = []
    for i in SEC_A:
        J.append(('A', 'base', i, None, dict(npanel=220, ncrit=5.0, xtr=(1.0, 1.0)), (-12.0, 18.0, 0.5)))
    for k in SEC_B:
        for lv in ('lo', 'hi'):
            J.append(('B', 'base', k, lv, dict(npanel=160, ncrit=5.0, xtr=(1.0, 1.0)), (-14.0, 20.0, 0.25)))
    for i in SEC_A:
        J.append(('A', 'baseq', i, None, dict(npanel=220, ncrit=5.0, xtr=(1.0, 1.0)), (-12.0, 18.0, 0.25)))
        J.append(('A', 'n9', i, None, dict(npanel=220, ncrit=9.0, xtr=(1.0, 1.0)), (-12.0, 18.0, 0.5)))
        J.append(('A', 'trip', i, None, dict(npanel=220, ncrit=5.0, xtr=(0.05, 0.05)), (-12.0, 18.0, 0.5)))
        J.append(('A', 'pan', i, None, dict(npanel=160, ncrit=5.0, xtr=(1.0, 1.0)), (-12.0, 18.0, 0.5)))
    for k in SEC_B:
        for lv in ('lo', 'hi'):
            J.append(('B', 'n9', k, lv, dict(npanel=160, ncrit=9.0, xtr=(1.0, 1.0)), (-14.0, 20.0, 0.5)))
            J.append(('B', 'trip', k, lv, dict(npanel=160, ncrit=5.0, xtr=(0.05, 0.05)), (-14.0, 20.0, 0.5)))
            J.append(('B', 'pan', k, lv, dict(npanel=220, ncrit=5.0, xtr=(1.0, 1.0)), (-14.0, 20.0, 0.5)))
    for i in P300_A:
        J.append(('A', 'p300', i, None, dict(npanel=300, ncrit=5.0, xtr=(1.0, 1.0)), (-12.0, 18.0, 0.5)))
    for k in P300_B:
        for lv in ('lo', 'hi'):
            J.append(('B', 'p300', k, lv, dict(npanel=300, ncrit=5.0, xtr=(1.0, 1.0)), (-14.0, 20.0, 0.5)))
    return J


def fname(b, case, i, lv):
    return os.path.join(OUT, '%s_%s_%03d%s.json' % (b, case, i, '' if lv is None else '_' + lv))


def work(job):
    b, case, i, lv, kw, (alo, ahi, st) = job
    fn = fname(b, case, i, lv)
    if os.path.exists(fn):
        return fn, None
    if b == 'A':
        s = secA()[i]
        xy = list(zip(s['profile_x'], s['profile_y']))
        re_ = json.load(open(os.path.join(AN, 'xfoil_a', 'polars', 'base', 'sec_%03d.json' % i)))['Re']
        r = s['r']
    else:
        xy = [tuple(v) for v in secB()[i]]
        pb = json.load(open(os.path.join(AN, 'xfoil_b', 'polars', 'n5_%03d_%s.json' % (i, lv))))
        re_ = pb['Re']
        r = pb['r_mm']
    p = rxf.polar(xy, re_, alo, ahi, st, budget_s=360.0, **kw)
    p.update(builder=b, case=case, section=i, level=lv, r_mm=r, grid=[alo, ahi, st])
    tmp = fn + '.tmp'
    json.dump(p, open(tmp, 'w'))
    os.replace(tmp, fn)
    nc = len(set(q['alpha'] for q in p['points'] if q['conv']))
    na = len(set(q['alpha'] for q in p['points']))
    return fn, (nc, na, p['seconds'], p['hangs'], p['processes'])


def main():
    import multiprocessing as mp
    os.makedirs(OUT, exist_ok=True)
    J = [j for j in jobs() if not os.path.exists(fname(*j[:4]))]
    only = [a for a in sys.argv[1:]]
    if only:
        J = [j for j in J if j[1] in only or (j[0] + ':' + j[1]) in only]
    print(len(J), 'polars to run', flush=True)
    t0 = time.time()
    with mp.Pool(WORKERS) as pool:
        for n, (fn, info) in enumerate(pool.imap_unordered(work, J, chunksize=1)):
            if info:
                print('[%d/%d %5.0fs] %s: angles converged %d of %d, %.0f s, hangs %d, processes %d' % (
                    n + 1, len(J), time.time() - t0, os.path.basename(fn), *info), flush=True)


if __name__ == '__main__':
    main()
