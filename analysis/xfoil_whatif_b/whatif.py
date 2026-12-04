#!/usr/bin/env python3
"""What-if on builder B's XFOIL strip estimate: blade pitch offset and rotation speed.

Reads (never writes) analysis/xfoil_b: 03_strip.py + common.py (polar model, constants), sections_b.json,
polars_b.json, results.json.  Writes whatif.json, README.md and pitch_table.md next to this file.

    python3 whatif.py            (about 3 minutes on one core, no XFOIL run)

The strip equations are the build's own (03_strip.py), rewritten so that the pitch of every section and the
rotation speed are arguments:
    angle of attack = pitch + offset - inflow angle
    uniform inflow :  v_a = Q / annulus area for every section, no swirl
    balanced       :  every annulus  0.5 sigma W^2 C_n = k_p v_a^2   and   0.5 sigma W^2 C_t = 2 v_a v_t
The section polars (lift and drag against angle of attack) are the stored ones, unchanged.
"""
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True            # importing the build must not write into analysis/xfoil_b/__pycache__
os.environ.pop('XFB_POLARS', None)        # always the build's own polars_b.json
os.environ.pop('XFB_RESULTS', None)

import numpy as np
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.abspath(os.path.join(HERE, '..', 'xfoil_b'))
sys.path.insert(0, BUILD)
_spec = importlib.util.spec_from_file_location('strip_b', os.path.join(BUILD, '03_strip.py'))
sb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sb)              # loads sections_b.json and polars_b.json; main() is not run

r, dr, c, sigma, N = sb.r, sb.dr, sb.c, sb.sigma, sb.N
BETA0 = sb.beta.copy()                    # as-built pitch, rad
NB, RHO, NU, CFM, A_ANN, R_TIP, R_HUB = sb.NB, sb.RHO, sb.NU, sb.CFM, sb.A_ANN, sb.R_TIP, sb.R_HUB
OMEGA0, RPM0 = sb.OMEGA, sb.RPM
AG, RE_LO, RE_HI = sb.AG, sb.RE_LO, sb.RE_HI
ALL = np.arange(N)
PHI = sb.PHI                              # inflow-angle grid of the build, 0.1 .. 88.9 deg
TARGET = 435.0                            # CFM per impeller (seller: 870 CFM for the pair)
KPS = (0.50, 1.18, 2.00)
KP_NAME = {0.50: 'duct-like (k_p = 0.50)', 1.18: 'propeller in a hole (k_p = 1.18)', 2.00: 'free rotor (k_p = 2.0)'}
R_SPLIT = 75.0e-3                         # outer-blade variant: offset grows linearly from here to the tip
D_GRID = np.arange(0.0, 40.0 + 1e-9, 2.0)
D_EXT = np.arange(44.0, 80.0 + 1e-9, 4.0)  # outer-blade variant only: looked at before saying "never"
MOTOR_W = 32.5                            # electrical input of one motor, W
SRC_NAMES = ((0, 'xfoil_converged'), (1, 'interpolated_short_gap'), (2, 'blend_to_flat_plate'), (3, 'flat_plate'),
             (4, 'long_hole_bridged_along_alpha'), (5, 'long_hole_filled_from_neighbour_sections'))

# ----------------------------------------------------------------------------- polar look-up

def clcd(ps, alpha_deg, W, lam_max=1.0):
    """Cl, Cd of all sections.  lam_max = 1 is the build's own look-up (PolarSet.clcd): two fixed-Reynolds polars
    per section, interpolated in log(Re), held constant outside the two.  lam_max > 1 (sensitivity only) lets the
    trend between the two polars continue above the higher one, up to lam_max intervals."""
    if lam_max == 1.0:
        return ps.clcd(ALL, alpha_deg, W)
    a = np.asarray(alpha_deg, float); W = np.asarray(W, float)
    x = (np.clip(a, AG[0], AG[-1]) - AG[0]) / (AG[1] - AG[0])
    i0 = np.clip(np.floor(x).astype(int), 0, len(AG) - 2); f = x - i0
    lam = np.clip(np.log(np.maximum(W * c / NU, 1.0) / RE_LO) / np.log(RE_HI / RE_LO), 0, lam_max)
    def ev(T):
        lo = T[0, ALL, i0] * (1 - f) + T[0, ALL, i0 + 1] * f
        hi = T[1, ALL, i0] * (1 - f) + T[1, ALL, i0 + 1] * f
        return lo * (1 - lam) + hi * lam
    cl = ev(ps.CL) * ps.kfac
    # guard for the extrapolation only: the drag may not fall below half the lower of the two stored values
    cd = np.maximum(ev(ps.CD), 0.5 * np.minimum(ps.CD[0, ALL, i0], ps.CD[1, ALL, i0]))
    return cl, cd

# ----------------------------------------------------------------------------- pitch offsets

def offset_uniform(D):
    return np.full(N, float(D))


def offset_outer(D):
    """0 up to r = 75 mm, then linear to D at the tip radius."""
    return float(D) * np.clip((r - R_SPLIT) / (R_TIP - R_SPLIT), 0.0, 1.0)

OFFSET = dict(uniform=offset_uniform, outer=offset_outer)

# ----------------------------------------------------------------------------- uniform inflow

def prescribed(ps, Q_cfm, doff, omega=OMEGA0, lam_max=1.0, detail=False):
    U = omega * r; beta = BETA0 + np.radians(doff)
    va = Q_cfm / CFM / A_ANN
    W = np.hypot(U, va); phi = np.arctan2(va, U)
    alpha = np.degrees(beta - phi)
    cl, cd = clcd(ps, alpha, W, lam_max)
    cn = cl * np.cos(phi) - cd * np.sin(phi); ct = cl * np.sin(phi) + cd * np.cos(phi)
    q = 0.5 * RHO * W ** 2 * c * NB
    dT = q * cn; dM = q * ct * r
    out = dict(cfm=float(Q_cfm), thrust_N=float((dT * dr).sum()), torque_Nm=float((dM * dr).sum()),
               shaft_power_W=float((dM * dr).sum() * omega))
    if detail:
        out['sections'] = dict(alpha_deg=alpha, phi_deg=np.degrees(phi), W=W, cl=cl, cd=cd, dT_dr=dT, dM_dr=dM,
                               Re=W * c / NU, src=ps.source(ALL, alpha), v_a=np.full(N, va))
    return out


def zero_thrust_flow(ps, doff, omega=OMEGA0, q_max=4000.0):
    """first flow (from zero upward) at which the blade thrust with uniform inflow changes from push to drag.
    Same search as the build (5 CFM steps, then a root finder), over a longer range."""
    f = lambda q: prescribed(ps, q, doff, omega)['thrust_N']
    qs = np.arange(0, q_max + 0.1, 5.0); ts = np.array([f(q) for q in qs])
    i = np.where((ts[:-1] > 0) & (ts[1:] <= 0))[0]
    if not len(i):
        return None
    return float(brentq(f, qs[i[0]], qs[i[0] + 1], xtol=1e-3))

# ----------------------------------------------------------------------------- balanced annuli

def strip_state(ps, phi, beta, U, tiploss, lam_max=1.0):
    """phi: (N,) or (P, 1) broadcast against the N sections.  The build's strip_state with beta, U as arguments."""
    phi = np.asarray(phi, float)
    if tiploss:
        f = (NB / 2) * (R_TIP - r) / (r * np.maximum(np.sin(phi), 1e-6))
        F = (2 / np.pi) * np.arccos(np.clip(np.exp(-f), 0, 1)); F = np.maximum(F, 1e-3)
    else:
        F = np.ones(np.broadcast(phi, r).shape)
    alpha = np.degrees(beta - phi) + 0.0 * r
    W = U / np.cos(phi) + 0.0 * r
    for _ in range(3):                      # W <-> Reynolds number
        cl, cd = clcd(ps, alpha, W, lam_max)
        ct = cl * np.sin(phi) + cd * np.cos(phi)
        den = 0.5 * sigma * ct + F * np.sin(2 * phi)
        W = np.where(den > 1e-9, 2 * F * U * np.sin(phi) / np.maximum(den, 1e-9), U / np.cos(phi))
        W = np.clip(W, 0.05 * U, 3 * U)
    cl, cd = clcd(ps, alpha, W, lam_max)
    cn = cl * np.cos(phi) - cd * np.sin(phi); ct = cl * np.sin(phi) + cd * np.cos(phi)
    return W, cl, cd, cn, ct, F


def operating_point(ps, kp, doff, omega=OMEGA0, tiploss=False, root='low', lam_max=1.0, detail=False):
    """the build's operating_point (same grid, same root choice: lowest inflow angle at which the blade force
    falls below what the air needs), with the pitch offset doff (deg, per section) and omega as arguments."""
    U = omega * r; beta = BETA0 + np.radians(doff)
    # the blade-force side of the balance on the inflow-angle grid does not depend on k_p or on the root choice:
    # keep the last few grids of this polar set (same numbers as recomputing, only faster)
    cache = ps.__dict__.setdefault('_whatif_grid', {})
    key = (ps.kfac.tobytes(), beta.tobytes(), float(omega), bool(tiploss), float(lam_max))
    if key not in cache:
        while len(cache) >= 4:
            cache.pop(next(iter(cache)))
        W, cl, cd, cn, ct, F = strip_state(ps, PHI[:, None], beta, U, tiploss, lam_max)
        cache[key] = (cn, F)
    cn, F = cache[key]
    G = 0.5 * sigma * cn - F * kp * np.sin(PHI[:, None]) ** 2
    phi = np.zeros(N); nroots = np.zeros(N, int)
    for i in range(N):
        g = G[:, i]
        idx = np.where((g[:-1] > 0) & (g[1:] <= 0))[0]
        nroots[i] = len(idx)
        if not len(idx):
            phi[i] = PHI[0] if g[0] <= 0 else PHI[-1]
            continue
        j = idx[0] if root == 'low' else idx[-1]
        phi[i] = PHI[j] + (PHI[j + 1] - PHI[j]) * g[j] / (g[j] - g[j + 1])
    W, cl, cd, cn, ct, F = strip_state(ps, phi, beta, U, tiploss, lam_max)
    va = W * np.sin(phi); vt = U - W * np.cos(phi)
    q = 0.5 * RHO * W ** 2 * c * NB
    dT = q * cn; dM = q * ct * r
    Q = float((va * 2 * np.pi * r * dr).sum())
    T = float((dT * dr).sum()); M = float((dM * dr).sum())
    alpha = np.degrees(beta - phi)
    out = dict(k_p=kp, cfm=Q * CFM, flow_m3s=Q, thrust_N=T, torque_Nm=M, shaft_power_W=M * omega,
               momentum_thrust_check_N=float((RHO * kp * F * va ** 2 * 2 * np.pi * r * dr).sum()),
               sections_with_several_roots=int((nroots > 1).sum()), sections_without_root=int((nroots == 0).sum()))
    if detail:
        out['sections'] = dict(phi_deg=np.degrees(phi), alpha_deg=alpha, v_a=va, v_t_at_blade=vt, W=W, cl=cl, cd=cd,
                               dT_dr=dT, dM_dr=dM, Re=W * c / NU, src=ps.source(ALL, alpha), n_roots=nroots)
    return out

# ----------------------------------------------------------------------------- what each number rests on

RADII_MM = (42.0, 55.0, 75.0, 95.0, 104.0)
STALL_DEG = 8.0     # above about 6-8 deg the stored polars stop gaining lift while the drag keeps rising
SWEEP_DEG = 20.0    # last angle of the XFOIL sweep; above it the plate model takes over within 4 deg


def shares(secs):
    """share of the summed |section thrust| by the kind of polar value used (same definition as the build)."""
    src = np.asarray(secs['src']); dT = np.abs(np.asarray(secs['dT_dr']) * dr)
    return {nm: float(dT[src == v].sum() / dT.sum()) for v, nm in SRC_NAMES}


def alpha_report(secs):
    a = np.asarray(secs['alpha_deg']); span = dr / dr.sum()
    dT = np.abs(np.asarray(secs['dT_dr']) * dr); dT = dT / dT.sum()
    return dict(min_deg=float(a.min()), r_of_min_mm=float(r[a.argmin()] * 1e3),
                max_deg=float(a.max()), r_of_max_mm=float(r[a.argmax()] * 1e3),
                at_r_mm={'%g' % rr: float(a[np.argmin(np.abs(r * 1e3 - rr))]) for rr in RADII_MM},
                span_share_above_8_deg=float(span[a > STALL_DEG].sum()),
                span_share_above_20_deg=float(span[a > SWEEP_DEG].sum()),
                thrust_share_above_8_deg=float(dT[a > STALL_DEG].sum()),
                thrust_share_above_20_deg=float(dT[a > SWEEP_DEG].sum()))


def point(ps, kp, doff, omega=OMEGA0, keep_sections=False):
    """one balanced operating point with everything the reader needs to judge it."""
    o = operating_point(ps, kp, doff, omega, detail=True)
    s = o.pop('sections')
    o['rpm'] = float(omega / OMEGA0 * RPM0)
    o['thrust_share_by_polar_source'] = shares(s)
    o['angle_of_attack'] = alpha_report(s)
    o['reynolds_min'] = float(s['Re'].min()); o['reynolds_max'] = float(s['Re'].max())
    dT = np.abs(s['dT_dr'] * dr)
    o['thrust_share_at_reynolds_above_the_high_polar'] = float(dT[s['Re'] > RE_HI].sum() / dT.sum())
    for nm, kw in (('if_highest_root_taken', dict(root='high')), ('with_prandtl_tip_loss', dict(tiploss=True))):
        v = operating_point(ps, kp, doff, omega, **kw)
        o[nm] = dict(cfm=v['cfm'], thrust_N=v['thrust_N'], shaft_power_W=v['shaft_power_W'])
    if keep_sections:
        o['sections'] = dict(r_mm=r * 1e3, pitch_deg=np.degrees(BETA0) + doff,
                             **{k: s[k] for k in ('alpha_deg', 'phi_deg', 'v_a', 'v_t_at_blade', 'W', 'cl', 'cd',
                                                  'dT_dr', 'dM_dr', 'Re', 'src', 'n_roots')})
    return o


def pitch_at(doff):
    b = np.degrees(BETA0) + doff
    return {'%g' % rr: float(b[np.argmin(np.abs(r * 1e3 - rr))]) for rr in RADII_MM}


def crossings(D, Q, target=TARGET):
    """offsets at which the curve Q(D) passes the target going up / going down, by linear interpolation."""
    up, down = [], []
    for i in range(len(D) - 1):
        if Q[i] < target <= Q[i + 1]:
            up.append(float(D[i] + (D[i + 1] - D[i]) * (target - Q[i]) / (Q[i + 1] - Q[i])))
        if Q[i] >= target > Q[i + 1]:
            down.append(float(D[i] + (D[i + 1] - D[i]) * (target - Q[i]) / (Q[i + 1] - Q[i])))
    return up, down


def kpkey(kp):
    return 'kp%g' % kp

# ----------------------------------------------------------------------------- polar variants (as in the build)

def variant_sets():
    """the build's one-at-a-time variants of the polar treatment.  kind 'direct': evaluated on all sections;
    'ratio': evaluated on a subset of sections and applied as the ratio to the baseline on the same subset."""
    P = sb.PolarSet; meta = sb.PMETA; have = {k.split('_')[0] for k in sb.POL}
    ks = set(meta['sensitivity_sections']); chk = set(meta.get('check_sections', []))
    out = {}
    out['gaps_hold_lower_angle_neighbour'] = ('direct', P('n5', gap='left'), None)
    out['gaps_hold_higher_angle_neighbour'] = ('direct', P('n5', gap='right'), None)
    out['solution_branch_upper_envelope_within_1mm'] = ('direct', P('n5', envelope='high'), None)
    out['solution_branch_lower_envelope_within_1mm'] = ('direct', P('n5', envelope='low'), None)
    for lv, nm in ((0, 'reynolds_low_level_only'), (1, 'reynolds_high_level_only')):
        ps = P('n5'); ps.CL[1 - lv] = ps.CL[lv]; ps.CD[1 - lv] = ps.CD[lv]
        out[nm] = ('direct', ps, None)
    out['weinig_cascade_factor_on_cl'] = ('weinig', P('n5'), None)
    b10 = P('n5', only=ks)
    if 'n9' in have:
        out['ncrit_9_on_every_10th_section'] = ('ratio', P('n9'), b10)
    if 'turb' in have:
        out['fully_turbulent_xtr_0.05_on_every_10th_section'] = ('ratio', P('turb'), b10)
    if chk:
        b5 = P('n5', only=chk)
        for cs, nm in (('p240', 'check_240_panels_on_5_sections'), ('nose2', 'check_elliptic_nose_2to1_on_5_sections'),
                       ('taper2', 'check_tail_taper_2_thicknesses_on_5_sections')):
            if cs in have:
                out[nm] = ('ratio', P(cs), b5)
    return out


_VARIANTS = []


def variant_flows(base, offset_fn, Dg, log):
    """balanced flow against the offsets Dg for the baseline and every variant: {kp: {variant: [cfm per D]}}."""
    if not _VARIANTS:
        _VARIANTS.append(variant_sets())
    V = _VARIANTS[0]
    flows = {kpkey(kp): {nm: [] for nm in ['baseline', 'highest_root', 'prandtl_tip_loss'] + list(V)} for kp in KPS}
    for D in Dg:
        doff = offset_fn(D)
        for kp in KPS:
            f = flows[kpkey(kp)]
            f['baseline'].append(operating_point(base, kp, doff)['cfm'])
            f['highest_root'].append(operating_point(base, kp, doff, root='high')['cfm'])
            f['prandtl_tip_loss'].append(operating_point(base, kp, doff, tiploss=True)['cfm'])
    for nm, (kind, ps, ref) in V.items():
        log('   variant ' + nm)
        for j, D in enumerate(Dg):
            doff = offset_fn(D)
            if kind == 'weinig':            # Weinig's flat-plate cascade factor at the offset pitch
                beta = BETA0 + np.radians(doff)
                ps.kfac = np.array([sb.weinig_K(sigma[i], np.pi / 2 - beta[i]) for i in range(N)])
            for kp in KPS:
                v = operating_point(ps, kp, doff)['cfm']
                if kind == 'ratio':         # subset of sections: applied as the ratio to the baseline on the same subset
                    v = flows[kpkey(kp)]['baseline'][j] * v / operating_point(ref, kp, doff)['cfm']
                flows[kpkey(kp)][nm].append(float(v))
    return flows


def variant_summary(flows, Dg):
    """per k_p: where each variant passes 435 CFM and how high it gets, inside 0..40 deg and (if Dg goes further) beyond."""
    Dg = np.asarray(Dg, float); m = Dg <= D_GRID[-1] + 1e-9
    out = {}
    for k, d in flows.items():
        per = {}
        for nm, q in d.items():
            q = np.array(q); up, _ = crossings(Dg[m], q[m])
            per[nm] = dict(offset_deg_for_435_cfm=(up[0] if up else None), max_flow_cfm=float(q[m].max()),
                           offset_at_max_flow_deg=float(Dg[m][q[m].argmax()]))
            if not m.all():
                upx, _ = crossings(Dg, q)
                per[nm].update(max_flow_cfm_up_to_80_deg=float(q.max()), offset_at_max_flow_up_to_80_deg=float(Dg[q.argmax()]),
                               offset_deg_for_435_cfm_up_to_80_deg=(upx[0] if upx else None))
        reach = [v['offset_deg_for_435_cfm'] for v in per.values() if v['offset_deg_for_435_cfm'] is not None]
        out[k] = dict(variants=per, n_variants=len(per), n_variants_reaching_435=len(reach),
                      variants_not_reaching_435=[nm for nm, v in per.items() if v['offset_deg_for_435_cfm'] is None],
                      offset_for_435_low_deg=(min(reach) if reach else None),
                      offset_for_435_high_deg=(max(reach) if reach else None),
                      max_flow_low_cfm=min(v['max_flow_cfm'] for v in per.values()),
                      max_flow_high_cfm=max(v['max_flow_cfm'] for v in per.values()),
                      offset_grid_deg=Dg.tolist(), flow_cfm_by_variant_on_the_offset_grid=d)
        if not m.all():
            out[k]['variants_reaching_435_cfm_only_beyond_40_deg'] = {
                nm: v['offset_deg_for_435_cfm_up_to_80_deg'] for nm, v in per.items()
                if v['offset_deg_for_435_cfm'] is None and v['offset_deg_for_435_cfm_up_to_80_deg'] is not None}
    return out

# ----------------------------------------------------------------------------- the three questions

def verify(base, stored):
    """D = 0, 1250 rpm against the build's results.json."""
    d0 = offset_uniform(0.0)
    rows = [dict(quantity='zero-thrust flow, CFM', stored=stored['zero_thrust_flow_cfm'], here=zero_thrust_flow(base, d0)),
            dict(quantity='static thrust, N', stored=stored['static_thrust_N'], here=prescribed(base, 0.0, d0)['thrust_N'])]
    for q in ('175', '200', '435'):
        rows.append(dict(quantity='thrust at %s CFM uniform inflow, N' % q, stored=stored['thrust_at'][q]['thrust_N'],
                         here=prescribed(base, float(q), d0)['thrust_N']))
    for o0 in stored['operating_points']:
        o = operating_point(base, o0['k_p'], d0)
        for k, unit in (('cfm', 'CFM'), ('thrust_N', 'N'), ('shaft_power_W', 'W')):
            rows.append(dict(quantity='balanced k_p %g: %s, %s' % (o0['k_p'], k, unit), stored=o0[k], here=o[k]))
    for row in rows:
        row['difference_percent'] = 100.0 * (row['here'] - row['stored']) / abs(row['stored'])
    worst = max(abs(row['difference_percent']) for row in rows)
    return dict(tolerance_percent=0.5, largest_difference_percent=worst, passed=bool(worst < 0.5), rows=rows)


def pitch_study(base, name, log):
    fn = OFFSET[name]
    rows = []
    for D in D_GRID:
        doff = fn(D)
        z = zero_thrust_flow(base, doff)
        row = dict(offset_deg=float(D), pitch_deg_at_r_mm=pitch_at(doff), zero_thrust_flow_cfm=z, balanced={})
        if z is not None:
            s = prescribed(base, z, doff, detail=True)['sections']
            row['zero_thrust_point'] = dict(thrust_share_by_polar_source=shares(s), angle_of_attack=alpha_report(s))
        for kp in KPS:
            row['balanced'][kpkey(kp)] = point(base, kp, doff)
        rows.append(row)
        log('  %-7s D %4.0f: zero thrust %s CFM; balanced %s CFM' % (
            name, D, ('%.0f' % z) if z else 'none', ' / '.join('%.0f' % row['balanced'][kpkey(kp)]['cfm'] for kp in KPS)))
    log('  %s: polar variants' % name)
    Dg = D_GRID if name == 'uniform' else np.concatenate([D_GRID, D_EXT])
    vflows = variant_flows(base, fn, Dg, log)
    zt = np.array([row['zero_thrust_flow_cfm'] or np.nan for row in rows])
    out = dict(rows=rows, zero_thrust_flow_reaches_435_cfm_at_offset_deg=(crossings(D_GRID, zt)[0] or [None])[0], reach_435={})
    for kp in KPS:
        q = np.array([row['balanced'][kpkey(kp)]['cfm'] for row in rows])
        T = np.array([row['balanced'][kpkey(kp)]['thrust_N'] for row in rows])
        up, down = crossings(D_GRID, q)
        im = int(q.argmax())
        a = dict(k_p=kp, reached_within_0_to_40_deg=bool(up), max_flow_cfm=float(q.max()), offset_at_max_flow_deg=float(D_GRID[im]),
                 flow_at_40_deg_cfm=float(q[-1]), max_thrust_N=float(T.max()),
                 thrust_needed_for_435_cfm_N=float(kp * RHO * (TARGET / CFM / A_ANN) ** 2 * A_ANN),
                 point_at_max_flow=rows[im]['balanced'][kpkey(kp)], pitch_deg_at_r_mm_at_max_flow=rows[im]['pitch_deg_at_r_mm'])
        if up:
            i = int(np.where((q[:-1] < TARGET) & (q[1:] >= TARGET))[0][0])
            f = lambda D: operating_point(base, kp, fn(D))['cfm'] - TARGET
            Ds = float(brentq(f, D_GRID[i], D_GRID[i + 1], xtol=1e-4))
            a.update(offset_deg_for_435_cfm=Ds, offset_deg_by_linear_interpolation_of_the_table=up[0],
                     flow_falls_below_435_cfm_again_at_offset_deg=(down[0] if down else None),
                     pitch_deg_at_r_mm=pitch_at(fn(Ds)), point=point(base, kp, fn(Ds), keep_sections=True))
        else:
            a.update(offset_deg_for_435_cfm=None)
            if len(Dg) > len(D_GRID):       # the curve may still rise at 40 deg: look further before saying never
                qe = vflows[kpkey(kp)]['baseline'][len(D_GRID):]
                a['beyond_40_deg'] = dict(offset_deg=D_EXT.tolist(), flow_cfm=qe, max_flow_cfm=float(max(max(qe), q.max())),
                                          offset_at_max_flow_deg=float(D_EXT[int(np.argmax(qe))] if max(qe) > q.max() else D_GRID[im]))
        out['reach_435'][kpkey(kp)] = a
    out['polar_variants'] = variant_summary(vflows, Dg)
    return out


def speed_study(base, stored, log):
    d0 = offset_uniform(0.0)
    out = {}
    for kp, o0 in zip(KPS, stored['operating_points']):
        flow = lambda rpm, lm=1.0: operating_point(base, kp, d0, OMEGA0 * rpm / RPM0, lam_max=lm)['cfm']
        rpm = float(brentq(lambda x: flow(x) - TARGET, RPM0, 8000.0, xtol=1e-3))
        p = point(base, kp, d0, OMEGA0 * rpm / RPM0, keep_sections=True)
        base0 = operating_point(base, kp, d0)
        k = TARGET / base0['cfm']
        rpm2 = float(brentq(lambda x: flow(x, 2.0) - TARGET, RPM0, 8000.0, xtol=1e-3))
        p2 = operating_point(base, kp, d0, OMEGA0 * rpm2 / RPM0, lam_max=2.0)
        var = {nm: dict(rpm=RPM0 * TARGET / v['cfm']) for nm, v in o0['variants'].items()}
        a = dict(k_p=kp, rpm_for_435_cfm=rpm, speed_ratio_to_1250_rpm=rpm / RPM0, point=p,
                 shaft_power_share_of_motor_input=p['shaft_power_W'] / MOTOR_W,
                 simple_proportional_scaling_of_the_1250_rpm_point=dict(
                     rpm=RPM0 * k, shaft_power_W=base0['shaft_power_W'] * k ** 3, thrust_N=base0['thrust_N'] * k ** 2,
                     note='flow in proportion to rpm, thrust to rpm squared, power to rpm cubed, coefficients as at 1250 rpm'),
                 flow_per_rpm_cfm_at={('%d_rpm' % x): flow(float(x)) / x for x in (1250, 1500, 2000, 3000)},
                 sensitivity_reynolds_trend_continued_one_step_above_the_high_polar=dict(
                     rpm=rpm2, shaft_power_W=p2['shaft_power_W'],
                     note='not the build\'s treatment: the difference between the two stored polars is continued in '
                          'log(Re) for at most one more interval above the high polar'),
                 build_variants_scaled_in_proportion=dict(
                     rpm_low=min(v['rpm'] for v in var.values()), rpm_high=max(v['rpm'] for v in var.values()),
                     rpm_by_variant={nm: v['rpm'] for nm, v in var.items()},
                     note='the variants stored with the build\'s 1250 rpm operating points (results.json), '
                          'rpm = 1250 x 435 / variant flow'))
        out[kpkey(kp)] = a
        log('  speed k_p %.2f: %.0f rpm, %.1f W shaft (proportional scaling %.0f rpm, %.1f W)' % (
            kp, rpm, p['shaft_power_W'], RPM0 * k, base0['shaft_power_W'] * k ** 3))
    return out

# ----------------------------------------------------------------------------- output

def clean(d):
    if isinstance(d, dict):
        return {str(k): clean(v) for k, v in d.items()}
    if isinstance(d, np.ndarray):
        return clean(d.tolist())
    if isinstance(d, (list, tuple)):
        return [clean(v) for v in d]
    if isinstance(d, (bool, np.bool_)):
        return bool(d)
    if isinstance(d, (int, np.integer)):
        return int(d)
    if isinstance(d, (float, np.floating)):
        return round(float(d), 6) if np.isfinite(d) else None
    return d


def three(sh):
    """the six polar-source shares of the build folded into three, in percent."""
    conv = sh['xfoil_converged']
    gap = sh['interpolated_short_gap'] + sh['long_hole_bridged_along_alpha'] + sh['long_hole_filled_from_neighbour_sections']
    plate = sh['blend_to_flat_plate'] + sh['flat_plate']
    return 100 * conv, 100 * gap, 100 * plate


def cell(b, kp):
    p = b[kpkey(kp)]
    return '%.0f / %.2f / %.1f' % (p['cfm'], p['thrust_N'], p['shaft_power_W'])


def pitch_table_md(res, name='uniform'):
    """offset D against zero-thrust flow and balanced flow / blade thrust / shaft power, every 2 deg."""
    L = ['| D deg | zero-thrust flow CFM | k_p 0.50: CFM / N / W | k_p 1.18: CFM / N / W | k_p 2.0: CFM / N / W |',
         '|---|---|---|---|---|']
    for row in res['pitch'][name]['rows']:
        L.append('| %.0f | %.0f | %s |' % (row['offset_deg'], row['zero_thrust_flow_cfm'],
                                           ' | '.join(cell(row['balanced'], kp) for kp in KPS)))
    return '\n'.join(L)


def readme_table_md(res):
    L = ['| D deg | A: zero-thrust CFM | A, k_p 0.50: CFM / N / W | A, k_p 1.18: CFM / N / W | A, k_p 2.0: CFM / N / W '
         '| B: zero-thrust CFM | B: CFM at k_p 0.50 / 1.18 / 2.0 |', '|---|---|---|---|---|---|---|']
    for u, o in zip(res['pitch']['uniform']['rows'], res['pitch']['outer']['rows']):
        if u['offset_deg'] % 4:
            continue
        L.append('| %.0f | %.0f | %s | %.0f | %s |' % (
            u['offset_deg'], u['zero_thrust_flow_cfm'], ' | '.join(cell(u['balanced'], kp) for kp in KPS),
            o['zero_thrust_flow_cfm'], ' / '.join('%.0f' % o['balanced'][kpkey(kp)]['cfm'] for kp in KPS)))
    return '\n'.join(L)


def readme(res):
    V = res['verification']; PU = res['pitch']['uniform']; PO = res['pitch']['outer']; SP = res['speed']

    def pitch_cell(a):
        if a['offset_deg_for_435_cfm'] is not None:
            p = a['point']
            return '**D = %.1f deg**; %.2f N, %.1f W' % (a['offset_deg_for_435_cfm'], p['thrust_N'], p['shaft_power_W'])
        e = a.get('beyond_40_deg')
        if e and e['max_flow_cfm'] > a['max_flow_cfm'] + 0.5:
            return '**not reached**; %.0f CFM at 40 deg, peak %.0f CFM at %.0f deg' % (
                a['flow_at_40_deg_cfm'], e['max_flow_cfm'], e['offset_at_max_flow_deg'])
        return '**not reached**; peak %.0f CFM at %.0f deg' % (a['max_flow_cfm'], a['offset_at_max_flow_deg'])

    ans = ['| housing assumption | A: same extra pitch on the whole blade | B: extra pitch on the outer blade only | C: more speed, pitch as built |',
           '|---|---|---|---|']
    for kp in KPS:
        sp = SP[kpkey(kp)]
        ans.append('| %s | %s | %s | **%.0f rpm**; %.2f N, %.1f W |' % (
            KP_NAME[kp], pitch_cell(PU['reach_435'][kpkey(kp)]), pitch_cell(PO['reach_435'][kpkey(kp)]),
            sp['rpm_for_435_cfm'], sp['point']['thrust_N'], sp['point']['shaft_power_W']))

    pts = []
    for kp in KPS:
        a = PU['reach_435'][kpkey(kp)]
        if a['offset_deg_for_435_cfm'] is not None:
            pts.append(('A, k_p %g, D = %.1f deg' % (kp, a['offset_deg_for_435_cfm']), a['point']))
        else:
            pts.append(('A, k_p %g, peak at D = %.0f deg' % (kp, a['offset_at_max_flow_deg']), a['point_at_max_flow']))
    a = PO['reach_435'][kpkey(0.5)]
    pts.append(('B, k_p 0.5, D = 40 deg at the tip', PO['rows'][-1]['balanced'][kpkey(0.5)]) if a['offset_deg_for_435_cfm'] is None
               else ('B, k_p 0.5, D = %.1f deg at the tip' % a['offset_deg_for_435_cfm'], a['point']))
    for kp in KPS:
        pts.append(('C, k_p %g, %.0f rpm' % (kp, SP[kpkey(kp)]['rpm_for_435_cfm']), SP[kpkey(kp)]['point']))
    tr = ['| point | flow CFM | angle of attack, lowest to highest, deg | at r = 42 / 75 / 104 mm, deg | blade span above 8 deg, % '
          '| thrust resting on converged XFOIL / interpolated gaps / plate model, % |', '|---|---|---|---|---|---|']
    for label, p in pts:
        aa = p['angle_of_attack']
        tr.append('| %s | %.0f | %.1f to %.1f | %.0f / %.0f / %.0f | %.0f | %.0f / %.0f / %.0f |' % (
            label, p['cfm'], aa['min_deg'], aa['max_deg'], aa['at_r_mm']['42'], aa['at_r_mm']['75'], aa['at_r_mm']['104'],
            100 * aa['span_share_above_8_deg'], *three(p['thrust_share_by_polar_source'])))
    other_root = max(abs(p['if_highest_root_taken']['cfm'] - p['cfm']) for _, p in pts)

    a5 = PU['reach_435'][kpkey(0.5)]; v5 = PU['polar_variants'][kpkey(0.5)]
    need = [PU['reach_435'][kpkey(kp)]['thrust_needed_for_435_cfm_N'] for kp in KPS]
    tmax = max(P['reach_435'][kpkey(kp)]['max_thrust_N'] for kp in KPS for P in (PU, PO))
    vmaxA = [PU['polar_variants'][kpkey(kp)]['max_flow_high_cfm'] for kp in KPS]
    vmaxB = [PO['polar_variants'][kpkey(kp)]['max_flow_high_cfm'] for kp in KPS]
    pr = [SP[kpkey(kp)]['simple_proportional_scaling_of_the_1250_rpm_point'] for kp in KPS]
    bv = [SP[kpkey(kp)]['build_variants_scaled_in_proportion'] for kp in KPS]
    share = [100 * SP[kpkey(kp)]['shaft_power_share_of_motor_input'] for kp in KPS]
    re_max = max(SP[kpkey(kp)]['point']['reynolds_max'] for kp in KPS)

    t = []
    t.append('# What if the blade pitch or the speed is wrong? (build B polars)\n')
    t.append('**Asked.** The seller states 435 CFM per impeller; build B\'s XFOIL strip estimate gives 185 to 245 CFM at 1250 rpm. '
             'How much more blade pitch, or speed, would the same blade sections need for 435 CFM? A what-if only; the study is '
             'unchanged. `python3 whatif.py` rebuilds everything from `analysis/xfoil_b` without running XFOIL. Numbers: '
             '`whatif.json`; tables in 2-degree steps: `pitch_table.md`.\n')
    t.append('**Words.** *Pitch*: angle of the blade chord above the plane of rotation. *D*: degrees added to it; the sections and '
             'their lift and drag curves (polars) stay. *Angle of attack*: pitch + D minus the angle of the oncoming air; above '
             'about 8 deg these sections are stalled (no more lift, more drag). *Zero-thrust flow*: evenly spread flow at which the '
             'blades stop pushing. *Balanced flow*: each ring of the blade pushes as hard as its air needs (k_p x density x axial '
             'speed squared). *k_p*: an assumption about the housing, not a result.\n')
    t.append('**Check.** At D = 0 and 1250 rpm the rewritten solver returns the build\'s stored numbers (%.1f CFM zero-thrust; '
             '%.1f / %.1f / %.1f CFM balanced) to %.4f %% (%d numbers compared, limit 0.5 %%).\n' % (
                 V['rows'][0]['here'], *[r_['here'] for r_ in V['rows'] if r_['quantity'].endswith('cfm, CFM')],
                 V['largest_difference_percent'], len(V['rows'])))
    t.append('## What gives a balanced flow of 435 CFM\n')
    t.append('\n'.join(ans) + '\n')
    t.append('B: no change inside r = 75 mm, then a straight-line rise to D at the tip. N: blade thrust. W: shaft power; each motor '
             'draws %.1f W of electricity, so the three speeds need %.0f / %.0f / %.0f %% of it at the shaft%s.\n' % (
                 MOTOR_W, *share, ' and the last is impossible' if share[2] > 100 >= share[1] else ''))
    t.append('## Flow against pitch offset at 1250 rpm\n')
    t.append(readme_table_md(res) + '\n')
    t.append('## How far to trust it\n')
    t.append('\n'.join(tr) + '\n')
    t.append('Gaps: XFOIL did not converge there; the value is interpolated between converged neighbours. Plate model: a separated '
             'flat plate, used above the 20 deg end of the XFOIL sweep.\n')
    c = []
    if a5['offset_deg_for_435_cfm'] is not None:
        nv = v5['n_variants'] - v5['n_variants_reaching_435']
        down = a5['flow_falls_below_435_cfm_again_at_offset_deg']
        c.append('- **A with k_p 0.50 is only just reached.** Flow passes 435 CFM at %.1f deg, peaks at %.0f CFM at %.0f deg and is %s. '
                 'Pitch would be %.0f deg at the hub, %.0f deg at mid-span, %.0f deg near the tip; %.0f %% of the span, mostly the '
                 'hub end, is stalled. Of the build\'s %d variants (polar treatment, tip loss, choice of root) %d reach 435 CFM '
                 '(%.1f to %.1f deg); %d do not (lowest peak %.0f CFM).' % (
                     a5['offset_deg_for_435_cfm'], a5['max_flow_cfm'], a5['offset_at_max_flow_deg'],
                     ('below 435 CFM again from %.0f deg' % down) if down else 'still above 435 CFM at 40 deg',
                     a5['pitch_deg_at_r_mm']['42'], a5['pitch_deg_at_r_mm']['75'], a5['pitch_deg_at_r_mm']['104'],
                     100 * a5['point']['angle_of_attack']['span_share_above_8_deg'],
                     v5['n_variants'], v5['n_variants_reaching_435'], v5['offset_for_435_low_deg'], v5['offset_for_435_high_deg'],
                     nv, v5['max_flow_low_cfm']))
    late = {kp: PO['polar_variants'][kpkey(kp)].get('variants_reaching_435_cfm_only_beyond_40_deg', {}) for kp in KPS}
    if any(late.values()):
        beyond = ' Past 40 deg (B was followed to 80 deg) only ' + '; '.join(
            'the %s variant%s with k_p %g reach%s 435 CFM, at %s deg' % (
                ' and '.join(nm.replace('_', ' ').replace('prandtl', 'Prandtl') for nm in v), '' if len(v) == 1 else 's', kp,
                'es' if len(v) == 1 else '', ' and '.join('%.0f' % x for x in v.values()))
            for kp, v in late.items() if v) + '.'
    else:
        beyond = ' Past 40 deg (B was followed to 80 deg) no variant reaches 435 CFM either.'
    c.append('- **Why pitch fails elsewhere.** 435 CFM needs %.2f / %.1f / %.1f N of blade thrust for k_p 0.50 / 1.18 / 2.0. At 1250 rpm '
             'these sections give at most %.2f N in a balanced state, at any offset up to 40 deg: more pitch first helps, then stalls '
             'the blade. Up to 40 deg the best variant peaks at %.0f / %.0f CFM (A, k_p 1.18 / 2.0) and %.0f / %.0f / %.0f CFM '
             '(B).%s The zero-thrust flow passes 435 CFM at D = %.1f deg (A), but there the blades push nothing.' % (
                 need[0], need[1], need[2], tmax, vmaxA[1], vmaxA[2], vmaxB[0], vmaxB[1], vmaxB[2], beyond,
                 PU['zero_thrust_flow_reaches_435_cfm_at_offset_deg']))
    c.append('- **C and the Reynolds number** (speed x chord / viscosity). The build\'s polars stop at the Reynolds number of 1250 rpm '
             'with 7 m/s axial flow and are held unchanged above it. In C every section is above it (up to %.0f thousand; XFOIL ran '
             'to %.0f thousand), so flow goes with rpm and power with rpm cubed. Scaling the stored 1250 rpm points directly gives '
             '%.0f / %.0f / %.0f rpm and %.1f / %.1f / %.1f W; the build\'s variants span %.0f-%.0f / %.0f-%.0f / %.0f-%.0f '
             'rpm. Any real gain from higher Reynolds number is not in these polars.' % (
                 re_max / 1e3, RE_HI.max() / 1e3, pr[0]['rpm'], pr[1]['rpm'], pr[2]['rpm'], pr[0]['shaft_power_W'], pr[1]['shaft_power_W'],
                 pr[2]['shaft_power_W'], bv[0]['rpm_low'], bv[0]['rpm_high'], bv[1]['rpm_low'], bv[1]['rpm_high'], bv[2]['rpm_low'],
                 bv[2]['rpm_high']))
    c.append('- **Inherited limits.** Where a ring balances at two flows the lower is taken, as in the build (the other moves these '
             'points by under %.0f CFM). Sections are isolated and two-dimensional: no neighbouring blades, tip gap or radial flow. '
             'With the simulation\'s inflow the same polars give 0.67 N where the simulation has 0.47 N; if the simulation is nearer '
             'the truth, the offsets and speeds above are too small. Nothing was tuned.' % np.ceil(other_root))
    t.append('\n'.join(c) + '\n')
    return '\n'.join(t)


def main():
    import time
    t0 = time.time()
    log = lambda s: print('[%4.0f s] %s' % (time.time() - t0, s), flush=True)
    stored = json.load(open(os.path.join(BUILD, 'results.json')))
    base = sb.PolarSet('n5')
    res = dict(meta=dict(
        what='what-if on builder B\'s XFOIL strip estimate: pitch offset and rotation speed needed for 435 CFM per impeller',
        build_files_read=['analysis/xfoil_b/03_strip.py', 'analysis/xfoil_b/common.py', 'analysis/xfoil_b/sections_b.json',
                          'analysis/xfoil_b/polars_b.json', 'analysis/xfoil_b/results.json'],
        xfoil_runs=0, target_cfm_per_impeller=TARGET, rpm_as_built=RPM0, omega_as_built=OMEGA0, rho=RHO, nu=NU, blades=NB,
        r_hub_m=R_HUB, r_tip_m=R_TIP, annulus_area_m2=A_ANN, cfm_per_m3s=CFM, n_sections_per_blade=N, motor_electrical_input_W=MOTOR_W,
        definitions=dict(
            angle_of_attack='pitch + offset - inflow angle; section shape, chord and polar unchanged',
            offset_uniform='the same D on every section',
            offset_outer='0 for r <= 75 mm, then linear in r up to D at the tip radius 105.4 mm',
            zero_thrust_flow='uniform axial inflow v_a = Q / annulus area, no swirl; first flow from zero at which the blade thrust is zero',
            balanced='every annulus: 0.5 sigma W^2 C_n = k_p v_a^2 and 0.5 sigma W^2 C_t = 2 v_a v_t; flow, thrust, power summed over the annuli',
            root='where an annulus has several balanced states the lowest inflow angle (lowest flow) is taken, as in the build; '
                 'the value with the highest is stored as if_highest_root_taken',
            reynolds='the build\'s treatment, unchanged: two fixed-Reynolds polars per section (W = U and W = sqrt(U^2 + 7^2) at '
                     '1250 rpm), linear in log(Re) between them at the actual W c / nu, held constant outside',
            polar_sources='as in the build\'s results.json: share of the summed |section thrust| resting on converged XFOIL points, '
                          'on gaps of at most 2 deg interpolated between converged neighbours, on the 4 deg blend from the last '
                          'converged angle into the flat-plate model, on the flat-plate model itself (Hoerner), and on longer holes',
            stall_marker_deg=STALL_DEG, xfoil_sweep_deg=[sb.PMETA['a_min'], sb.PMETA['a_max']]),
        k_p={kpkey(kp): KP_NAME[kp] for kp in KPS}))
    log('check against the build (D = 0, 1250 rpm)')
    res['verification'] = verify(base, stored)
    for row in res['verification']['rows']:
        log('   %-40s stored %.6f  here %.6f  (%+.4f %%)' % (row['quantity'], row['stored'], row['here'], row['difference_percent']))
    if not res['verification']['passed']:
        raise SystemExit('the rewritten solver does not reproduce the build within 0.5 % -- stopped')
    res['pitch'] = {}
    for name in ('uniform', 'outer'):
        log('pitch offset: ' + name)
        res['pitch'][name] = pitch_study(base, name, log)
    st = [prescribed(base, 0.0, offset_uniform(D))['thrust_N'] for D in D_GRID]
    res['pitch']['static_thrust_N_against_uniform_offset'] = dict(offset_deg=D_GRID.tolist(), thrust_N=st)
    res['pitch']['largest_static_thrust_at_any_uniform_offset_N'] = float(max(st))
    log('speed at as-built pitch')
    res['speed'] = speed_study(base, stored, log)
    res = clean(res)
    json.dump(res, open(os.path.join(HERE, 'whatif.json'), 'w'), separators=(',', ':'))
    open(os.path.join(HERE, 'README.md'), 'w').write(readme(res))
    open(os.path.join(HERE, 'pitch_table.md'), 'w').write(
        '# Flow against pitch offset at 1250 rpm, every 2 deg (build B polars)\n\n'
        'Balanced columns: flow CFM / blade thrust N / shaft power W. See README.md for the words.\n\n'
        '## A: the same offset D on every section\n\n' + pitch_table_md(res, 'uniform') + '\n\n'
        '## B: offset 0 up to r = 75 mm, then linear to D at the tip\n\n' + pitch_table_md(res, 'outer') + '\n')
    log('wrote whatif.json, README.md, pitch_table.md')


if __name__ == '__main__':
    main()
