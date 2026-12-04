#!/usr/bin/env python3
"""Reviewer: spot check that the builders' sensitivity polars were really run with the stated transition settings
(Ncrit 9; forced transition at 5 % chord on both sides), by re-running one section of each with my own runner,
and that the stored transition locations of the tripped polars are at or ahead of 5 % chord.
Output: review_spot.json"""
import json, math, os, sys
import numpy as np
from multiprocessing import Pool
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import r03_xf as X
DA = os.path.join(HERE, '..', 'xfoil_a'); DB = os.path.join(HERE, '..', 'xfoil_b')
A = json.load(open(os.path.join(DA, 'sections_a.json')))['sections']
BZ = np.load(os.path.join(DB, 'sections_b.npz'))
PB = json.load(open(os.path.join(DB, 'polars_b.json')))['polars']
IA, KB = 125, 125


def job(a):
    tag, coords, re_, npanel, ncrit, xtr, alphas = a
    res, info = X.run(coords, alphas, re_=re_, ncrit=ncrit, xtr=xtr, npanel=npanel, timeout=200)
    return tag, [(r['alpha'], r['cl'], r['cd'], r['conv']) for r in res]


def main():
    jobs = []
    stored = {}
    sa = A[IA]; xa = np.c_[sa['profile_x'], sa['profile_y']]
    for case, ncrit, xtr in (('n9', 9.0, None), ('trip', 5.0, (0.05, 0.05))):
        p = json.load(open(os.path.join(DA, 'polars', case, 'sec_%03d.json' % IA)))
        a0 = p['alpha_start']
        al = [round(a0 + 0.5 * k, 3) for k in range(0, 13)]
        jobs.append(('A_' + case, xa, p['Re'], p['npanel'], ncrit, xtr, al))
        st = {}
        for q in p['points']:
            if q['conv'] and q['march'] in ('start', 'up'):
                st[round(q['alpha'], 3)] = (q['cl'], q['cd'], q.get('xtr_top'), q.get('xtr_bot'))
        stored['A_' + case] = st
        print('A', case, 'stored ncrit', p['ncrit'], 'xtr', p['xtr'], 'start', a0)
    xb = np.array(BZ['prof_%d' % KB])
    for case, ncrit, xtr in (('n9', 9.0, None), ('turb', 5.0, (0.05, 0.05))):
        p = PB['%s_%03d_lo' % (case, KB)]
        a0 = p['start']
        al = [round(a0 + 0.25 * k, 3) for k in range(0, 25)]
        jobs.append(('B_' + case, xb, p['Re'], p['npanel'], ncrit, xtr, al))
        stored['B_' + case] = {round(a, 3): (cl, cd, xt, xb_) for a, cl, cd, xt, xb_ in
                               zip(p['alpha'], p['cl'], p['cd'], p['xtr_top'], p['xtr_bot'])}
        print('B', case, 'stored ncrit', p['ncrit'], 'xtr', p['xtr'], 'start', a0)
    out = {}
    with Pool(3) as pool:
        for tag, res in pool.imap_unordered(job, jobs):
            st = stored[tag]; n = 0; ok = 0; dmax = 0.0
            for a, cl, cd, conv in res:
                if conv and round(a, 3) in st:
                    n += 1; d = abs(cl - st[round(a, 3)][0]); ok += d < 0.01; dmax = max(dmax, d)
            out[tag] = dict(common_converged_points=n, within_0p01_in_cl=ok, max_abs_dcl=dmax)
            print(tag, out[tag], flush=True)
    # stored transition locations of the tripped cases
    for nm, case_dir in (('A_trip', None), ('B_turb', None)):
        if nm == 'A_trip':
            xt = []
            for i in range(5, len(A), 10):
                p = json.load(open(os.path.join(DA, 'polars', 'trip', 'sec_%03d.json' % i)))
                xt += [max(q['xtr_top'], q['xtr_bot']) for q in p['points'] if q['conv'] and q.get('xtr_top') is not None]
        else:
            xt = []
            for k, p in PB.items():
                if k.startswith('turb_'):
                    xt += [max(a, b) for a, b in zip(p['xtr_top'], p['xtr_bot'])]
        out[nm + '_stored_transition'] = dict(points=len(xt), max_xtr=float(max(xt)), share_at_or_ahead_of_0p0501=float(np.mean(np.array(xt) <= 0.0501)))
        print(nm, out[nm + '_stored_transition'])
    json.dump(out, open(os.path.join(HERE, 'review_spot.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
