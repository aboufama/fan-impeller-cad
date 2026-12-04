#!/usr/bin/env python3
"""Reviewer: the CFD curves are pressure forces only; XFOIL's CD contains skin friction.  How much of the XFOIL
torque / thrust with the CFD inflow is friction?  (B's polars store CDp; the friction part CD - CDp is taken at the
nearest converged angle of each section's low-Re polar.)  Output: review_friction.json"""
import json, math, os, sys
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import r05_load as L
sb, ps = L.B()
c = sb.cfd_inflow(ps)
s = c['sections']
al = np.asarray(s['alpha_deg']); W = np.asarray(s['W']); phi = np.radians(s['phi_deg'])
cdf = np.zeros(sb.N)
for k in range(sb.N):
    p = sb.POL['n5_%03d_lo' % k]
    a = np.array(p['alpha'])
    if len(a) and a[0] <= al[k] <= a[-1]:
        cdf[k] = np.interp(al[k], a, np.array(p['cd']) - np.array(p['cdp']))
q = 0.5 * sb.RHO * W ** 2 * sb.c * sb.NB
dT_f = -q * cdf * np.sin(phi); dM_f = q * cdf * np.cos(phi) * sb.r
out = dict(thrust_total=c['thrust_N'], torque_total=c['torque_Nm'],
           friction_part_of_thrust=float((dT_f * sb.dr).sum()), friction_part_of_torque=float((dM_f * sb.dr).sum()),
           median_friction_cd=float(np.median(cdf[cdf > 0])), median_cd=float(np.median(s['cd'])))
out['pressure_only_torque'] = out['torque_total'] - out['friction_part_of_torque']
# the same for builder A (its polar records carry CDp for every converged point)
ta, secs, pols, mA, rtip = L.A()
cf = ta.cfd_inflow(mA, json.load(open(os.path.join(HERE, '..', 'flowviz', 'cfd_radial_profiles.json'))))
alA = cf['alpha']; WA = cf['W']; phA = np.radians(cf['phi_deg'])
cdfA = np.zeros(mA.n)
for j, p in enumerate(pols):
    pts = sorted((q_['alpha'], q_['cd'] - q_['cdp']) for q_ in p['points']
                 if q_['conv'] and q_.get('cdp') is not None and q_['march'] in ('start', 'up', 'down'))
    if len(pts) > 1:
        a = np.array([x[0] for x in pts]); v = np.array([x[1] for x in pts])
        if a[0] <= alA[j] <= a[-1]:
            cdfA[j] = np.interp(alA[j], a, v)
qA = 0.5 * ta.RHO * WA ** 2 * mA.c * ta.NB
out.update(A_torque_total=cf['torque_Nm'],
           A_friction_part_of_torque=float((qA * cdfA * np.cos(phA) * mA.r * mA.dr).sum()),
           A_friction_part_of_thrust=float((-qA * cdfA * np.sin(phA) * mA.dr).sum()))
out['A_pressure_only_torque'] = out['A_torque_total'] - out['A_friction_part_of_torque']
out['cfd_pressure_torque'] = 0.02003
print(json.dumps(out))
json.dump(out, open(os.path.join(HERE, 'review_friction.json'), 'w'), indent=1)
