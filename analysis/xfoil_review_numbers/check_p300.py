#!/usr/bin/env python3
"""Reviewer: 300-panel runs (A geometry, 4 sections) with A's gap cut and without; and where my A-rule polars were cut."""
import json, numpy as np, mystrip as ms
from compare_polars import mine, SEC_A, SEC_B
from headline_sens import mine_tab, headline, show, COLS, rotor_with, pick
A, RA = ms.load_A()
for case in ('base', 'baseq', 'pan', 'p300', 'n9', 'trip'):
    for i in SEC_A:
        m = mine('A', case, i)
        if m is None:
            continue
        a, cl, cd = pick(m['sol'])
        blk = ms.block(a, m['a_start'], 2.0)
        if len(blk) < len(a):
            g = np.diff(a); k = np.where(g > 2.0 + 1e-9)[0]
            print('A %-5s sec %3d: polar cut by the 2-deg rule: used %.2f..%.2f of %.2f..%.2f, gaps %s' % (
                case, i, a[blk][0], a[blk][-1], a[0], a[-1], [(float(a[j]), float(a[j + 1])) for j in k]))
p3 = [5, 125, 205, 235]
print('%-46s' % 'A geometry, sections 5/125/205/235' + ''.join(' %7s' % k for k in COLS))
out = {}
for gm in (2.0, 99.0):
    r0 = headline(rotor_with(A, p3, [mine_tab('A', 'base', i, 'small', gm) for i in p3]), 'high')
    show('* my 220 panels, gap rule %g' % gm, r0)
    for case in ('pan', 'p300'):
        o = headline(rotor_with(A, p3, [mine_tab('A', case, i, 'small', gm) for i in p3]), 'high')
        show('my %s, gap rule %g' % ('160 panels' if case == 'pan' else '300 panels', gm), o, r0)
        out['%s_gap%g' % (case, gm)] = dict(ref=r0, val=o)
json.dump(out, open('check_p300.json', 'w'), indent=1)
# convergence count by panel number
for b, secs, cases in (('A', p3, ('pan', 'base', 'p300')), ('B', [5, 125, 215, 225], ('base', 'pan', 'p300'))):
    for case in cases:
        n = c = 0
        for i in secs:
            for lv in ([None] if b == 'A' else ['lo', 'hi']):
                m = mine(b, case, i, lv)
                grid = [a for a in m['attempted'] if abs(a * 2 - round(a * 2)) < 1e-9]
                n += len(grid); c += sum(1 for a in grid if a in m['sol'])
        print('%s %-5s (npanel %d): 0.5-deg angles converged %d of %d (%.1f %%)' % (b, case, m['npanel'], c, n, 100 * c / n))
