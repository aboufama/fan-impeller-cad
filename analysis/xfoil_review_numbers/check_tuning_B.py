#!/usr/bin/env python3
"""Reviewer check (4), builder B: (i) polars_b.json against the raw files polars/*.json; (ii) results.json against
my own assembly; (iii) how far each constant / cut-off moves the headline numbers."""
import json, os, glob, numpy as np, mystrip as ms
from headline_sens import headline, show, COLS
AN = ms.AN
PJ = json.load(open(os.path.join(AN, 'xfoil_b', 'polars_b.json')))
POL = PJ['polars']
nd = 0; nfiles = 0
for fn in sorted(glob.glob(os.path.join(AN, 'xfoil_b', 'polars', '*.json'))):
    k = os.path.basename(fn)[:-5]
    p = json.load(open(fn)); nfiles += 1
    if k not in POL or POL[k]['alpha'] != p['alpha'] or POL[k]['cl'] != p['cl'] or POL[k]['cd'] != p['cd']:
        nd += 1
print('raw polar files %d, entries in polars_b.json %d, entries that differ from their raw file: %d' % (nfiles, len(POL), nd))
# kept-from-first-run polars and reruns
kept = [k for k, p in POL.items() if p.get('rerun_of_incomplete_polar', {}).get('kept')]
rer = [k for k, p in POL.items() if 'rerun_of_incomplete_polar' in p]
v1 = [k for k, p in POL.items() if p.get('driver', 1) < 2]
print('polars with a rerun record %d (first run kept in %d), polars still from driver version 1: %d' % (len(rer), len(kept), len(v1)))
# unphysical / odd points in the baseline polars
odd = 0; n = 0
for k, p in POL.items():
    if not k.startswith('n5_'):
        continue
    cl = np.array(p['cl']); cd = np.array(p['cd']); n += len(cl)
    odd += int(((cd <= 0) | (np.abs(cl) > 2.5) | (cd > 1)).sum())
print('baseline converged points %d, with cd <= 0, cd > 1 or |cl| > 2.5: %d' % (n, odd))

B, RB = ms.load_B()
print('%-46s' % 'B: polar assembly variant' + ''.join(' %7s' % k for k in COLS))
rep = dict(T0=RB['thrust_at']['0']['thrust_N'], T175=RB['thrust_at']['175']['thrust_N'], T200=RB['thrust_at']['200']['thrust_N'],
           T435=RB['thrust_at']['435']['thrust_N'], Q0=RB['zero_thrust_flow_cfm'], Tcfd=RB['with_cfd_inflow']['thrust_N'], Mcfd=RB['with_cfd_inflow']['torque_Nm'])
for o in RB['operating_points']:
    rep['Q%g' % o['k_p']] = o['cfm']; rep['T%g' % o['k_p']] = o['thrust_N']
show('* B results.json (reported)', rep)
h0 = headline(B, 'low'); show('my assembly of polars_b.json (holes bridged)', h0, rep)
out = dict(reported=rep, mine=h0)
h = headline(B, 'high'); show('largest-phi root instead of smallest', h, rep); out['high root'] = h
for bl in (0.5, 2.0, 8.0):
    Bx, _ = ms.load_B(blend=bl)
    h = headline(Bx, 'low'); show('blend to flat plate over %g deg' % bl, h, rep); out['blend %g' % bl] = h
# flat plate with A's +0.02 and A's exponential hand-over (cross-builder rule)
S = RB['sections']
CL = np.zeros((2, B.n, len(ms.AG))); CD = np.zeros_like(CL)
for j in range(B.n):
    for l, lv in enumerate(('lo', 'hi')):
        p = POL['n5_%03d_%s' % (j, lv)]
        CL[l, j], CD[l, j], _ = ms.tab_A(p['alpha'], p['cl'], p['cd'])
Bx = ms.Rotor(B.r, B.dr, B.c, np.degrees(B.beta), CL, CD, B.re_lo, B.re_hi)
h = headline(Bx, 'low'); show("A's hand-over rule on B's polars", h, rep); out['A rule'] = h
# cut the polar at holes > 2 deg (A's block rule) instead of bridging / neighbour filling
CL = np.zeros((2, B.n, len(ms.AG))); CD = np.zeros_like(CL); ncut = 0
for j in range(B.n):
    for l, lv in enumerate(('lo', 'hi')):
        p = POL['n5_%03d_%s' % (j, lv)]
        a = np.array(p['alpha']); blk = ms.block(a, p.get('start'), 2.0); ncut += len(a) - len(blk)
        CL[l, j], CD[l, j], _ = ms.tab_B(a[blk], np.array(p['cl'])[blk], np.array(p['cd'])[blk])
Bx = ms.Rotor(B.r, B.dr, B.c, np.degrees(B.beta), CL, CD, B.re_lo, B.re_hi)
h = headline(Bx, 'low'); show("polar cut at holes > 2 deg (%d pts dropped)" % ncut, h, rep); out['cut'] = h
# gaps > 1 deg not bridged: cut there
CL = np.zeros((2, B.n, len(ms.AG))); CD = np.zeros_like(CL); ncut = 0
for j in range(B.n):
    for l, lv in enumerate(('lo', 'hi')):
        p = POL['n5_%03d_%s' % (j, lv)]
        a = np.array(p['alpha']); blk = ms.block(a, p.get('start'), 1.0); ncut += len(a) - len(blk)
        CL[l, j], CD[l, j], _ = ms.tab_B(a[blk], np.array(p['cl'])[blk], np.array(p['cd'])[blk])
Bx = ms.Rotor(B.r, B.dr, B.c, np.degrees(B.beta), CL, CD, B.re_lo, B.re_hi)
h = headline(Bx, 'low'); show("polar cut at gaps > 1 deg (%d pts dropped)" % ncut, h, rep); out['cut1'] = h
json.dump(out, open('check_tuning_B.json', 'w'), indent=1)

# ---- share of the operating-point thrust that rests on bridged gaps (same definition for A and B):
#      the strip's angle lies between two converged neighbours that are more than 1.5 grid steps apart
A, RA = ms.load_A()
def share_A(kp):
    o = A.operating(kp, pick='high', detail=True)
    w = np.abs(o['dT']) * A.dr; g = np.zeros(A.n, bool)
    for j, p in enumerate(RA['per_section']):
        a = np.array(sorted(q[0] for q in p['xfoil_points_used']['rows']))
        k = np.searchsorted(a, o['alpha'][j])
        if 0 < k < len(a):
            g[j] = (a[k] - a[k - 1]) > 0.75
        else:
            g[j] = False
    return float((w * g).sum() / w.sum()), o
def share_B(kp):
    o = B.operating(kp, pick='low', detail=True)
    w = np.abs(o['dT']) * B.dr; g = np.zeros(B.n, bool)
    for j in range(B.n):
        for lv in ('lo', 'hi'):
            a = np.array(POL['n5_%03d_%s' % (j, lv)]['alpha'])
            k = np.searchsorted(a, o['alpha'][j])
            if 0 < k < len(a) and (a[k] - a[k - 1]) > 0.375:
                g[j] = True
    return float((w * g).sum() / w.sum()), o
print('share of the operating-point thrust on strips whose angle lies in a bridged gap between converged points')
for kp in (0.5, 1.18, 2.0):
    sa, oa = share_A(kp); sb, ob = share_B(kp)
    rb = RB['thrust_share_by_polar_source']['op_kp%g' % kp]['interpolated_short_gap']
    print('  k_p %.2f: A %.0f %% (gap = neighbours > 0.75 deg apart on A\'s 0.5-deg grid) ; B %.0f %% (neighbours > 0.375 deg apart; B reports %.0f %%)' % (kp, 100 * sa, 100 * sb, 100 * rb))
