#!/usr/bin/env python3
"""Reviewer check (1): my XFOIL runs (mypolars/) against the builders' polar tables.

For every converged point of a builder (same section, same settings, same angle):
    same     I have a converged solution with |dCl| <= 0.005 and |dCd| <= 0.0005
    close    ... |dCl| <= 0.03 and |dCd| <= 0.003
    other    I converge at that angle, but on a different solution
    failed   I tried that angle and nothing converged
    n/a      angle not on my grid
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
AN = os.path.dirname(HERE)
MP = os.path.join(HERE, 'mypolars')
SEC_A = [0, 5, 35, 65, 95, 120, 125, 155, 185, 205, 230, 235]
SEC_B = [0, 5, 35, 75, 105, 125, 130, 155, 175, 215, 225, 247]


def mine(b, case, i, lv=None):
    fn = os.path.join(MP, '%s_%s_%03d%s.json' % (b, case, i, '' if lv is None else '_' + lv))
    if not os.path.exists(fn):
        return None
    p = json.load(open(fn))
    sol = {}
    att = set()
    for q in p['points']:
        a = round(q['alpha'], 3)
        att.add(a)
        if q['conv']:
            sol.setdefault(a, []).append((q['cl'], q['cd'], q['march']))
    p['sol'] = sol
    p['attempted'] = att
    return p


def builder_points(b, case, i, lv=None):
    """list of (alpha, cl, cd, tag) converged points of the builder, and the set of angles he tried and failed"""
    if b == 'A':
        fn = os.path.join(AN, 'xfoil_a', 'polars', case, 'sec_%03d.json' % i)
        if not os.path.exists(fn):
            return None, None, None
        p = json.load(open(fn))
        pts = [(round(q['alpha'], 3), q['cl'], q['cd'], q['march']) for q in p['points'] if q['conv']]
        okset = set(a for a, _, _, _ in pts)
        failed = set(round(q['alpha'], 3) for q in p['points'] if not q['conv']) - okset
        return pts, failed, p
    fn = os.path.join(AN, 'xfoil_b', 'polars', '%s_%03d_%s.json' % (case, i, lv))
    if not os.path.exists(fn):
        return None, None, None
    p = json.load(open(fn))
    pts = [(round(a, 3), cl, cd, 'b') for a, cl, cd in zip(p['alpha'], p['cl'], p['cd'])]
    okset = set(a for a, _, _, _ in pts)
    failed = set(round(t[0], 3) for t in p['tried'] if not t[1]) - okset
    return pts, failed, p


def classify(pts, m):
    c = dict(same=0, close=0, other=0, failed=0, na=0)
    detail = []
    for a, cl, cd, tag in pts:
        if a not in m['attempted']:
            c['na'] += 1
            continue
        s = m['sol'].get(a)
        if not s:
            c['failed'] += 1; detail.append((a, cl, cd, 'failed', None)); continue
        d = min(s, key=lambda t: abs(t[0] - cl) + 10 * abs(t[1] - cd))
        if abs(d[0] - cl) <= 0.005 and abs(d[1] - cd) <= 0.0005:
            c['same'] += 1
        elif abs(d[0] - cl) <= 0.03 and abs(d[1] - cd) <= 0.003:
            c['close'] += 1
        else:
            c['other'] += 1; detail.append((a, cl, cd, 'other', d))
    return c, detail


def main():
    res = {}
    tot = {}
    print('builder case section level | builder converged pts | same close other failed n/a | I converge where builder failed / builder failed angles on my grid')
    pairs = [('A', 'base', 'base'), ('A', 'baseq', 'base'), ('A', 'n9', 'n9'), ('A', 'trip', 'trip'),
             ('B', 'base', 'n5'), ('B', 'n9', 'n9'), ('B', 'trip', 'turb'), ('B', 'pan', None), ('A', 'pan', None),
             ('B', 'p300', 'p240'), ('A', 'p300', None)]
    for b, mycase, bcase in pairs:
        if bcase is None:
            continue
        for i in (SEC_A if b == 'A' else SEC_B):
            for lv in ([None] if b == 'A' else ['lo', 'hi']):
                m = mine(b, mycase, i, lv)
                pts, failed, p = builder_points(b, bcase, i, lv)
                if m is None or pts is None:
                    continue
                if mycase == 'p300':
                    continue            # different panel counts (300 vs 240): not a like-for-like confirmation
                c, det = classify(pts, m)
                nf = [a for a in failed if a in m['attempted']]
                nfc = [a for a in nf if a in m['sol']]
                key = '%s %s' % (b, mycase)
                t = tot.setdefault(key, dict(same=0, close=0, other=0, failed=0, na=0, n=0, bfail=0, bfail_conv=0))
                for k in c:
                    t[k] += c[k]
                t['n'] += len(pts); t['bfail'] += len(nf); t['bfail_conv'] += len(nfc)
                res['%s_%s_%03d%s' % (b, mycase, i, '' if lv is None else '_' + lv)] = dict(
                    counts=c, n=len(pts), builder_failed_on_my_grid=len(nf), of_which_i_converge=len(nfc),
                    other=[[a, cl, cd, d[0], d[1], d[2]] for a, cl, cd, kind, d in det if kind == 'other'],
                    failed=[[a, cl, cd] for a, cl, cd, kind, d in det if kind == 'failed'])
                print('%s %-5s %3d %-2s | %3d | %3d %3d %3d %3d %3d | %d / %d' % (
                    b, mycase, i, lv or '', len(pts), c['same'], c['close'], c['other'], c['failed'], c['na'], len(nfc), len(nf)))
    print()
    print('TOTALS (builder converged points that fall on an angle I ran)')
    for key, t in tot.items():
        n = t['n'] - t['na']
        print('%-8s builder pts %5d on my grid %5d: same %5d (%.1f %%), close %4d (%.1f %%), other solution %4d (%.1f %%), not converged by me %4d (%.1f %%) | builder-failed angles %d, of which I converge %d' % (
            key, t['n'], n, t['same'], 100 * t['same'] / max(n, 1), t['close'], 100 * t['close'] / max(n, 1), t['other'], 100 * t['other'] / max(n, 1),
            t['failed'], 100 * t['failed'] / max(n, 1), t['bfail'], t['bfail_conv']))
    json.dump(dict(per_polar=res, totals=tot), open(os.path.join(HERE, 'compare_polars.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
