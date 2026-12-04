#!/usr/bin/env python3
"""Reviewer check (4), builder A: rebuild A's polars from A's RAW XFOIL records (polars/base/sec_*.json) with my own
selection + assembly code, to see (i) whether results.json follows from the raw records without hidden exclusions
and (ii) how far each constant / cut-off moves the headline numbers, in particular toward the simulation
(176 CFM, 0.467 N; 0.467 N with the CFD inflow)."""
import json, os, numpy as np, mystrip as ms
from headline_sens import headline, show, COLS
AN = ms.AN
A, RA = ms.load_A()
PROF = ms.cfd_profiles()
raw = [json.load(open(os.path.join(AN, 'xfoil_a', 'polars', 'base', 'sec_%03d.json' % i))) for i in range(A.n)]

def build(gap_max=2.0, blend=6.0, prefer='small', use_refine=True, cd0=0.02, drop_filter=True, cut_block=True):
    CL = np.zeros((1, A.n, len(ms.AG))); CD = np.zeros_like(CL)
    nused = 0; ncut = 0; nrej = 0
    for j, p in enumerate(raw):
        best = {}
        for q in p['points']:
            if not q['conv']:
                continue
            m = q['march']
            if m.startswith('refine') and not use_refine:
                continue
            if drop_filter and not (0.0 < q['cd'] < 1.0 and abs(q['cl']) < 2.5):
                nrej += 1; continue
            a = round(q['alpha'] * 4) / 4
            a0 = p.get('alpha_start')
            if m == 'top':
                stall = True
            elif m.startswith('refine'):
                above = a0 is None or a > a0
                stall = (m == 'refine-up') != above
            else:
                stall = False
            if prefer == 'small':
                rank = (2 if stall else 0) + (1 if m.startswith('refine') else 0)
            elif prefer == 'top':
                rank = (0 if stall else 2) + (1 if m.startswith('refine') else 0)
            elif prefer == 'high':
                rank = -q['cl']
            else:
                rank = q['cl']
            if a not in best or rank < best[a][0]:
                best[a] = (rank, q['cl'], q['cd'])
        a = np.array(sorted(best))
        blk = ms.block(a, p.get('alpha_start'), gap_max) if cut_block else np.arange(len(a))
        ncut += len(a) - len(blk); nused += len(blk)
        aa = a[blk]; cl = np.array([best[x][1] for x in aa]); cd = np.array([best[x][2] for x in aa])
        if cd0 == 0.02:
            CL[0, j], CD[0, j], _ = ms.tab_A(aa, cl, cd, blend)
        else:
            # same rule with a flat plate without the +0.02
            fl, fd = ms.hoerner(ms.AG, cd0)
            c1 = np.interp(ms.AG, aa, cl); c2 = np.interp(ms.AG, aa, cd)
            l0, d0 = ms.hoerner(aa[0], cd0); l1, d1 = ms.hoerner(aa[-1], cd0)
            lo, hi = ms.AG < aa[0], ms.AG > aa[-1]
            c1[lo] = fl[lo] + (cl[0] - l0) * np.exp(-(aa[0] - ms.AG[lo]) / blend); c2[lo] = fd[lo] + (cd[0] - d0) * np.exp(-(aa[0] - ms.AG[lo]) / blend)
            c1[hi] = fl[hi] + (cl[-1] - l1) * np.exp(-(ms.AG[hi] - aa[-1]) / blend); c2[hi] = fd[hi] + (cd[-1] - d1) * np.exp(-(ms.AG[hi] - aa[-1]) / blend)
            CL[0, j], CD[0, j] = c1, np.maximum(c2, 0.004)
    R = ms.Rotor(A.r, A.dr, A.c, np.degrees(A.beta), CL, CD)
    return R, nused, ncut, nrej

print('%-46s' % 'A: polar assembly variant' + ''.join(' %7s' % k for k in COLS))
ref = headline(A, 'high'); show('* A per-section table (results.json)', ref)
R0, nused, ncut, nrej = build()
h0 = headline(R0, 'high'); show('rebuilt from A raw records, A rule', h0, ref)
print('   points used %d (results.json: %d), converged points beyond a >2-deg gap not used %d, rejected by the cd/cl filter %d' % (
    nused, sum(len(p['xfoil_points_used']['rows']) for p in RA['per_section']), ncut, nrej))
out = {'table': ref, 'rebuilt': h0}
for lab, kw in (('gap_max 1 deg', dict(gap_max=1.0)), ('gap_max 3 deg', dict(gap_max=3.0)), ('no cut at long gaps (all bridged)', dict(gap_max=99.0)),
                ('blend 3 deg', dict(blend=3.0)), ('blend 12 deg', dict(blend=12.0)),
                ('stall-side solution preferred', dict(prefer='top')), ('highest-lift solution', dict(prefer='high')),
                ('lowest-lift solution', dict(prefer='low')), ('no quarter-degree second pass', dict(use_refine=False)),
                ('flat plate without the +0.02 on Cd', dict(cd0=0.0))):
    R, *_ = build(**kw)
    h = headline(R, 'high'); show(lab, h, ref); out[lab] = h
# Reynolds number: A fixes Re per section at v_a = 3.2 m/s; nothing to rebuild.  Tip stop: add the uncovered 0.5 mm
json.dump(out, open('check_tuning_A.json', 'w'), indent=1)
