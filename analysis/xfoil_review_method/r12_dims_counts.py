#!/usr/bin/env python3
"""Reviewer: (1) dimensional scaling of the strip sums (my solver, which reproduces both builders' sums to four
digits): rho x 2 -> thrust x 2; rpm x 2 with the flow x 2 (same inflow angles, Re-independent polar) -> thrust x 4,
power x 8; operating flow x 2.  (2) recount of the convergence figures quoted by the builders, from their
stored polars.  (3) post-stall model: both assembled polars against Hoerner's plate at 30, 45, 60, 90 deg and
the largest step between neighbouring table angles (continuity of the hand-over).
Output: review_dims_counts.json"""
import json, math, os, sys
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import r06_strip as S
import r05_load as L
out = {}
# ---- (1)
r = np.linspace(0.045, 0.100, 56); dr = np.full_like(r, r[1] - r[0]); c = np.full_like(r, 0.05)
pitch = 30.0 - 150.0 * (r - 0.045)
pol = lambda a, W: (2 * math.pi * np.sin(np.radians(a)), np.full_like(np.asarray(a, float), 0.02))   # noqa: E731
base = S.Strips(r, dr, c, pitch, pol)
T1, M1, _ = base.prescribed(200.0); o1 = base.operating(1.18)
S.RHO = 2.4
b2 = S.Strips(r, dr, c, pitch, pol); T2, M2, _ = b2.prescribed(200.0); o2 = b2.operating(1.18)
S.RHO = 1.2; S.OMEGA = 2 * S.OMEGA
b3 = S.Strips(r, dr, c, pitch, pol); T3, M3, _ = b3.prescribed(400.0); o3 = b3.operating(1.18, va_max=24.0, n_scan=800)
S.OMEGA = S.OMEGA / 2
out['dimensional'] = dict(rho_x2_thrust_ratio=T2 / T1, rho_x2_torque_ratio=M2 / M1, rho_x2_operating_flow_ratio=o2['cfm'] / o1['cfm'],
                          rho_x2_operating_thrust_ratio=o2['thrust_N'] / o1['thrust_N'],
                          rpm_x2_thrust_ratio=T3 / T1, rpm_x2_torque_ratio=M3 / M1,
                          rpm_x2_operating_flow_ratio=o3['cfm'] / o1['cfm'], rpm_x2_operating_thrust_ratio=o3['thrust_N'] / o1['thrust_N'])
print(json.dumps(out['dimensional']))
# ---- (2)
ta, secs, pols, mA, rtip = L.A()
att = sum(len(p['points']) for p in pols); conv = sum(sum(q['conv'] for q in p['points']) for p in pols)
grid = np.round(np.arange(-12.0, 18.01, 0.5), 3)
never = 0
for p in pols:
    ok = set(round(q['alpha'], 3) for q in p['points'] if q['conv'])
    never += sum(1 for a in grid if float(a) not in ok)
n_used = sum(i['n_used'] for i in mA.info); n_int = sum(i['n_interp'] for i in mA.info)
out['A_counts'] = dict(attempted=att, converged=conv, grid_points=len(pols) * len(grid), grid_never_converged=never,
                       grid_used_from_xfoil=n_used, grid_interpolated=n_int,
                       sections_cut_at_long_gap=int(sum(bool(i['gaps_cut']) for i in mA.info)),
                       restarts=int(sum(p['restarts'] for p in pols)))
print('A', json.dumps(out['A_counts']))
sb, psB = L.B()
n5 = {k: p for k, p in sb.POL.items() if k.startswith('n5_')}
nominal = sb.PMETA['nominal_points'] * len(n5)
convb = sum(len(p['alpha']) for p in n5.values())
long_holes = sum(1 for p in n5.values() if len(p['alpha']) > 1 and np.max(np.diff(p['alpha'])) > 2.0 + 1e-9)
miss_0_4 = 0; miss = 0
g = np.round(np.arange(-14, 20.001, 0.25), 3)
for p in n5.values():
    a = set(np.round(p['alpha'], 3).tolist())
    for x in g:
        if float(x) not in a:
            miss += 1; miss_0_4 += (0.0 <= x <= 4.0)
out['B_counts'] = dict(polars=len(n5), nominal_points=nominal, converged=convb, fraction=convb / nominal, not_converged=miss,
                       not_converged_between_0_and_4deg=int(miss_0_4), polars_with_hole_longer_than_2deg=long_holes,
                       hangs=int(sum(p['hangs'] for p in n5.values())),
                       start_angles={str(k): int(v) for k, v in zip(*np.unique([p['start'] for p in n5.values()], return_counts=True))})
print('B', json.dumps(out['B_counts']))
# ---- (3)
def hoerner(a):
    s = math.sin(math.radians(a)); cn = 1.0 / (0.222 + 0.283 / abs(s)) * (1 if s > 0 else -1)
    return cn * math.cos(math.radians(a)), abs(cn * s)
rows = []
for a in (30.0, 45.0, 60.0, 90.0, -30.0):
    ia = int(np.argmin(np.abs(ta.AL - a))); ib = int(np.argmin(np.abs(sb.AG - a)))
    h = hoerner(a)
    rows.append(dict(alpha=a, hoerner_cl=h[0], hoerner_cd=h[1],
                     A_cl_min=float(mA.cl[:, ia].min()), A_cl_max=float(mA.cl[:, ia].max()),
                     A_cd_min=float(mA.cd[:, ia].min()), A_cd_max=float(mA.cd[:, ia].max()),
                     B_cl_min=float(psB.CL[0][:, ib].min()), B_cl_max=float(psB.CL[0][:, ib].max()),
                     B_cd_min=float(psB.CD[0][:, ib].min()), B_cd_max=float(psB.CD[0][:, ib].max())))
    print(json.dumps(rows[-1]))
out['post_stall'] = rows
# continuity: largest |dCl| between neighbouring table angles, per degree, outside -12..20
mA_step = np.abs(np.diff(mA.cl, axis=1)) / (ta.AL[1] - ta.AL[0])
mB_step = np.abs(np.diff(psB.CL[0], axis=1)) / (sb.AG[1] - sb.AG[0])
selA = (ta.AL[:-1] > 18.0) | (ta.AL[:-1] < -12.5); selB = (sb.AG[:-1] > 20.0) | (sb.AG[:-1] < -14.5)
out['hand_over_continuity'] = dict(A_max_dcl_per_deg_beyond_xfoil_range=float(mA_step[:, selA].max()),
                                   B_max_dcl_per_deg_beyond_xfoil_range=float(mB_step[:, selB].max()),
                                   A_max_dcl_per_deg_inside=float(mA_step[:, ~selA].max()),
                                   B_max_dcl_per_deg_inside=float(mB_step[:, ~selB].max()))
print(json.dumps(out['hand_over_continuity']))
# static: where does each section sit (pitch) relative to the end of its XFOIL data
amaxA = np.array([i['a_max'] if i['a_max'] is not None else -99 for i in mA.info])
out['static_case'] = dict(A_sections_with_pitch_beyond_xfoil_end=int((mA.beta > amaxA).sum()), A_sections=int(mA.n),
                          A_median_xfoil_end_deg=float(np.median(amaxA)),
                          A_sections_whose_polar_ends_below_10deg=int((amaxA < 10).sum()))
print(json.dumps(out['static_case']))
json.dump(out, open(os.path.join(HERE, 'review_dims_counts.json'), 'w'), indent=1)
