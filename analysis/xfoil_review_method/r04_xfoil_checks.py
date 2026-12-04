#!/usr/bin/env python3
"""Reviewer: XFOIL checks run by me (own runner r03_xf.py), at the builders' sections nearest to my five radii.

 1. ORIENTATION.  Inviscid XFOIL lift of each builder's coordinate file at alpha = 0 and 4 deg gives its zero-lift
    angle; pitch minus that angle is the inflow angle phi0 at which the section carries no (inviscid) lift.  The
    same phi0 is computed without any builder input in r08_orientation.py: thin-aerofoil theory on MY mid-line of
    the solid (r01_cut.py), once as cut (leading edge = high-z edge, +y toward +z) and once for the two possible
    mistakes (profile upside down; profile back to front).  A wrong orientation would show as a phi0 that is off
    by several degrees.
 2. REPRODUCTION.  Each builder's own settings (A: 220 panels, Re fixed; B: 160 panels, Re_lo), march up and
    down from a small angle; compared point by point with the builder's stored converged values.
 3. SHAPE ONLY.  B's profile run with A's settings (Re of A's section, 220 panels) so that the two differ only in
    the profile handed to XFOIL (nose shape, tail closure, 0.3 mm of chord).
Angles are also given in a common frame (inflow angle phi at which the section sits at that alpha is
pitch - alpha; "alpha_common" = alpha - (own pitch - pitch of B's chord line)).
Output: review_xfoil.json
"""
import json, math, os, sys
import numpy as np
from multiprocessing import Pool

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import r03_xf as X

OMEGA = 1250.0 * 2 * math.pi / 60.0
NU = 1.5e-5
RADII = [45.0, 60.0, 75.0, 90.0, 102.0]
DA = os.path.join(HERE, '..', 'xfoil_a'); DB = os.path.join(HERE, '..', 'xfoil_b')


def march(coords, re_, npanel, ncrit=5.0, xtr=None, a0=1.0, a_hi=14.0, a_lo=-6.0, step=0.25):
    """up from a0 and down from a0 (separate processes, continuation); failed points retried once from a fresh
    boundary layer.  Returns {alpha: (cl, cd)} of converged points and the list of failed angles."""
    good = {}; failed = set()
    for seq in (np.arange(a0, a_hi + 1e-9, step), np.arange(a0, a_lo - 1e-9, -step)):
        seq = [round(float(a), 3) for a in seq]
        k = 0
        while k < len(seq):
            res, info = X.run(coords, seq[k:], re_=re_, ncrit=ncrit, xtr=xtr, npanel=npanel, timeout=150)
            n_seen = 0
            for r in res:
                if r['cl'] is None and r['rms'] is None:
                    break
                n_seen += 1
                if r['conv']:
                    good[r['alpha']] = (r['cl'], r['cd'])
                else:
                    failed.add(r['alpha'])
            if n_seen >= len(seq) - k:
                break
            failed.add(seq[k + n_seen])          # the point XFOIL died or hung on
            k += n_seen + 1
    # second pass: failed points from scratch, one process each angle group
    todo = sorted(a for a in failed if a not in good)
    if todo:
        res, info = X.run(coords, todo, re_=re_, ncrit=ncrit, xtr=xtr, npanel=npanel, timeout=150,
                          init_before_each=True)
        for r in res:
            if r['conv']:
                good[r['alpha']] = (r['cl'], r['cd'])
    still = sorted(a for a in failed if a not in good)
    return good, still


def job(args):
    tag, coords, re_, npanel = args
    good, still = march(coords, re_, npanel)
    return tag, {'%.3f' % a: v for a, v in sorted(good.items())}, still


def thin_aerofoil_alpha0(x, y):
    """zero-lift angle (deg) of a mid-line y(x), x in 0..1 from the leading edge (thin-aerofoil theory)."""
    th = np.linspace(0, np.pi, 2001)
    xx = 0.5 * (1 - np.cos(th))
    dydx = np.gradient(np.interp(xx, x, y), xx)
    f = dydx * (np.cos(th) - 1.0)
    return float(np.degrees(-np.sum(0.5 * (f[1:] + f[:-1]) * np.diff(th)) / np.pi))


def main():
    A = json.load(open(os.path.join(DA, 'sections_a.json')))['sections']
    B = json.load(open(os.path.join(DB, 'sections_b.json')))['sections']
    BZ = np.load(os.path.join(DB, 'sections_b.npz'))
    PB = json.load(open(os.path.join(DB, 'polars_b.json')))['polars']
    ra = np.array([s['r'] for s in A]); rb = np.array([s['r_mm'] for s in B])
    out = {'radii': RADII, 'sections': []}
    jobs = []
    for R in RADII:
        ja = int(np.argmin(np.abs(ra - R))); jb = int(np.argmin(np.abs(rb - R)))
        sa, sbb = A[ja], B[jb]
        xa = np.c_[sa['profile_x'], sa['profile_y']]; xb = np.array(BZ['prof_%d' % jb])
        re_a = math.hypot(OMEGA * sa['r'] * 1e-3, 3.2) * sa['chord'] * 1e-3 / NU
        re_b_lo = OMEGA * sbb['r_mm'] * 1e-3 * sbb['chord_mm'] * 1e-3 / NU
        pa = json.load(open(os.path.join(DA, 'polars', 'base', 'sec_%03d.json' % ja)))
        rec = dict(R=R, A=dict(i=ja, r=sa['r'], pitch=sa['pitch_deg'], chord=sa['chord'], Re=re_a, Re_stored=pa['Re']),
                   B=dict(i=jb, r=sbb['r_mm'], pitch=sbb['pitch_deg'], chord=sbb['chord_mm'], Re_lo=re_b_lo,
                          Re_lo_stored=PB['n5_%03d_lo' % jb]['Re']))
        # ---- 1. orientation
        for nm, xy, pitch in (('A', xa, sa['pitch_deg']), ('B', xb, sbb['pitch_deg'])):
            res, _ = X.run(xy, [0.0, 4.0], npanel=200)
            cl0, cl4 = res[0]['cl'], res[1]['cl']
            a0 = -cl0 / ((cl4 - cl0) / 4.0)
            rec[nm].update(inviscid_cl_at_0=cl0, inviscid_cl_at_4=cl4, inviscid_alpha_zero_lift=a0,
                           phi0_inviscid_zero_lift_inflow_angle=pitch - a0)
        # (the builder-independent zero-lift angle of the solid's mid-line is added by r08_orientation.py)
        out['sections'].append(rec)
        jobs += [('A_own_%g' % R, xa, re_a, 220), ('B_own_%g' % R, xb, re_b_lo, 160), ('B_asA_%g' % R, xb, re_a, 220)]
        print('R %5.1f  inviscid zero-lift inflow angle phi0: A %.2f  B %.2f deg' % (R, rec['A']['phi0_inviscid_zero_lift_inflow_angle'],
              rec['B']['phi0_inviscid_zero_lift_inflow_angle']), flush=True)
    json.dump(out, open(os.path.join(HERE, 'review_xfoil.json'), 'w'), indent=1)
    # ---- 2 / 3. viscous marches, 3 worker processes
    runs = {}
    with Pool(3) as pool:
        for tag, good, still in pool.imap_unordered(job, jobs):
            runs[tag] = dict(points=good, failed=still)
            print(tag, 'converged', len(good), 'failed', len(still), flush=True)
    out['runs'] = runs
    # comparison with the stored polars
    cmp_rows = []
    for rec in out['sections']:
        R = rec['R']
        pa = json.load(open(os.path.join(DA, 'polars', 'base', 'sec_%03d.json' % rec['A']['i'])))
        stored_a = {}
        for q in pa['points']:
            if q['conv'] and q.get('cl') is not None:
                stored_a.setdefault(round(q['alpha'], 3), []).append((q['cl'], q['cd'], q['march']))
        pb = PB['n5_%03d_lo' % rec['B']['i']]
        stored_b = {round(a, 3): (cl, cd) for a, cl, cd in zip(pb['alpha'], pb['cl'], pb['cd'])}
        for nm, stored, mine in (('A', stored_a, runs['A_own_%g' % R]['points']),
                                 ('B', stored_b, runs['B_own_%g' % R]['points'])):
            n = 0; close = 0; dmax = 0.0; dd = []
            for k, (cl, cd) in mine.items():
                a = round(float(k), 3)
                if a in stored:
                    vals = stored[a] if nm == 'A' else [stored[a]]
                    d = min(abs(v[0] - cl) for v in vals)
                    n += 1; close += d < 0.02; dmax = max(dmax, d); dd.append(d)
            cmp_rows.append(dict(R=R, builder=nm, common_points=n, within_0p02_in_cl=int(close),
                                 max_abs_dcl=dmax, median_abs_dcl=float(np.median(dd)) if dd else None,
                                 mine_converged=len(mine), stored_converged=len(stored)))
            print('reproduction', cmp_rows[-1], flush=True)
    out['reproduction'] = cmp_rows
    json.dump(out, open(os.path.join(HERE, 'review_xfoil.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
