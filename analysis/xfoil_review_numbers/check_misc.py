#!/usr/bin/env python3
"""Reviewer: small checks -- uncovered tip ring in A, thick root sections in B, uniform-flow crossings."""
import json, math, numpy as np, mystrip as ms
A, RA = ms.load_A(); B, RB = ms.load_B()
out = {}
# (i) A's strips end 0.52 mm inside the tip: annulus area covered, and what B's strips carry outside r = 104.88 mm
r_out = A.r[-1] + A.dr[-1] / 2; r_in = A.r[0] - A.dr[0] / 2
area = math.pi * (r_out ** 2 - r_in ** 2)
print('A strips cover %.3f..%.3f mm: area %.5f m2 = %.2f %% of 0.0299 m2' % (r_in * 1e3, r_out * 1e3, area, 100 * area / ms.A_ANN))
for kp in (0.5, 1.18, 2.0):
    o = B.operating(kp, pick='low', detail=True)
    m = B.r > r_out
    q = float((o['va'] * 2 * np.pi * B.r * B.dr)[m].sum() * ms.CFM); t = float((o['dT'] * B.dr)[m].sum())
    print('   k_p %.2f: B\'s strips outside r = %.2f mm carry %.2f CFM (%.2f %% of B\'s flow) and %+.4f N' % (kp, r_out * 1e3, q, 100 * q / o['cfm'], t))
    out['tip_ring_kp%g' % kp] = [q, t]
# (ii) B: sections whose profile is thicker than the plate (root fillet) or shorter (tip rounding)
S = json.load(open(ms.AN + '/xfoil_b/sections_b.json'))['sections']
thick = [(s['i'], round(s['r_mm'], 2), round(s['thickness_mm'], 2), round(s['t_over_c'], 4)) for s in S if s['thickness_mm'] > 2.2]
print('B sections with thickness > 2.2 mm:', thick)
print('B sections with a note:', [(s['i'], s.get('note')) for s in S if s.get('note')][:12], '... total', sum(1 for s in S if s.get('note')))
print('B last sections: ', [(s['i'], round(s['r_mm'], 2), round(s['chord_mm'], 1), round(s['thickness_mm'], 2), round(s['t_over_c'], 3)) for s in S[-6:]])
# (iii) uniform-flow crossings
for name, M, R in (('A', A, RA), ('B', B, RB)):
    qs = np.arange(0, 400.01, 0.5); T = np.array([M.prescribed(q)[0] for q in qs])
    for kp in (0.5, 1.18, 2.0):
        need = ms.RHO * kp * (qs / ms.CFM / ms.A_ANN) ** 2 * ms.A_ANN
        d = T - need; k = np.where((d[:-1] > 0) & (d[1:] <= 0))[0][0]
        qc = qs[k] + 0.5 * d[k] / (d[k] - d[k + 1])
        if name == 'A':
            rep = [o for o in R['operating_points'] if abs(o['k_p'] - kp) < 1e-6][0]['uniform_flow_intersection_cfm']
        else:
            rep = [o for o in R['uniform_flow_crossings'] if abs(o['k_p'] - kp) < 1e-6][0]['cfm']
        print('%s uniform-flow crossing k_p %.2f: mine %.1f CFM (T %.3f N), reported %.1f' % (name, kp, qc, np.interp(qc, qs, T), rep))
        out['%s_cross_%g' % (name, kp)] = [float(qc), float(rep)]
json.dump(out, open('check_misc.json', 'w'), indent=1)
