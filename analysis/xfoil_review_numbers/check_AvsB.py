#!/usr/bin/env python3
"""Reviewer: builder A's and builder B's section polars at the same radius and the same PHYSICAL flow angle.
(The two use different chord lines, so alpha_B = alpha_A - (pitch_A - pitch_B).)"""
import json, numpy as np, mystrip as ms
A, RA = ms.load_A(); B, RB = ms.load_B()
out = {}
for rr in (45.0, 55.0, 65.0, 72.65, 80.0, 85.0, 90.0, 94.9, 100.0, 102.2):
    ia = int(np.argmin(abs(A.r*1e3 - rr))); ib = int(np.argmin(abs(B.r*1e3 - A.r[ia]*1e3)))
    dp = np.degrees(A.beta[ia] - B.beta[ib])
    print('r = %.2f mm (A sec %d, B sec %d): pitch A %.2f, B %.2f (offset %.2f deg), chord A %.2f B %.2f mm, Re A %.0f, B %.0f..%.0f' % (
        A.r[ia]*1e3, ia, ib, np.degrees(A.beta[ia]), np.degrees(B.beta[ib]), dp, A.c[ia]*1e3, B.c[ib]*1e3, RA['per_section'][ia]['Re'], B.re_lo[ib], B.re_hi[ib]))
    rows = []
    for va in (0.0, 1.5, 2.5, 3.2, 4.0, 4.5, 5.0, 5.5, 6.0, 7.0):
        phi = np.degrees(np.arctan2(va, A.U[ia]))
        aA = np.degrees(A.beta[ia]) - phi; aB = np.degrees(B.beta[ib]) - phi
        W = np.hypot(va, A.U[ia])
        alA = np.full(A.n, aA); alB = np.full(B.n, aB)
        clA, cdA = A.coef(alA, np.full(A.n, W)); clB, cdB = B.coef(alB, np.full(B.n, W))
        rows.append((va, aA, clA[ia], cdA[ia], aB, clB[ib], cdB[ib]))
    print('   v_a   alpha_A  Cl_A   Cd_A  | alpha_B  Cl_B   Cd_B  | dCl')
    for q in rows:
        print('   %.1f  %7.2f %6.3f %6.4f | %7.2f %6.3f %6.4f | %+.3f' % (q + (q[5]-q[2],)))
    out['%g' % rr] = [list(map(float, q)) for q in rows]
json.dump(out, open('check_AvsB.json', 'w'), indent=1)
