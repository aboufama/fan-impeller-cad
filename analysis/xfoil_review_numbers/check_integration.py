#!/usr/bin/env python3
"""Reviewer check (2): re-integrate each builder's thrust from the builder's per-section table."""
import json, numpy as np, mystrip as ms

out = {}
# ---------------------------------------------------------------- builder A
A, RA = ms.load_A()
print('=== A: %d sections, r %.3f..%.3f mm, strips cover %.3f..%.3f mm (tip %.1f)' % (
    A.n, A.r[0]*1e3, A.r[-1]*1e3, (A.r[0]-A.dr[0]/2)*1e3, (A.r[-1]+A.dr[-1]/2)*1e3, RA['meta']['r_tip_mm']))
rep = {q: RA['thrust_at'][str(q)]['thrust_N'] for q in (0, 175, 200, 435)}
repP = {q: RA['thrust_at'][str(q)]['shaft_power_W'] for q in (0, 175, 200, 435)}
oa = {}
for q in (0, 175, 200, 435):
    row = {}
    for how in ('mid', 'trap', 'trap+'):
        T, M = A.prescribed(q, how)
        row[how] = (T, M * ms.OMEGA)
    oa[q] = row
    print('A  Q=%3d: reported T %.4f N P %.3f W | mine mid %.4f / trap %.4f / trap+ends %.4f N ; P mid %.3f W ; diff(trap+ - rep) %+.2f %%' % (
        q, rep[q], repP[q], row['mid'][0], row['trap'][0], row['trap+'][0], row['mid'][1], 100*(row['trap+'][0]/rep[q]-1)))
z = {how: A.zero_thrust(how) for how in ('mid', 'trap', 'trap+')}
print('A  zero-thrust flow: reported %.2f | mine mid %.2f trap %.2f trap+ %.2f' % (RA['zero_thrust_flow_cfm'], z['mid'], z['trap'], z['trap+']))
# 200 CFM: A's own per-section dT/dr (at_200cfm) integrated by trapezoid
d200 = np.array([p['at_200cfm']['dT_dr_N_per_m'] for p in RA['per_section']])
print('A  200 CFM from A\'s own per-section dT/dr column: mid %.4f trap %.4f trap+ %.4f' % (A.integ(d200,'mid'), A.integ(d200,'trap'), A.integ(d200,'trap+')))
mine200 = A.prescribed(200, detail=True)
print('A  200 CFM: max |my dT/dr - A dT/dr| = %.4f N/m (max |dT/dr| %.1f) ; max |alpha diff| %.4f deg ; max |cl diff| %.4f' % (
    np.abs(mine200['dT']-d200).max(), np.abs(d200).max(),
    np.abs(mine200['alpha']-np.array([p['at_200cfm']['alpha_deg'] for p in RA['per_section']])).max(),
    np.abs(mine200['cl']-np.array([p['at_200cfm']['cl'] for p in RA['per_section']])).max()))
# what the uncovered tip strip (0.5 mm) would add if the last section's loading were held to the tip
tipgap = RA['meta']['r_tip_mm']*1e-3 - (A.r[-1]+A.dr[-1]/2)
for q in (0, 175, 200, 435):
    d = A.prescribed(q, detail=True)
    print('A  Q=%3d: last-section dT/dr %.2f N/m x uncovered %.2f mm = %+.4f N (%.2f %% of T)' % (q, d['dT'][-1], tipgap*1e3, d['dT'][-1]*tipgap, 100*d['dT'][-1]*tipgap/rep[q]))
out['A'] = dict(reported=rep, mine={str(q): {h: oa[q][h][0] for h in oa[q]} for q in oa}, zero_reported=RA['zero_thrust_flow_cfm'], zero_mine=z)
# A: whole reported T(Q) curve
qa = np.array([t['cfm'] for t in RA['thrust_vs_flow']]); ta = np.array([t['thrust_N'] for t in RA['thrust_vs_flow']])
tm = np.array([A.prescribed(q)[0] for q in qa]); tt = np.array([A.prescribed(q, 'trap+')[0] for q in qa])
print('A  whole curve 0..500 CFM (%d flows): max |mine(mid) - reported| = %.5f N ; max |trap+ - reported| = %.4f N' % (len(qa), np.abs(tm-ta).max(), np.abs(tt-ta).max()))
# operating points with my solver on A's tables
for op in RA['operating_points']:
    o = A.operating(op['k_p'], pick='high'); ot = A.operating(op['k_p'], pick='high', how='trap+'); ol = A.operating(op['k_p'], pick='low')
    print('A  kp %.2f: reported %.1f CFM %.3f N %.2f W | mine (mid) %.1f CFM %.3f N %.2f W | trap+ %.1f CFM %.3f N | low root %.1f CFM %.3f N | multi-root %d none %d' % (
        op['k_p'], op['cfm'], op['thrust_N'], op['shaft_power_W'], o['cfm'], o['thrust_N'], o['power_W'], ot['cfm'], ot['thrust_N'], ol['cfm'], ol['thrust_N'], o['n_multi'], o['n_none']))
    out['A']['op_%.2f' % op['k_p']] = dict(reported=[op['cfm'], op['thrust_N'], op['shaft_power_W']], mine=[o['cfm'], o['thrust_N'], o['power_W']])

# ---------------------------------------------------------------- builder B
B, RB = ms.load_B()
print('=== B: %d sections, r %.3f..%.3f mm, strips cover %.3f..%.3f mm' % (B.n, B.r[0]*1e3, B.r[-1]*1e3, (B.r[0]-B.dr[0]/2)*1e3, (B.r[-1]+B.dr[-1]/2)*1e3))
rep = {q: RB['thrust_at'][str(q)]['thrust_N'] for q in (0, 175, 200, 435)}
ob = {}
SL = RB['section_loads']['prescribed']
for q in (0, 175, 200, 435):
    row = {}
    for how in ('mid', 'trap', 'trap+'):
        T, M = B.prescribed(q, how)
        row[how] = (T, M * ms.OMEGA)
    dT = np.array(SL[str(q)]['dT_dr'])
    row['tab_mid'] = B.integ(dT, 'mid'); row['tab_trap'] = B.integ(dT, 'trap'); row['tab_trap+'] = B.integ(dT, 'trap+')
    ob[q] = row
    mine = B.prescribed(q, detail=True)
    print('B  Q=%3d: reported T %.4f N | B\'s dT/dr column: mid %.4f trap %.4f trap+ends %.4f | my polars (holes bridged linearly): mid %.4f trap+ %.4f ; P %.3f W (rep %.3f) | max|dT/dr diff| %.3f N/m' % (
        q, rep[q], row['tab_mid'], row['tab_trap'], row['tab_trap+'], row['mid'][0], row['trap+'][0], row['mid'][1], RB['thrust_at'][str(q)]['shaft_power_W'], np.abs(mine['dT']-dT).max()))
z = {how: B.zero_thrust(how) for how in ('mid', 'trap', 'trap+')}
print('B  zero-thrust flow: reported %.2f | mine mid %.2f trap %.2f trap+ %.2f' % (RB['zero_thrust_flow_cfm'], z['mid'], z['trap'], z['trap+']))
qa = np.array([t['cfm'] for t in RB['thrust_vs_flow']]); ta = np.array([t['thrust_N'] for t in RB['thrust_vs_flow']])
tm = np.array([B.prescribed(q)[0] for q in qa])
print('B  whole curve (%d flows): max |mine(mid) - reported| = %.5f N at %s CFM' % (len(qa), np.abs(tm-ta).max(), qa[np.argmax(np.abs(tm-ta))]))
out['B'] = dict(reported=rep, mine={str(q): {h: (ob[q][h][0] if isinstance(ob[q][h], tuple) else ob[q][h]) for h in ob[q]} for q in ob}, zero_reported=RB['zero_thrust_flow_cfm'], zero_mine=z)
for op in RB['operating_points']:
    o = B.operating(op['k_p'], pick='low'); oh = B.operating(op['k_p'], pick='high'); ot = B.operating(op['k_p'], pick='low', how='trap+')
    print('B  kp %.2f: reported %.1f CFM %.3f N %.2f W | mine low root %.1f CFM %.3f N %.2f W | trap+ %.1f CFM %.3f N | high root %.1f CFM %.3f N | multi-root %d none %d' % (
        op['k_p'], op['cfm'], op['thrust_N'], op['shaft_power_W'], o['cfm'], o['thrust_N'], o['power_W'], ot['cfm'], ot['thrust_N'], oh['cfm'], oh['thrust_N'], o['n_multi'], o['n_none']))
    out['B']['op_%g' % op['k_p']] = dict(reported=[op['cfm'], op['thrust_N'], op['shaft_power_W']], mine=[o['cfm'], o['thrust_N'], o['power_W']])
    # B's own per-section table of the operating point
    sl = RB['section_loads']['operating_points']['kp%g' % op['k_p']]
    dT = np.array(sl['dT_dr']); va = np.array(sl['v_a'])
    print('      from B\'s per-section columns: T mid %.4f trap+ %.4f N ; Q mid %.2f trap+ %.2f CFM' % (
        B.integ(dT,'mid'), B.integ(dT,'trap+'), B.integ(va*2*np.pi*B.r,'mid')*ms.CFM, B.integ(va*2*np.pi*B.r,'trap+')*ms.CFM))
json.dump(out, open('check_integration.json', 'w'), indent=1)
