#!/usr/bin/env python3
"""Reviewer check (1b/4): how far the headline numbers move when the polars of the 12 re-run sections are
replaced by my own XFOIL results (same settings, other panel count, Ncrit 9, forced transition).

All rows of one block use the SAME quadrature: the builder's full strip geometry (240 / 260 strips), polars
known on a subset of sections and interpolated linearly in radius between them (held beyond the first/last).
Only the polar source changes between rows, so the differences are the effect of the XFOIL values alone.
"""
import json, os, sys
import numpy as np
import mystrip as ms
from compare_polars import mine, SEC_A, SEC_B, AN

HERE = os.path.dirname(os.path.abspath(__file__))
PROF = ms.cfd_profiles()


def pick(sol, mode='small'):
    """one (cl, cd) per angle from my converged solutions.  small: up/down march first, 'top' sweep only where
    the others have nothing; high / low: the solution with the highest / lowest Cl."""
    out = {}
    for a, s in sol.items():
        if mode == 'small':
            t = [x for x in s if x[2] in ('up', 'down', 'extra-up', 'extra-down')] or s
            out[a] = t[0][:2]
        elif mode == 'high':
            out[a] = max(s, key=lambda x: x[0])[:2]
        else:
            out[a] = min(s, key=lambda x: x[0])[:2]
    a = np.array(sorted(out)); cl = np.array([out[x][0] for x in a]); cd = np.array([out[x][1] for x in a])
    return a, cl, cd


def mine_tab(b, case, i, mode='small', gap_max=2.0):
    """tabulated polar(s) of one section from my run, with the builder's own assembly rule"""
    if b == 'A':
        m = mine('A', case, i)
        if m is None:
            return None
        a, cl, cd = pick(m['sol'], mode)
        blk = ms.block(a, m['a_start'], gap_max)
        CL, CD, _ = ms.tab_A(a[blk], cl[blk], cd[blk])
        return CL[None], CD[None]
    tabs = []
    for lv in ('lo', 'hi'):
        m = mine('B', case, i, lv)
        if m is None:
            return None
        a, cl, cd = pick(m['sol'], mode)
        tabs.append(ms.tab_B(a, cl, cd)[:2])
    return np.array([tabs[0][0], tabs[1][0]]), np.array([tabs[0][1], tabs[1][1]])


def builder_tab(b, case, i, RA=None, PB=None):
    if b == 'A':
        if case == 'base':
            rows = RA['per_section'][i]['xfoil_points_used']['rows']
            CL, CD, _ = ms.tab_A([q[0] for q in rows], [q[1] for q in rows], [q[2] for q in rows])
            return CL[None], CD[None]
        fn = os.path.join(AN, 'xfoil_a', 'polars', case, 'sec_%03d.json' % i)
        if not os.path.exists(fn):
            return None
        p = json.load(open(fn))
        best = {}
        for q in p['points']:
            if not q['conv']:
                continue
            a = round(q['alpha'] * 4) / 4
            rank = 2 if q['march'] == 'top' else (1 if q['march'].startswith('refine') else 0)
            if a not in best or rank < best[a][0]:
                best[a] = (rank, q['cl'], q['cd'])
        a = np.array(sorted(best))
        blk = ms.block(a, p.get('alpha_start'), 2.0)
        CL, CD, _ = ms.tab_A(a[blk], [best[x][1] for x in a[blk]], [best[x][2] for x in a[blk]])
        return CL[None], CD[None]
    bc = dict(base='n5', n9='n9', trip='turb', p240='p240')[case]
    tabs = []
    for lv in ('lo', 'hi'):
        k = '%s_%03d_%s' % (bc, i, lv)
        if k not in PB:
            return None
        p = PB[k]
        tabs.append(ms.tab_B(p['alpha'], p['cl'], p['cd'])[:2])
    return np.array([tabs[0][0], tabs[1][0]]), np.array([tabs[0][1], tabs[1][1]])


def rotor_with(full, idx, tabs):
    """full geometry, polars given on sections idx (list of (CL, CD)), linear in radius between them"""
    idx = np.array(idx)
    rs = full.r[idx]
    nlev = tabs[0][0].shape[0]
    CL = np.zeros((nlev, full.n, len(ms.AG))); CD = np.zeros_like(CL)
    for j in range(full.n):
        k = np.searchsorted(rs, full.r[j])
        k0 = max(k - 1, 0); k1 = min(k, len(rs) - 1)
        w = 0.0 if k1 == k0 else float(np.clip((full.r[j] - rs[k0]) / (rs[k1] - rs[k0]), 0, 1))
        CL[:, j] = (1 - w) * tabs[k0][0] + w * tabs[k1][0]
        CD[:, j] = (1 - w) * tabs[k0][1] + w * tabs[k1][1]
    return ms.Rotor(full.r, full.dr, full.c, np.degrees(full.beta), CL, CD, full.re_lo, full.re_hi)


def headline(R, pick):
    o = dict(T0=R.prescribed(0)[0], T175=R.prescribed(175)[0], T200=R.prescribed(200)[0], T435=R.prescribed(435)[0],
             P200=R.prescribed(200)[1] * ms.OMEGA, Q0=R.zero_thrust())
    for kp in (0.5, 1.18, 2.0):
        op = R.operating(kp, pick=pick)
        o['Q%g' % kp] = op['cfm']; o['T%g' % kp] = op['thrust_N']; o['P%g' % kp] = op['power_W']
    c = R.cfd(PROF)
    o['Tcfd'] = c['thrust_N']; o['Mcfd'] = c['torque_Nm']
    return o


COLS = ['T0', 'T175', 'T200', 'T435', 'Q0', 'Q0.5', 'T0.5', 'Q1.18', 'T1.18', 'Q2', 'T2', 'Tcfd', 'Mcfd']


def show(label, o, ref=None):
    s = '%-46s' % label
    for k in COLS:
        v = o[k]
        if v is None:
            s += '    none'; continue
        s += (' %7.1f' % v) if k.startswith('Q') else ((' %7.4f' % v) if k == 'Mcfd' else (' %7.3f' % v))
    print(s)
    if ref is not None:
        s = '%-46s' % '    change against the row marked *'
        for k in COLS:
            if o[k] is None or ref[k] is None:
                s += '        '; continue
            s += (' %+7.1f' % (o[k] - ref[k])) if k.startswith('Q') else (' %+6.1f%%' % (100 * (o[k] / ref[k] - 1)))
        print(s)


def main():
    out = {}
    A, RA = ms.load_A()
    B, RB = ms.load_B()
    PB = json.load(open(os.path.join(AN, 'xfoil_b', 'polars_b.json')))['polars']
    for b, full, secs, pk in (('A', A, SEC_A, 'high'), ('B', B, SEC_B, 'low')):
        print('=' * 20, 'builder', b, '=' * 20)
        print('%-46s' % 'polar source' + ''.join(' %7s' % k for k in COLS))
        ob = {}
        allsec = headline(full, pk)
        show('builder, ALL sections (reported headline)', allsec); ob['builder_all'] = allsec
        # ---- the 12 sections, baseline
        bt = [builder_tab(b, 'base', i, RA, PB) for i in secs]
        ref = headline(rotor_with(full, secs, bt), pk)
        show('* builder polars on my 12 sections', ref); ob['builder_12'] = ref
        for case, lab in (('base', 'my XFOIL, builder settings'), ('baseq', 'my XFOIL, builder settings, 0.25-deg march'),
                          ('pan', 'my XFOIL, other panel count (%s)' % ('160' if b == 'A' else '220'))):
            mt = [mine_tab(b, case, i) for i in secs]
            if any(t is None for t in mt):
                continue
            o = headline(rotor_with(full, secs, mt), pk)
            show(lab, o, ref); ob['mine_' + case] = o
        for mode in ('high', 'low'):
            mt = [mine_tab(b, 'base', i, mode) for i in secs]
            if any(t is None for t in mt):
                continue
            o = headline(rotor_with(full, secs, mt), pk)
            show('my XFOIL, builder settings, %s-lift solution' % mode, o, ref); ob['mine_base_' + mode] = o
        if b == 'A':
            for gm in (1.0, 99.0):
                mt = [mine_tab(b, 'base', i, 'small', gm) for i in secs]
                o = headline(rotor_with(full, secs, mt), pk)
                show('my XFOIL, builder settings, gap rule %g deg' % gm, o, ref); ob['mine_base_gap%g' % gm] = o
        # ---- variants: only the sections for which the builder has the variant too
        for case, lab in (('n9', 'Ncrit 9'), ('trip', 'XTR 0.05/0.05')):
            sub = [i for i in secs if builder_tab(b, case, i, RA, PB) is not None and mine_tab(b, case, i) is not None]
            if len(sub) < 3:
                continue
            print('  -- %s: the %d of my sections for which the builder has this case too: %s' % (lab, len(sub), sub))
            rb = headline(rotor_with(full, sub, [builder_tab(b, 'base', i, RA, PB) for i in sub]), pk)
            show('* builder baseline, these sections', rb)
            o1 = headline(rotor_with(full, sub, [builder_tab(b, case, i, RA, PB) for i in sub]), pk)
            show('builder %s' % lab, o1, rb)
            o2 = headline(rotor_with(full, sub, [mine_tab(b, 'base', i) for i in sub]), pk)
            show('my XFOIL baseline, these sections', o2, rb)
            o3 = headline(rotor_with(full, sub, [mine_tab(b, case, i) for i in sub]), pk)
            show('my XFOIL %s' % lab, o3, rb)
            ob['%s_sub' % case] = dict(sections=sub, builder_base=rb, builder_case=o1, mine_base=o2, mine_case=o3)
        # ---- variants on all 12 of my sections (my runs only)
        print('  -- my runs on all 12 sections')
        mb = ob.get('mine_base')
        if mb:
            show('* my XFOIL baseline (12 sections)', mb)
            for case, lab in (('n9', 'Ncrit 9'), ('trip', 'XTR 0.05/0.05'), ('pan', 'other panel count')):
                mt = [mine_tab(b, case, i) for i in secs]
                if any(t is None for t in mt):
                    continue
                o = headline(rotor_with(full, secs, mt), pk)
                show('my XFOIL %s (12 sections)' % lab, o, mb); ob['mine12_' + case] = o
        # ---- 300 panels on four sections
        p3 = [i for i in secs if mine_tab(b, 'p300', i) is not None]
        if len(p3) >= 3:
            print('  -- 300 panels: sections %s' % p3)
            r0 = headline(rotor_with(full, p3, [mine_tab(b, 'base', i) for i in p3]), pk)
            show('* my XFOIL baseline, these sections', r0)
            o = headline(rotor_with(full, p3, [mine_tab(b, 'p300', i) for i in p3]), pk)
            show('my XFOIL 300 panels', o, r0)
            ob['p300_sub'] = dict(sections=p3, mine_base=r0, mine_p300=o)
        out[b] = ob
    json.dump(out, open(os.path.join(HERE, 'headline_sens.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
