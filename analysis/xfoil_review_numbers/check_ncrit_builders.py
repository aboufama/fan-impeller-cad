#!/usr/bin/env python3
"""Reviewer: the builders' own Ncrit-9 and tripped polars (every tenth section) through my assembly.
For A: with A's cut at gaps > 2 deg and without the cut, to separate 'missing data' from 'physics'."""
import json, os, numpy as np, mystrip as ms
from headline_sens import headline, show, COLS, rotor_with
AN = ms.AN
A, RA = ms.load_A(); B, RB = ms.load_B()
PB = json.load(open(os.path.join(AN, 'xfoil_b', 'polars_b.json')))['polars']

def tabA(case, i, gap_max):
    p = json.load(open(os.path.join(AN, 'xfoil_a', 'polars', case, 'sec_%03d.json' % i)))
    best = {}
    for q in p['points']:
        if not q['conv']:
            continue
        a = round(q['alpha'] * 4) / 4
        rank = 2 if q['march'] == 'top' else (1 if q['march'].startswith('refine') else 0)
        if a not in best or rank < best[a][0]:
            best[a] = (rank, q['cl'], q['cd'])
    a = np.array(sorted(best)); blk = ms.block(a, p.get('alpha_start'), gap_max)
    CL, CD, _ = ms.tab_A(a[blk], [best[x][1] for x in a[blk]], [best[x][2] for x in a[blk]])
    return (CL[None], CD[None]), len(a) - len(blk), p.get('alpha_start')

tenthA = list(range(5, 240, 10))
out = {}
print('%-46s' % 'A, every tenth section (24)' + ''.join(' %7s' % k for k in COLS))
for gm in (2.0, 99.0):
    ref = None
    for case in ('base', 'n9', 'trip', 're08', 'lecirc'):
        T = [tabA(case, i, gm) for i in tenthA]
        h = headline(rotor_with(A, tenthA, [t[0] for t in T]), 'high')
        lab = '%s, gap rule %s (pts cut %d, no start %d)' % (case, '2 deg' if gm == 2 else 'none', sum(t[1] for t in T), sum(t[2] is None for t in T))
        show(('* ' if case == 'base' else '') + lab, h, ref)
        if case == 'base':
            ref = h
        out['A_%s_gap%g' % (case, gm)] = h
tenthB = list(range(5, 260, 10))
def tabB(case, k):
    t = [ms.tab_B(PB['%s_%03d_%s' % (case, k, lv)]['alpha'], PB['%s_%03d_%s' % (case, k, lv)]['cl'], PB['%s_%03d_%s' % (case, k, lv)]['cd'])[:2] for lv in ('lo', 'hi')]
    return np.array([t[0][0], t[1][0]]), np.array([t[0][1], t[1][1]])
print('%-46s' % 'B, every tenth section (26)' + ''.join(' %7s' % k for k in COLS))
ref = None
for case in ('n5', 'n9', 'turb'):
    h = headline(rotor_with(B, tenthB, [tabB(case, k) for k in tenthB]), 'low')
    show(('* ' if case == 'n5' else '') + case, h, ref)
    if case == 'n5':
        ref = h
    out['B_' + case] = h
json.dump(out, open('check_ncrit_builders.json', 'w'), indent=1)
