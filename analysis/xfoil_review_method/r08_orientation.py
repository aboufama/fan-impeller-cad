#!/usr/bin/env python3
"""Reviewer: orientation check, corrected thin-aerofoil part (replaces the 'review' block written by
r04_xfoil_checks.py, whose mid-line was wrongly pinned to y = 0 at both ends of my hull chord; the hull chord ends
on the corners of the blunt edges, up to half a thickness off the mid-line, so pinning bent the last 4 % of the
mid-line and moved the zero-lift angle by several degrees).  Here the mid-line of the solid is used between 6 %
and 94 % of chord and continued along its end tangents; alpha is measured from my hull chord (x axis).

phi0 = inflow angle (above the plane of rotation, i.e. atan(v_a / U)) at which the section has zero inviscid lift
     = pitch - alpha_zero_lift.  Builders: XFOIL inviscid on their coordinate files (from review_xfoil.json).
"""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
o = json.load(open(os.path.join(HERE, 'review_xfoil.json')))
cuts = {c['R']: c for c in json.load(open(os.path.join(HERE, 'review_cuts.json')))}
CZ = np.load(os.path.join(HERE, 'review_cuts.npz'))


def alpha0(x, y):
    th = np.linspace(0, np.pi, 4001); xx = 0.5 * (1 - np.cos(th))
    dydx = np.gradient(np.interp(xx, x, y), xx)
    f = dydx * (np.cos(th) - 1.0)
    return float(np.degrees(-np.sum(0.5 * (f[1:] + f[:-1]) * np.diff(th)) / np.pi))


def midline(R):
    c = cuts[R]['chord_farthest']
    xm = CZ['xm_%g' % R] / c; ym = 0.5 * (CZ['yu_%g' % R] + CZ['yl_%g' % R]) / c
    m = (xm > 0.06) & (xm < 0.94)
    co = np.polyfit(xm[m], ym[m], 8)
    xs = np.linspace(0, 1, 801); xc = np.clip(xs, 0.06, 0.94)
    ys = np.polyval(co, xc) + np.polyval(np.polyder(co), xc) * (xs - xc)
    return xs, ys


rows = []
for rec in o['sections']:
    R = rec['R']; p = cuts[R]['pitch_farthest']
    xs, ys = midline(R)
    a_cut = alpha0(xs, ys)
    a_flip = alpha0(xs, -ys)                 # profile handed over upside down (pressure side up)
    a_rev = alpha0(1 - xs[::-1], ys[::-1])   # back to front (trailing edge taken as the nose), same side up
    rec['review'] = dict(pitch_hull_chord=p, thin_alpha0_as_cut=a_cut, phi0_as_cut=p - a_cut,
                         phi0_if_upside_down=p - a_flip, phi0_if_back_to_front=p - a_rev)
    rows.append((R, rec['A']['phi0_inviscid_zero_lift_inflow_angle'], rec['B']['phi0_inviscid_zero_lift_inflow_angle'],
                 p - a_cut, p - a_flip, p - a_rev, rec['A']['inviscid_cl_at_0'], rec['B']['inviscid_cl_at_0']))
    print('R %5.1f  phi0 (deg): A %.2f  B %.2f | mine, thin aerofoil on the solid mid-line %.2f | if upside down %.2f | '
          'if back to front %.2f || inviscid CL at alpha 0: A %.3f B %.3f' % rows[-1])
json.dump(o, open(os.path.join(HERE, 'review_xfoil.json'), 'w'), indent=1)
