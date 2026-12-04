#!/usr/bin/env python3
"""Reviewer: share of the prescribed-flow thrust that comes from the flat-plate model (angle outside the XFOIL range)."""
import json, os, numpy as np, mystrip as ms
A, RA = ms.load_A(); B, RB = ms.load_B()
PB = json.load(open(os.path.join(ms.AN, 'xfoil_b', 'polars_b.json')))['polars']
amin = np.array([min(q[0] for q in p['xfoil_points_used']['rows']) for p in RA['per_section']])
amax = np.array([max(q[0] for q in p['xfoil_points_used']['rows']) for p in RA['per_section']])
bmin = np.array([max(PB['n5_%03d_lo' % j]['alpha'][0], PB['n5_%03d_hi' % j]['alpha'][0]) for j in range(B.n)])
bmax = np.array([min(PB['n5_%03d_lo' % j]['alpha'][-1], PB['n5_%03d_hi' % j]['alpha'][-1]) for j in range(B.n)])
out = {}
for q in (0, 100, 175, 200, 300, 435):
    d = A.prescribed(q, detail=True); o = (d['alpha'] < amin) | (d['alpha'] > amax); w = np.abs(d['dT']) * A.dr
    e = B.prescribed(q, detail=True); o2 = (e['alpha'] < bmin) | (e['alpha'] > bmax); w2 = np.abs(e['dT']) * B.dr
    print('Q %3d CFM: A outside XFOIL range %.0f %% of |thrust| (%.0f %% of strips), alpha %.1f..%.1f | B %.0f %% (%.0f %% of strips), alpha %.1f..%.1f' % (
        q, 100*(w*o).sum()/w.sum(), 100*o.mean(), d['alpha'].min(), d['alpha'].max(), 100*(w2*o2).sum()/w2.sum(), 100*o2.mean(), e['alpha'].min(), e['alpha'].max()))
    out[q] = [float((w*o).sum()/w.sum()), float((w2*o2).sum()/w2.sum())]
print('A reports flat-plate share at 0 CFM:', RA['flat_plate_share'][0]); print('B reports:', RB['thrust_share_by_polar_source']['prescribed_0_cfm'])
json.dump(out, open('check_shares.json', 'w'), indent=1)
