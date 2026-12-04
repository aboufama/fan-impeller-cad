#!/usr/bin/env python3
"""Reviewer check (1c): Cl and Cd at the working angle of attack and near stall, my XFOIL against the builders' tables.

Working angle of a section = its angle at the builder's own strip-by-strip operating point for k_p = 1.18
(and, second, at 200 CFM of prescribed uniform flow).  Near stall = highest Cl between 3 and 14 deg.
Also: the gap test -- angles where the builder has NO converged point and bridges linearly, but my run converged.
"""
import json, os
import numpy as np
import mystrip as ms
from compare_polars import mine, SEC_A, SEC_B, AN
from headline_sens import mine_tab, builder_tab, pick

HERE = os.path.dirname(os.path.abspath(__file__))


def ev(tab, a, lam=None):
    CL, CD = tab
    x = (a - ms.AG[0]) / (ms.AG[1] - ms.AG[0]); i0 = int(np.floor(x)); f = x - i0
    g = lambda T, l: T[l, i0] * (1 - f) + T[l, i0 + 1] * f      # noqa: E731
    if CL.shape[0] == 1 or lam is None:
        return g(CL, 0), g(CD, 0)
    return g(CL, 0) * (1 - lam) + g(CL, 1) * lam, g(CD, 0) * (1 - lam) + g(CD, 1) * lam


def clmax(tab, lam=None, lo=3.0, hi=14.0):
    aa = np.arange(lo, hi + 1e-9, 0.25)
    v = np.array([ev(tab, a, lam)[0] for a in aa])
    k = int(np.argmax(v))
    return float(aa[k]), float(v[k])


def main():
    A, RA = ms.load_A()
    B, RB = ms.load_B()
    PB = json.load(open(os.path.join(AN, 'xfoil_b', 'polars_b.json')))['polars']
    out = {}
    for b, secs in (('A', SEC_A), ('B', SEC_B)):
        print('=' * 30, 'builder', b)
        rows = []
        if b == 'A':
            op = [o for o in RA['operating_points'] if abs(o['k_p'] - 1.18) < 1e-6][0]['radial']
            a_op = np.array(op['alpha_deg']); lam_op = [None] * len(a_op)
            a200 = np.array([p['at_200cfm']['alpha_deg'] for p in RA['per_section']]); lam200 = [None] * len(a200)
            rmm = np.array([p['r_mm'] for p in RA['per_section']])
        else:
            sl = RB['section_loads']
            a_op = np.array(sl['operating_points']['kp1.18']['alpha_deg'])
            re_op = np.array(sl['operating_points']['kp1.18']['Re'])
            a200 = np.array(sl['prescribed']['200']['alpha_deg']); re200 = np.array(sl['prescribed']['200']['Re'])
            lam_op = np.clip(np.log(re_op / B.re_lo) / np.log(B.re_hi / B.re_lo), 0, 1)
            lam200 = np.clip(np.log(re200 / B.re_lo) / np.log(B.re_hi / B.re_lo), 0, 1)
            rmm = np.array(sl['r_mm'])
        cases = [('builder', None), ('base', 'my base'), ('pan', 'my other panels'), ('p300', 'my 300 panels'), ('n9', 'my Ncrit 9'), ('trip', 'my tripped')]
        bcase = dict(n9='n9', trip='trip')
        print('sec  r_mm | working angle (k_p 1.18) : Cl / Cd  builder | my base | other panel count | 300 panels || Ncrit 9: builder | mine || tripped: builder | mine')
        for i in secs:
            T = dict(builder=builder_tab(b, 'base', i, RA, PB))
            for c in ('base', 'pan', 'p300', 'n9', 'trip'):
                T['my_' + c] = mine_tab(b, c, i)
            for c in ('n9', 'trip'):
                T['b_' + c] = builder_tab(b, c, i, RA, PB)
            row = dict(section=i, r_mm=float(rmm[i]), alpha_op=float(a_op[i]), alpha_200=float(a200[i]))
            for name, a, lam in (('op', a_op[i], lam_op[i]), ('q200', a200[i], lam200[i])):
                for k, t in T.items():
                    row['%s_%s' % (name, k)] = None if t is None else [float(v) for v in ev(t, a, lam)]
            for k, t in T.items():
                row['stall_%s' % k] = None if t is None else list(clmax(t, lam200[i]))
                row['a10_%s' % k] = None if t is None else [float(v) for v in ev(t, 10.0, lam200[i])]
            rows.append(row)
            f = lambda v: ' -- ' if v is None else '%.3f/%.4f' % tuple(v)       # noqa: E731
            print('%3d %6.2f | a=%5.2f : %s | %s | %s | %s || %s | %s || %s | %s' % (
                i, rmm[i], a_op[i], f(row['op_builder']), f(row['op_my_base']), f(row['op_my_pan']), f(row['op_my_p300']),
                f(row['op_b_n9']), f(row['op_my_n9']), f(row['op_b_trip']), f(row['op_my_trip'])))
        print('sec  r_mm | 200 CFM uniform : Cl / Cd  builder | my base | other panel count | 300 panels || Ncrit 9: builder | mine || tripped: builder | mine')
        for row in rows:
            f = lambda v: ' -- ' if v is None else '%.3f/%.4f' % tuple(v)       # noqa: E731
            print('%3d %6.2f | a=%5.2f : %s | %s | %s | %s || %s | %s || %s | %s' % (
                row['section'], row['r_mm'], row['alpha_200'], f(row['q200_builder']), f(row['q200_my_base']), f(row['q200_my_pan']), f(row['q200_my_p300']),
                f(row['q200_b_n9']), f(row['q200_my_n9']), f(row['q200_b_trip']), f(row['q200_my_trip'])))
        print('sec  r_mm | near stall: highest Cl in 3..14 deg (alpha / Cl)  builder | my base | other panels | 300 panels || Ncrit 9: builder | mine || tripped: builder | mine ||| Cl at 10 deg: builder | my base | panels')
        for row in rows:
            f = lambda v: '  --  ' if v is None else '%5.2f/%.3f' % tuple(v)       # noqa: E731
            g = lambda v: ' -- ' if v is None else '%.3f' % v[0]                    # noqa: E731
            print('%3d %6.2f | %s | %s | %s | %s || %s | %s || %s | %s ||| %s | %s | %s' % (
                row['section'], row['r_mm'], f(row['stall_builder']), f(row['stall_my_base']), f(row['stall_my_pan']), f(row['stall_my_p300']),
                f(row['stall_b_n9']), f(row['stall_my_n9']), f(row['stall_b_trip']), f(row['stall_my_trip']),
                g(row['a10_builder']), g(row['a10_my_base']), g(row['a10_my_pan'])))
        # summary statistics
        def stat(key_b, key_m, what):
            d = [(r[key_m][0] - r[key_b][0], r[key_m][1] - r[key_b][1]) for r in rows if r.get(key_b) and r.get(key_m)]
            if not d:
                return
            d = np.array(d)
            print('   %-58s n=%2d  dCl mean %+.3f, max |dCl| %.3f ; dCd mean %+.4f, max |dCd| %.4f' % (what, len(d), d[:, 0].mean(), np.abs(d[:, 0]).max(), d[:, 1].mean(), np.abs(d[:, 1]).max()))
        stat('op_builder', 'op_my_base', 'working angle: my base - builder')
        stat('op_builder', 'op_my_pan', 'working angle: my other panel count - builder')
        stat('op_my_base', 'op_my_p300', 'working angle: my 300 panels - my base')
        stat('op_b_n9', 'op_my_n9', 'working angle: my Ncrit 9 - builder Ncrit 9')
        stat('op_b_trip', 'op_my_trip', 'working angle: my tripped - builder tripped')
        stat('op_my_base', 'op_my_n9', 'working angle: my Ncrit 9 - my base')
        stat('op_my_base', 'op_my_trip', 'working angle: my tripped - my base')
        stat('q200_builder', 'q200_my_base', '200 CFM angle: my base - builder')
        stat('q200_builder', 'q200_my_pan', '200 CFM angle: my other panel count - builder')
        stat('q200_my_base', 'q200_my_n9', '200 CFM angle: my Ncrit 9 - my base')
        stat('q200_my_base', 'q200_my_trip', '200 CFM angle: my tripped - my base')
        st = [(r['stall_my_base'][1] - r['stall_builder'][1]) for r in rows if r['stall_my_base']]
        print('   highest Cl in 3..14 deg: my base - builder: mean %+.3f, max |d| %.3f' % (np.mean(st), np.max(np.abs(st))))
        st = [(r['stall_my_pan'][1] - r['stall_builder'][1]) for r in rows if r['stall_my_pan']]
        if st:
            print('   highest Cl in 3..14 deg: my other panel count - builder: mean %+.3f, max |d| %.3f' % (np.mean(st), np.max(np.abs(st))))
        out[b] = rows

        # ---- gap test: where the builder bridges a gap linearly and my run has a converged value
        print('   gap test (angles inside the builder\'s used range where he has no converged point but I do):')
        allgap = []
        for i in secs:
            for lv in ([None] if b == 'A' else ['lo', 'hi']):
                tb = builder_tab(b, 'base', i, RA, PB)
                l = 0 if lv in (None, 'lo') else 1
                if b == 'A':
                    used = set(round(q[0], 3) for q in RA['per_section'][i]['xfoil_points_used']['rows'])
                    lo_, hi_ = min(used), max(used)
                    ms_ = [mine('A', 'base', i), mine('A', 'baseq', i)]
                else:
                    p = PB['n5_%03d_%s' % (i, lv)]
                    used = set(round(a, 3) for a in p['alpha']); lo_, hi_ = min(used), max(used)
                    ms_ = [mine('B', 'base', i, lv)]
                seen = set()
                ua = np.array(sorted(used)); nominal = 0.5 if b == 'A' else 0.25
                for m in ms_:
                    if m is None:
                        continue
                    for a, s in m['sol'].items():
                        if a in used or a in seen or not (lo_ < a < hi_):
                            continue
                        kk = int(np.searchsorted(ua, a))
                        if ua[kk] - ua[kk - 1] <= 1.5 * nominal:      # not a gap: the builder has both grid neighbours
                            continue
                        seen.add(a)
                        t = [x for x in s if x[2] in ('up', 'down')] or s
                        cb = tb[0][l, int(round((a - ms.AG[0]) / 0.05))]
                        allgap.append((i, lv, a, float(cb), t[0][0], float(tb[1][l, int(round((a - ms.AG[0]) / 0.05))]), t[0][1]))
        if allgap:
            for lab, sel in (('all angles', allgap), ('-2 .. +6 deg (lift rise, operating points)', [g for g in allgap if -2.0 <= g[2] <= 6.0])):
                if not sel:
                    continue
                d = np.array([g[4] - g[3] for g in sel]); dd = np.array([g[6] - g[5] for g in sel])
                print('      %s: %d angles: my converged Cl minus the builder\'s bridged Cl: mean %+.3f, rms %.3f, max |d| %.3f ; Cd mean %+.4f rms %.4f' % (
                    lab, len(sel), d.mean(), np.sqrt((d ** 2).mean()), np.abs(d).max(), dd.mean(), np.sqrt((dd ** 2).mean())))
            for g in sorted(allgap, key=lambda g: -abs(g[4] - g[3]))[:12]:
                print('      sec %3d %-2s a=%6.2f  builder bridged Cl %.3f  mine %.3f  (Cd %.4f / %.4f)' % (g[0], g[1] or '', g[2], g[3], g[4], g[5], g[6]))
        out[b + '_gap'] = allgap
    json.dump(out, open(os.path.join(HERE, 'compare_working.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
