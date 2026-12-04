#!/usr/bin/env python3
"""Reviewer: where do the A-B differences and the odd sensitivities come from?  (uses the builders' stored polars and
their own assembly / solver functions, read-only)

 a  A's rule "a gap longer than 2 deg ends the polar, flat plate beyond it" applied to A's sensitivity cases:
    Ncrit 9, Re x 0.8, forced transition, each against the baseline on the same 24 sections, with the rule
    (gap_max = 2, as reported by A) and without it (all gaps between converged neighbours interpolated)
 b  share of A's operating-point thrust that sits on an interval between converged angles wider than 0.75 deg
    (A reports this only for the prescribed sweep; B reports 36 / 59 / 50 %)
 c  Prandtl tip loss: A counts the flow as sum(F v_a dA), B as sum(v_a dA); both recomputed both ways
 d  thrust carried by the outermost 0.5 mm that A leaves out (from B's strips)
 e  nose shape: lift at fixed angles around the lift rise, A base vs A semicircle (lecirc), B base vs B 2:1 ellipse
 f  B's sections on the lower XFOIL branch: B's own envelope numbers repeated, plus the share of B's sections
    whose stored value at 6 deg is more than 0.05 below the highest converged value within 1 mm
Output: review_attribution.json
"""
import json, math, os, sys
import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import r05_load as L

out = {}
ta, secs, pols, mA, rtip = L.A()
sb, psB = L.B()
cfd = json.load(open(os.path.join(HERE, '..', 'flowviz', 'cfd_radial_profiles.json')))
ta.CFD_DATA = cfd
CFM = 2118.88

# ---------------------------------------------------------------- a
tenth = list(range(ta.TENTH_OFFSET, len(secs), 10))
sec10 = [secs[i] for i in tenth]


def loadA(case):
    return [json.load(open(os.path.join(L.DA, 'polars', case, 'sec_%03d.json' % i))) for i in tenth]


res_a = {}
for gm, tag in ((2.0, 'rule_as_reported_gap_max_2deg'), (99.0, 'all_gaps_interpolated')):
    base10 = ta.summary(ta.Model(sec10, loadA('base'), dr_factor=10.0, gap_max=gm), rtip, 'b')
    row = {'baseline_10th': dict(T200=base10['thrust_at_cfm']['200'], T0=base10['thrust_at_cfm']['0'],
                                 zero=base10['zero_thrust_cfm'], op118=base10['operating']['1.18']['cfm'],
                                 cfd=base10['cfd_inflow']['thrust_N'])}
    for case in ('n9', 're08', 'trip', 'lecirc'):
        pc = loadA(case)
        m = ta.Model(sec10, pc, dr_factor=10.0, gap_max=gm)
        s = ta.summary(m, rtip, case)
        n_used = sum(i['n_used'] for i in m.info); n_grid = len(pc) * len(ta.GRID)
        row[case] = dict(T200=s['thrust_at_cfm']['200'], T200_pct=ta.pct(s['thrust_at_cfm']['200'], base10['thrust_at_cfm']['200']),
                         T0_pct=ta.pct(s['thrust_at_cfm']['0'], base10['thrust_at_cfm']['0']),
                         zero=s['zero_thrust_cfm'],
                         op118_pct=ta.pct(s['operating']['1.18']['cfm'], base10['operating']['1.18']['cfm']),
                         cfd=s['cfd_inflow']['thrust_N'],
                         cfd_pct=ta.pct(s['cfd_inflow']['thrust_N'], base10['cfd_inflow']['thrust_N']),
                         share_of_grid_used_from_xfoil=n_used / n_grid,
                         sections_cut_at_a_long_gap=int(sum(bool(i['gaps_cut']) for i in m.info)))
    res_a[tag] = row
    print(tag, json.dumps(row))
# the same question for the full baseline
full2 = ta.summary(mA, rtip, 'full')
full99 = ta.summary(ta.Model(secs, pols, gap_max=99.0), rtip, 'full99')
res_a['full_baseline'] = {k: dict(T0=s['thrust_at_cfm']['0'], T175=s['thrust_at_cfm']['175'], T200=s['thrust_at_cfm']['200'],
                                  T435=s['thrust_at_cfm']['435'], zero=s['zero_thrust_cfm'],
                                  op={kk: (v['cfm'], v['thrust_N']) for kk, v in s['operating'].items()},
                                  cfd=s['cfd_inflow'])
                          for k, s in (('rule_gap_max_2deg', full2), ('all_gaps_interpolated', full99))}
print('A full baseline', json.dumps(res_a['full_baseline']))
out['a_gap_rule'] = res_a

# ---------------------------------------------------------------- b
res_b = {}
for name, kp in ta.CLOSURES:
    o = ta.operating(mA, kp, r_tip=rtip)
    al = o['radial']['alpha']; dT = np.abs(o['radial']['dT_dr']) * mA.dr
    cat = np.zeros(mA.n, int)        # 0 xfoil (neighbours <= 0.75 apart), 1 interpolated wider gap, 2 flat plate / beyond block
    width = np.zeros(mA.n)
    for j, inf in enumerate(mA.info):
        au = np.array([u[0] for u in inf['used']])
        if len(au) < 2 or al[j] < au[0] or al[j] > au[-1]:
            cat[j] = 2; continue
        k = int(np.searchsorted(au, al[j]))
        k = min(max(k, 1), len(au) - 1)
        width[j] = au[k] - au[k - 1]
        cat[j] = 0 if width[j] <= 0.75 + 1e-9 else 1
    res_b['%.2f' % kp] = dict(share_xfoil=float(dT[cat == 0].sum() / dT.sum()),
                              share_interpolated_gap_wider_than_0p75deg=float(dT[cat == 1].sum() / dT.sum()),
                              share_flat_plate=float(dT[cat == 2].sum() / dT.sum()),
                              strips_interpolated=int((cat == 1).sum()), strips_flat=int((cat == 2).sum()),
                              alpha_min=float(al.min()), alpha_median=float(np.median(al)), alpha_max=float(al.max()))
print('A operating-point thrust by polar source', json.dumps(res_b))
cfA = ta.cfd_inflow(mA, cfd)
al = cfA['alpha']; dT = np.abs(cfA['dT_dr']) * mA.dr; cat = np.zeros(mA.n, int)
for j, inf in enumerate(mA.info):
    au = np.array([u[0] for u in inf['used']])
    if len(au) < 2 or al[j] < au[0] or al[j] > au[-1]:
        cat[j] = 2; continue
    k = min(max(int(np.searchsorted(au, al[j])), 1), len(au) - 1)
    cat[j] = 0 if au[k] - au[k - 1] <= 0.75 + 1e-9 else 1
res_b['cfd_inflow'] = dict(share_xfoil=float(dT[cat == 0].sum() / dT.sum()),
                           share_interpolated=float(dT[cat == 1].sum() / dT.sum()),
                           share_flat_plate=float(dT[cat == 2].sum() / dT.sum()))
print('A cfd-inflow thrust by polar source', json.dumps(res_b['cfd_inflow']))
out['b_A_operating_point_sources'] = res_b

# ---------------------------------------------------------------- c
res_c = {}
for name, kp in ta.CLOSURES:
    o0 = ta.operating(mA, kp, r_tip=rtip); o1 = ta.operating(mA, kp, tiploss=True, r_tip=rtip)
    qa_plain = float((o1['radial']['va'] * 2 * math.pi * mA.r * mA.dr).sum()) * CFM
    b0 = sb.operating_point(psB, kp); b1 = sb.operating_point(psB, kp, tiploss=True, detail=True)
    # B with F-weighted flow: recompute F as B does
    phi = np.radians(b1['sections']['phi_deg'])
    f = (sb.NB / 2) * (sb.R_TIP - sb.r) / (sb.r * np.maximum(np.sin(phi), 1e-6))
    F = (2 / np.pi) * np.arccos(np.clip(np.exp(-f), 0, 1))
    qb_F = float((F * b1['sections']['v_a'] * 2 * math.pi * sb.r * sb.dr).sum()) * CFM
    res_c['%.2f' % kp] = dict(A_no_tiploss_cfm=o0['cfm'], A_tiploss_cfm_as_reported_F_weighted=o1['cfm'],
                              A_tiploss_cfm_plain_sum=qa_plain, A_tiploss_thrust=o1['thrust_N'], A_thrust=o0['thrust_N'],
                              B_no_tiploss_cfm=b0['cfm'], B_tiploss_cfm_as_reported_plain_sum=b1['cfm'],
                              B_tiploss_cfm_F_weighted=qb_F, B_tiploss_thrust=b1['thrust_N'], B_thrust=b0['thrust_N'])
print('tip loss', json.dumps(res_c))
out['c_tip_loss_flow_accounting'] = res_c

# ---------------------------------------------------------------- d
res_d = {}
outer = sb.r > mA.r[-1] + mA.dr[-1] / 2
inner = sb.r < mA.r[0] - mA.dr[0] / 2
for q in (0.0, 175.0, 200.0, 435.0):
    p = sb.prescribed(psB, q, detail=True)
    dT = p['sections']['dT_dr'] * sb.dr
    res_d['prescribed_%g' % q] = dict(total=float(dT.sum()), outside_A_tip_stop=float(dT[outer].sum()),
                                      n_strips=int(outer.sum()))
for kp in (0.5, 1.18, 2.0):
    o = sb.operating_point(psB, kp, detail=True)
    dT = o['sections']['dT_dr'] * sb.dr
    dQ = o['sections']['v_a'] * 2 * math.pi * sb.r * sb.dr * CFM
    res_d['op_%g' % kp] = dict(thrust_total=float(dT.sum()), thrust_outside_A_tip_stop=float(dT[outer].sum()),
                               cfm_total=float(dQ.sum()), cfm_outside_A_tip_stop=float(dQ[outer].sum()))
cb = sb.cfd_inflow(psB)
dT = cb['sections']['dT_dr'] * sb.dr
res_d['cfd_inflow'] = dict(total=float(dT.sum()), outside_A_tip_stop=float(dT[outer].sum()))
res_d['area_outside_A_tip_stop_share'] = float((2 * math.pi * sb.r * sb.dr)[outer].sum() / (2 * math.pi * sb.r * sb.dr).sum())
print('outermost 0.5 mm (B strips beyond A range)', json.dumps(res_d))
out['d_tip_coverage'] = res_d

# ---------------------------------------------------------------- e
res_e = {}
PB = sb.POL


def a_tab(case, i, angles):
    p = json.load(open(os.path.join(L.DA, 'polars', case, 'sec_%03d.json' % i)))
    cl, cd, inf = ta.assemble(p)
    return [float(np.interp(a, ta.AL, cl)) for a in angles], inf['a_min'], inf['a_max']


def b_tab(case, k, angles):
    p = PB['%s_%03d_lo' % (case, k)]
    CL, CD, src, inf = sb.tabulate(p)
    return [float(np.interp(a, sb.AG, CL)) for a in angles]


ang = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0]
for i in (65, 95, 125, 155, 185, 215):
    res_e['A_sec_%d_r%.1f' % (i, secs[i]['r'])] = dict(alpha=ang, base=a_tab('base', i, ang)[0], semicircle=a_tab('lecirc', i, ang)[0])
for k in (75, 125, 175, 225):
    res_e['B_sec_%d_r%.1f' % (k, sb.r[k] * 1e3)] = dict(alpha=ang, base_semicircle=b_tab('n5', k, ang), ellipse_2to1=b_tab('nose2', k, ang))
for k, v in res_e.items():
    print(k)
    for kk, vv in v.items():
        print('   %-16s' % kk, ' '.join('%6.3f' % x for x in vv))


# angle at which Cl first exceeds the mid-value between its value at 0 deg and at 5 deg (a measure of where the rise sits)
def rise_angle(al, cl):
    c0 = np.interp(0.0, al, cl); c5 = np.interp(5.0, al, cl)
    m = (al >= 0) & (al <= 5)
    a = al[m]; c = cl[m]
    k = np.where(c >= 0.5 * (c0 + c5))[0]
    return float(a[k[0]]) if len(k) else None


riseA = []; riseB = []
for j in range(mA.n):
    riseA.append(rise_angle(ta.AL, mA.cl[j]))
for k in range(sb.N):
    riseB.append(rise_angle(sb.AG, psB.CL[0, k]))
riseA = np.array(riseA, float); riseB = np.array(riseB, float)
# to a common frame: subtract the chord-line offset (A pitch - B pitch at the same radius) from A's angles
offs = mA.beta - np.interp(mA.r, sb.r, np.degrees(sb.beta))
riseA_common = riseA - offs
riseB_at_A = np.interp(mA.r, sb.r, riseB)
band = (mA.r > 0.055) & (mA.r < 0.100)
res_e['lift_rise_half_height_angle_common_frame'] = dict(
    definition='angle (in B\'s chord frame) at which Cl first reaches the mean of its values at 0 and 5 deg',
    A_median_55_100mm=float(np.nanmedian(riseA_common[band])), B_median_55_100mm=float(np.nanmedian(riseB_at_A[band])),
    A_minus_B_median=float(np.nanmedian((riseA_common - riseB_at_A)[band])),
    A_minus_B_quartiles=[float(v) for v in np.nanpercentile((riseA_common - riseB_at_A)[band], [25, 50, 75])])
print(json.dumps(res_e['lift_rise_half_height_angle_common_frame']))
out['e_nose_shape_and_lift_rise'] = res_e

# ---------------------------------------------------------------- f
res_f = {}
i6 = int(np.argmin(np.abs(sb.AG - 6.0))); i10 = int(np.argmin(np.abs(sb.AG - 10.0)))
for ia, nm in ((i6, '6deg'), (i10, '10deg')):
    low = 0; n = 0; diffs = []
    for k in range(sb.N):
        if not (0.060 < sb.r[k] < 0.103):
            continue
        nb = np.where(np.abs(sb.r - sb.r[k]) <= 1.0e-3)[0]
        top = psB.CL[0, nb, ia].max()
        n += 1; low += (top - psB.CL[0, k, ia]) > 0.05; diffs.append(top - psB.CL[0, k, ia])
    res_f[nm] = dict(sections=n, more_than_0p05_below_the_local_top=int(low), median_gap=float(np.median(diffs)),
                     max_gap=float(np.max(diffs)))
# same test on A
j6 = int(np.argmin(np.abs(ta.AL - 6.0))); j10 = int(np.argmin(np.abs(ta.AL - 10.0)))
offs_i = np.round(offs / 0.25).astype(int)
for ja, nm in ((j6, 'A_6deg'), (j10, 'A_10deg')):
    low = 0; n = 0; diffs = []
    for j in range(mA.n):
        if not (0.060 < mA.r[j] < 0.103):
            continue
        nb = np.where(np.abs(mA.r - mA.r[j]) <= 1.0e-3)[0]
        top = max(mA.cl[q, ja + offs_i[q]] for q in nb)
        v = mA.cl[j, ja + offs_i[j]]
        n += 1; low += (top - v) > 0.05; diffs.append(top - v)
    res_f[nm] = dict(sections=n, more_than_0p05_below_the_local_top=int(low), median_gap=float(np.median(diffs)),
                     max_gap=float(np.max(diffs)))
print('branch scatter', json.dumps(res_f))
out['f_branch_scatter'] = res_f
json.dump(out, open(os.path.join(HERE, 'review_attribution.json'), 'w'), indent=1)
