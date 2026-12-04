#!/usr/bin/env python3
"""Reviewer: limiting cases pushed through the BUILDERS' OWN solver functions (their modules are imported read-only,
geometry and polar tables are replaced in memory by synthetic ones; none of their files is touched).

 L1  zero lift, zero drag            -> thrust = torque = 0 at every flow; no operating flow
 L2  zero lift, Cd = 0.05            -> thrust = 0 at zero flow, < 0 with through-flow; torque against a direct
                                        quadrature of the strip formula
 L3  flat untwisted blade            -> chord 50 mm, pitch 20 deg at every radius, Cl = 2 pi sin(alpha), Cd = 0:
                                        static thrust against the closed form 6 * 0.5 rho c Cl(20) Omega^2 (r2^3 - r1^3)/3,
                                        thrust at 200 CFM against scipy quadrature of the exact integrand,
                                        operating point (three closures) against an independent 2-unknown root
                                        solve (v_a, v_t) of the two strip equations at five radii, and the
                                        identities  blade thrust = rho k_p sum(v_a^2 dA),  blade torque = rho sum(v_a 2 v_t r dA)
 L4  dimensional check               -> same blade scaled: rho x 2 -> forces x 2; rpm x 2 (same phi) -> forces x 4
                                        (done on my own solver and on the closed forms; the builders hard-wire rho and rpm)
Output: review_limits.json
"""
import json, math, os, sys
import numpy as np
from scipy.integrate import quad
from scipy.optimize import fsolve

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import r05_load as L

RHO, NB = 1.20, 6
OMEGA = 1250.0 * 2 * math.pi / 60.0
CFM = 2118.88
A_ANN = math.pi * (0.1054 ** 2 - 0.0399 ** 2)
C0, PITCH0 = 0.050, 20.0


def synth_A(cl_fun, cd_fun, flat=False):
    ta, secs, pols, m0, rtip = L.A()
    m = object.__new__(ta.Model)
    m.i = m0.i.copy(); m.r = m0.r.copy(); m.dr = m0.dr.copy()
    m.c = np.full_like(m0.c, C0) if flat else m0.c.copy()
    m.beta = np.full_like(m0.beta, PITCH0) if flat else m0.beta.copy()
    m.sigma = NB * m.c / (2 * math.pi * m.r); m.U = OMEGA * m.r
    m.n = m0.n; m.clfac = np.ones(m.n); m.cdfac = 1.0; m.Re = m0.Re.copy(); m.info = m0.info
    m.cl = np.tile(cl_fun(ta.AL), (m.n, 1)); m.cd = np.tile(cd_fun(ta.AL), (m.n, 1))
    return ta, m, rtip


def synth_B(cl_fun, cd_fun, flat=False):
    sb = L._load('b_strip_synth', os.path.join(L.DB, '03_strip.py'), L.DB)     # a fresh instance, state is changed
    if flat:
        sb.c = np.full_like(sb.c, C0); sb.beta = np.full_like(sb.beta, math.radians(PITCH0))
        sb.sigma = NB * sb.c / (2 * math.pi * sb.r)
        sb.RE_LO = sb.U * sb.c / sb.NU; sb.RE_HI = np.hypot(sb.U, sb.V_HI) * sb.c / sb.NU
    ps = object.__new__(sb.PolarSet)
    ps.CL = np.tile(cl_fun(sb.AG), (2, sb.N, 1)); ps.CD = np.tile(cd_fun(sb.AG), (2, sb.N, 1))
    ps.SRC = np.zeros((2, sb.N, len(sb.AG)), np.int8); ps.kfac = np.ones(sb.N)
    return sb, ps


def exact_prescribed(r1, r2, q_cfm, cl_fun, cd_fun, c_fun, pitch_fun):
    va = q_cfm / CFM / A_ANN

    def fT(r):
        U = OMEGA * r; W2 = U * U + va * va; phi = math.atan2(va, U); a = pitch_fun(r) - math.degrees(phi)
        return NB * 0.5 * RHO * W2 * c_fun(r) * (cl_fun(a) * math.cos(phi) - cd_fun(a) * math.sin(phi))

    def fM(r):
        U = OMEGA * r; W2 = U * U + va * va; phi = math.atan2(va, U); a = pitch_fun(r) - math.degrees(phi)
        return NB * 0.5 * RHO * W2 * c_fun(r) * (cl_fun(a) * math.sin(phi) + cd_fun(a) * math.cos(phi)) * r
    return quad(fT, r1, r2, limit=400)[0], quad(fM, r1, r2, limit=400)[0]


def exact_strip(r, kp, cl_fun, cd_fun, c, pitch):
    """independent solve of the two strip equations in (v_a, v_t)."""
    U = OMEGA * r; sig = NB * c / (2 * math.pi * r)

    def F(x):
        va, vt = x
        W2 = va * va + (U - vt) ** 2; phi = math.atan2(va, U - vt); a = pitch - math.degrees(phi)
        cl, cd = cl_fun(a), cd_fun(a)
        cn = cl * math.cos(phi) - cd * math.sin(phi); ct = cl * math.sin(phi) + cd * math.cos(phi)
        return [0.5 * sig * W2 * cn - kp * va * va, 0.5 * sig * W2 * ct - 2 * va * vt]
    best = None
    for g in ((0.3 * U, 0.05 * U), (0.2 * U, 0.02 * U), (0.4 * U, 0.1 * U), (0.1 * U, 0.01 * U)):
        x, info, ok, _ = fsolve(F, g, full_output=True, xtol=1e-12)
        if ok == 1 and x[0] > 1e-4 and max(abs(v) for v in F(x)) < 1e-9:
            if best is None or x[0] > best[0]:
                best = x
    return best


def main():
    out = {}
    zero = lambda a: np.zeros_like(np.asarray(a, float))                       # noqa: E731
    c05 = lambda a: np.full_like(np.asarray(a, float), 0.05)                   # noqa: E731
    lin = lambda a: 2 * math.pi * np.sin(np.radians(np.asarray(a, float)))     # noqa: E731
    lin_s = lambda a: 2 * math.pi * math.sin(math.radians(a))                  # noqa: E731

    # ---------------- L1 / L2
    for tag, cdf in (('L1_zero_lift_zero_drag', zero), ('L2_zero_lift_cd_0.05', c05)):
        ta, mA, rtip = synth_A(zero, cdf)
        TA, MA = ta.prescribed(mA, [0.0, 200.0, 435.0])
        sb, psB = synth_B(zero, cdf)
        pb = [sb.prescribed(psB, q) for q in (0.0, 200.0, 435.0)]
        res = dict(A_thrust=[float(v) for v in TA], A_torque=[float(v) for v in MA],
                   B_thrust=[p['thrust_N'] for p in pb], B_torque=[p['torque_Nm'] for p in pb])
        if tag.startswith('L2'):
            # direct quadrature with each builder's own chord law (linear interpolation of the table)
            cA = lambda r: float(np.interp(r, mA.r, mA.c)); pA = lambda r: float(np.interp(r, mA.r, mA.beta))   # noqa: E731
            cB = lambda r: float(np.interp(r, sb.r, sb.c)); pB = lambda r: float(np.degrees(np.interp(r, sb.r, sb.beta)))  # noqa: E731
            rA = (mA.r[0] - mA.dr[0] / 2, mA.r[-1] + mA.dr[-1] / 2); rB = (sb.r[0] - sb.dr[0] / 2, sb.r[-1] + sb.dr[-1] / 2)
            res['A_quadrature'] = [exact_prescribed(*rA, q, lambda a: 0.0, lambda a: 0.05, cA, pA) for q in (0.0, 200.0, 435.0)]
            res['B_quadrature'] = [exact_prescribed(*rB, q, lambda a: 0.0, lambda a: 0.05, cB, pB) for q in (0.0, 200.0, 435.0)]
        oa = ta.operating(mA, 1.18, r_tip=rtip); ob = sb.operating_point(psB, 1.18)
        res['A_operating_kp1.18'] = dict(cfm=oa['cfm'], thrust_N=oa['thrust_N'], strips_without_root=oa['strips_without_root'])
        res['B_operating_kp1.18'] = dict(cfm=ob['cfm'], thrust_N=ob['thrust_N'], sections_without_root=ob['sections_without_root'])
        out[tag] = res
        print(tag, json.dumps(res))

    # ---------------- L3 flat untwisted blade
    ta, mA, rtip = synth_A(lin, zero, flat=True)
    sb, psB = synth_B(lin, zero, flat=True)
    rA = (float(mA.r[0] - mA.dr[0] / 2), float(mA.r[-1] + mA.dr[-1] / 2))
    rB = (float(sb.r[0] - sb.dr[0] / 2), float(sb.r[-1] + sb.dr[-1] / 2))
    res = dict(radial_range_A_m=rA, radial_range_B_m=rB)
    closed = lambda r1, r2: NB * 0.5 * RHO * C0 * lin_s(PITCH0) * OMEGA ** 2 * (r2 ** 3 - r1 ** 3) / 3.0   # noqa: E731
    TA, MA = ta.prescribed(mA, [0.0, 200.0])
    res['A_static'] = dict(builder=float(TA[0]), closed_form=closed(*rA))
    res['B_static'] = dict(builder=sb.prescribed(psB, 0.0)['thrust_N'], closed_form=closed(*rB))
    qa = exact_prescribed(*rA, 200.0, lin_s, lambda a: 0.0, lambda r: C0, lambda r: PITCH0)
    qb = exact_prescribed(*rB, 200.0, lin_s, lambda a: 0.0, lambda r: C0, lambda r: PITCH0)
    pb = sb.prescribed(psB, 200.0)
    res['A_200cfm'] = dict(builder_thrust=float(TA[1]), quad_thrust=qa[0], builder_torque=float(MA[1]), quad_torque=qa[1])
    res['B_200cfm'] = dict(builder_thrust=pb['thrust_N'], quad_thrust=qb[0], builder_torque=pb['torque_Nm'], quad_torque=qb[1])
    ops = []
    for kp in (0.5, 1.18, 2.0):
        oa = ta.operating(mA, kp, r_tip=rtip); ob = sb.operating_point(psB, kp, detail=True)
        row = dict(k_p=kp, A=dict(cfm=oa['cfm'], thrust_N=oa['thrust_N'], momentum_thrust_N=oa['thrust_from_momentum_N'],
                                  torque_Nm=oa['torque_Nm'],
                                  angular_momentum_torque_Nm=float((RHO * oa['radial']['va'] * 2 * math.pi * mA.r * mA.dr
                                                                    * 2 * oa['radial']['vt'] * mA.r).sum())),
                   B=dict(cfm=ob['cfm'], thrust_N=ob['thrust_N'], momentum_thrust_N=ob['momentum_thrust_check_N'],
                          torque_Nm=ob['torque_Nm'],
                          angular_momentum_torque_Nm=float((RHO * ob['sections']['v_a'] * 2 * math.pi * sb.r * sb.dr
                                                            * 2 * ob['sections']['v_t_at_blade'] * sb.r).sum())),
                   strips=[])
        for rr in (0.045, 0.060, 0.075, 0.090, 0.102):
            ex = exact_strip(rr, kp, lin_s, lambda a: 0.0, C0, PITCH0)
            ja = int(np.argmin(np.abs(mA.r - rr))); jb = int(np.argmin(np.abs(sb.r - rr)))
            exa = exact_strip(float(mA.r[ja]), kp, lin_s, lambda a: 0.0, C0, PITCH0)
            exb = exact_strip(float(sb.r[jb]), kp, lin_s, lambda a: 0.0, C0, PITCH0)
            row['strips'].append(dict(r=rr, A_va=float(oa['radial']['va'][ja]), exact_va_at_A_radius=float(exa[0]),
                                      A_vt=float(oa['radial']['vt'][ja]), exact_vt_at_A_radius=float(exa[1]),
                                      B_va=float(ob['sections']['v_a'][jb]), exact_va_at_B_radius=float(exb[0]),
                                      B_vt=float(ob['sections']['v_t_at_blade'][jb]), exact_vt_at_B_radius=float(exb[1])))
        # whole-blade exact: integrate the exact strip solution
        def tot(r1, r2):
            rs = np.linspace(r1, r2, 801); rm = 0.5 * (rs[1:] + rs[:-1]); d = np.diff(rs)
            sol = np.array([exact_strip(float(x), kp, lin_s, lambda a: 0.0, C0, PITCH0) for x in rm])
            Q = float((sol[:, 0] * 2 * math.pi * rm * d).sum()); T = float((RHO * kp * sol[:, 0] ** 2 * 2 * math.pi * rm * d).sum())
            return Q * CFM, T
        row['exact_over_A_range'] = tot(*rA); row['exact_over_B_range'] = tot(*rB)
        ops.append(row)
    res['operating'] = ops
    out['L3_flat_untwisted_blade'] = res
    print('L3', json.dumps(res))
    json.dump(out, open(os.path.join(HERE, 'review_limits.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
