#!/usr/bin/env python3
"""Reviewer: do the profiles handed to XFOIL lie on the solid when they are set at the builder's own pitch?

For each of my five radii the nearest section of A and of B is taken, the STL is cut again at exactly that
section's radius (my own cutter, r01_cut.py), and the builder's XFOIL coordinates are placed in the unrolled
plane (u = r*theta, z): scaled by the builder's chord, x from the leading (high-z, larger-theta) edge toward the
trailing edge at the builder's pitch below the plane of rotation, y toward +z.
Then a rigid fit (rotation + translation, point-to-outline, body of the section only: 12 % .. 75 % of chord, away
from the reshaped edges) says by how many degrees the builder's profile would have to be turned to lie on the
solid.  That residual rotation is a true incidence error of the section as XFOIL sees it; it is independent of how
the chord line was defined.
Also reported: distance profile <-> solid over the body after a translation-only fit, the same near both edges,
and whether the XFOIL contour's upper side (first half of the file) is the +z side.
Output: review_overlay.json, review_overlay.png
"""
import json, os
import numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
import r01_cut as rc

HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(HERE, '..', 'xfoil_a', 'sections_a.json')))['sections']
B = json.load(open(os.path.join(HERE, '..', 'xfoil_b', 'sections_b.json')))['sections']
BZ = np.load(os.path.join(HERE, '..', 'xfoil_b', 'sections_b.npz'))
ra = np.array([s['r'] for s in A]); rb = np.array([s['r_mm'] for s in B])


def place(xy, chord, pitch_deg, LE):
    b = np.radians(pitch_deg)
    e = np.array([-np.cos(b), -np.sin(b)]); n = np.array([-np.sin(b), np.cos(b)])
    return LE + chord * (xy[:, :1] * e + xy[:, 1:2] * n)


def fit(xy, chord, pitch, Q, LE0, x_lo=0.12, x_hi=0.75):
    tree = cKDTree(Q)
    body = (xy[:, 0] > x_lo) & (xy[:, 0] < x_hi)

    def res(p, rot=True):
        P = place(xy[body], chord, pitch + (p[2] if rot else 0.0), LE0 + p[:2])
        return tree.query(P)[0]
    r0 = least_squares(lambda p: res(np.r_[p, 0.0], False), [0.0, 0.0])
    r1 = least_squares(res, [r0.x[0], r0.x[1], 0.0])
    P0 = place(xy, chord, pitch, LE0 + r0.x)
    d0 = tree.query(P0)[0]
    P1 = place(xy, chord, pitch + r1.x[2], LE0 + r1.x[:2])
    d1 = tree.query(P1)[0]
    x = xy[:, 0]
    out = dict(residual_rotation_deg=float(r1.x[2]),
               body_dist_rms_translation_only_mm=float(np.sqrt((d0[body] ** 2).mean())),
               body_dist_max_translation_only_mm=float(d0[body].max()),
               body_dist_rms_after_rotation_mm=float(np.sqrt((d1[body] ** 2).mean())),
               nose_dist_max_mm=float(d1[x < 0.05].max()), tail_dist_max_mm=float(d1[x > 0.85].max()))
    return out, P0, P1


rows = []; plots = []
for R in rc.RADII:
    for name in ('A', 'B'):
        if name == 'A':
            k = int(np.argmin(np.abs(ra - R))); s = A[k]
            xy = np.c_[s['profile_x'], s['profile_y']]; chord = s['chord']; pitch = s['pitch_deg']; r_sec = s['r']
        else:
            k = int(np.argmin(np.abs(rb - R))); s = B[k]
            xy = np.array(BZ['prof_%d' % k]); chord = s['chord_mm']; pitch = s['pitch_deg']; r_sec = s['r_cut_mm']
        row, arr = rc.analyse(r_sec)
        Q = arr['Q']; LE0 = arr['LE']
        f, P0, P1 = fit(xy, chord, pitch, Q, LE0)
        # which side is "upper" in the file: first point ... leading edge = upper side in XFOIL's convention
        ile = int(np.argmin(xy[:, 0]))
        first_half_is_plus_y = bool(xy[:ile, 1].mean() > xy[ile:, 1].mean())
        area = 0.5 * float(np.sum(xy[:-1, 0] * xy[1:, 1] - xy[1:, 0] * xy[:-1, 1]))
        o = dict(builder=name, r_review_mm=R, section_index=k, r_section_mm=r_sec, chord_builder_mm=chord,
                 pitch_builder_deg=pitch, chord_stl_farthest_mm=row['chord_farthest'],
                 chord_stl_circles_mm=row['chord_circles'], pitch_stl_farthest_deg=row['pitch_farthest'],
                 pitch_stl_circles_deg=row['pitch_circles'], thickness_stl_mm=row['thickness_median'],
                 thickness_builder_mm=s['thickness'] if name == 'A' else s['thickness_mm'],
                 le_high_z_at_larger_theta=row['le_high_z_is_at_larger_theta'],
                 stl_camber_max_frac=row['camber_max_frac'],
                 n_coords=int(len(xy)), first_half_of_file_is_plus_y_side=first_half_is_plus_y,
                 signed_area_x_to_y=area, x_min=float(xy[:, 0].min()), x_max=float(xy[:, 0].max()),
                 te_gap_over_chord=float(np.hypot(*(xy[0] - xy[-1]))), **f)
        rows.append(o); plots.append((name, R, Q, P0, P1))
        print(json.dumps(o))
json.dump(rows, open(os.path.join(HERE, 'review_overlay.json'), 'w'), indent=1)

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig, axs = plt.subplots(5, 2, figsize=(13, 16), dpi=110, facecolor='white')
for (name, R, Q, P0, P1), ax in zip(plots, axs.ravel()):
    ax.plot(Q[:, 0], Q[:, 1], '.', ms=1.0, color='#888888', label='solid (my cut)')
    ax.plot(P0[:, 0], P0[:, 1], '-', lw=0.9, color='#d62728' if name == 'A' else '#1f77b4',
            label='%s profile at its own pitch' % name)
    ax.set_aspect('equal'); ax.set_title('%s  r = %.0f mm' % (name, R), fontsize=10)
    ax.set_xlabel('u = r theta (mm)'); ax.set_ylabel('z (mm)'); ax.legend(fontsize=7, loc='upper left')
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'review_overlay.png'))
