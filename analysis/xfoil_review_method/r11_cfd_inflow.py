#!/usr/bin/env python3
"""Reviewer: the comparison with the CFD inflow, recomputed with my own strip code (r06_strip.Strips.cfd) and
both builders' polars, for three choices of "velocity at the blade": mean of the two planes (what both builders
did), the plane above the blades only, the plane below only.  Thrust by radial band against the CFD blade force.
Also: where the blade sits in z relative to the two planes, and the flow through the bladed annulus on each plane.
Output: review_cfd_inflow.json"""
import json, math, os, sys
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import r06_strip as S
CFD = S.CFD
bf = CFD['blade_force_per_radius']; rc = np.array(bf['r_mm']); fz = np.array(bf['dFz_dr']); mz = -np.array(bf['dMz_dr'])
BANDS = ((39.9, 55), (55, 70), (70, 85), (85, 95), (95, 105.4))
out = {'cfd_bands_thrust_N': [float(fz[(rc >= lo) & (rc < hi)].sum() * 1e-3) for lo, hi in BANDS],
       'cfd_bands_torque_Nm': [float(mz[(rc >= lo) & (rc < hi)].sum() * 1e-3) for lo, hi in BANDS],
       'cfd_total_thrust_N': float(fz.sum() * 1e-3), 'cfd_total_torque_Nm': float(mz.sum() * 1e-3), 'bands_mm': BANDS}
for nm, st in (('A', S.strips_A()), ('B', S.strips_B())):
    out[nm] = {}
    for mode in ('mean', 'above', 'below'):
        c = st.cfd(mode)
        r_mm = st.r * 1e3
        bt = [float((c['dT'] * st.dr)[(r_mm >= lo) & (r_mm < hi)].sum()) for lo, hi in BANDS]
        bm = [float((c['dM'] * st.dr)[(r_mm >= lo) & (r_mm < hi)].sum()) for lo, hi in BANDS]
        neg = st.r[c['va'] < 0]
        out[nm][mode] = dict(thrust_N=c['thrust_N'], torque_Nm=c['torque_Nm'], flow_bladed_annulus_cfm=c['flow_cfm'],
                             bands_thrust_N=bt, bands_torque_Nm=bm,
                             reversed_from_r_mm=float(neg.min() * 1e3) if len(neg) else None,
                             alpha_at_60_75_90_100mm=[float(np.interp(x, r_mm, c['alpha'])) for x in (60, 75, 90, 100)],
                             cl_at_60_75_90_100mm=[float(np.interp(x, r_mm, c['cl'])) for x in (60, 75, 90, 100)])
        print(nm, mode, 'T %.3f M %.4f flow %.1f | bands T' % (c['thrust_N'], c['torque_Nm'], c['flow_cfm']),
              ' '.join('%.3f' % v for v in bt), '| alpha', ' '.join('%.1f' % v for v in out[nm][mode]['alpha_at_60_75_90_100mm']))
print('CFD bands T', ' '.join('%.3f' % v for v in out['cfd_bands_thrust_N']), 'total', out['cfd_total_thrust_N'])
# z-extent of the blade sections (builder B's table: le_z, te_z) against the two planes
B = json.load(open(os.path.join(HERE, '..', 'xfoil_b', 'sections_b.json')))['sections']
zt = [(s['r_mm'], s['le_z_mm'], s['te_z_mm']) for s in B if abs(s['r_mm'] - round(s['r_mm'] / 10) * 10) < 0.13]
out['blade_z_extent'] = [dict(r_mm=a, z_le=b, z_te=c, gap_to_plane_above_mm=4.0 - b, gap_to_plane_below_mm=c + 39.0) for a, b, c in zt]
for o in out['blade_z_extent']:
    print(o)
json.dump(out, open(os.path.join(HERE, 'review_cfd_inflow.json'), 'w'), indent=1)
