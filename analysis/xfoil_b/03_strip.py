#!/usr/bin/env python3
"""Builder B, step 3: blade-element (strip) estimate of the impeller thrust from the XFOIL polars.

Reads sections_b.json and polars_b.json, writes results.json.
All numbers are for ONE impeller at 1250 rpm, counter-clockwise seen from +Z.
"""
import json, os, sys
import numpy as np
from common import *

S = json.load(open(os.path.join(HERE, 'sections_b.json')))
SEC = S['sections']
PJ = json.load(open(os.environ.get('XFB_POLARS', os.path.join(HERE, 'polars_b.json'))))
POL = PJ['polars']; PMETA = PJ['meta']

r = np.array([s['r_mm'] for s in SEC]) * 1e-3
dr = np.array([s['dr_mm'] for s in SEC]) * 1e-3
c = np.array([s['chord_mm'] for s in SEC]) * 1e-3
beta = np.radians([s['pitch_deg'] for s in SEC])
U = OMEGA * r
sigma = NB * c / (2 * np.pi * r)
N = len(r)
V_HI = PMETA['V_HI']
RE_LO = U * c / NU
RE_HI = np.hypot(U, V_HI) * c / NU

# ----------------------------------------------------------------------------- polar model
GAP_MAX = 2.0        # deg: longest gap between converged neighbours that is bridged by interpolation
BLEND = 4.0          # deg: beyond the last converged angle the XFOIL end value is blended linearly
                     #      into the flat-plate model over this many degrees
AG = np.arange(-100.0, 140.0 + 1e-9, 0.05)       # alpha grid of the tabulated polar, deg
ENV_MM = 1.0         # mm: radial window of the solution-branch envelope (sensitivity only)


def flat_plate(alpha_deg):
    """Fully separated thin plate (Hoerner, Fluid-Dynamic Drag, 2-D plate):
       C_N = 1 / (0.222 + 0.283 / |sin a|),  Cl = C_N cos a * sign(a),  Cd = C_N |sin a|."""
    a = np.radians(np.asarray(alpha_deg, float))
    s = np.abs(np.sin(a))
    cn = np.where(s > 1e-9, 1.0 / (0.222 + 0.283 / np.maximum(s, 1e-9)), 0.0)
    return cn * np.cos(a) * np.sign(np.sin(a)), cn * s


def tabulate(p, gap='linear'):
    """continuous Cl(alpha), Cd(alpha) on AG from the converged XFOIL points of one polar.
    src: 0 XFOIL (between adjacent converged points), 1 interpolated across a short gap (<= GAP_MAX),
         2 blend XFOIL -> flat plate, 3 flat plate, 4 hole longer than GAP_MAX (bridged along alpha only if no
         neighbouring section covers it), 5 hole longer than GAP_MAX filled from the neighbouring sections."""
    a = np.array(p['alpha'], float); cl = np.array(p['cl'], float); cd = np.array(p['cd'], float)
    clf, cdf = flat_plate(AG)
    if len(a) < 2:
        return clf, cdf, np.full(len(AG), 3, np.int8), dict(n=int(len(a)), a_lo=None, a_hi=None)
    da = PMETA['da']
    CL = np.interp(AG, a, cl); CD = np.interp(AG, a, cd)
    src = np.zeros(len(AG), np.int8)
    gaps = np.diff(a)
    for i in np.where(gaps > da * 1.5)[0]:
        m = (AG > a[i] + 1e-9) & (AG < a[i + 1] - 1e-9)
        src[m] = 1 if gaps[i] <= GAP_MAX + 1e-9 else 4
        if gap != 'linear':                  # sensitivity: hold the converged neighbour on one side of the gap
            n = i if gap == 'left' else i + 1
            CL[m] = cl[n]; CD[m] = cd[n]
    lo, hi = a[0], a[-1]
    w = np.clip((AG - hi) / BLEND, 0, 1); m = AG > hi
    CL[m] = (1 - w[m]) * cl[-1] + w[m] * clf[m]; CD[m] = (1 - w[m]) * cd[-1] + w[m] * cdf[m]
    src[m] = np.where(w[m] < 1, 2, 3)
    w = np.clip((lo - AG) / BLEND, 0, 1); m = AG < lo
    CL[m] = (1 - w[m]) * cl[0] + w[m] * clf[m]; CD[m] = (1 - w[m]) * cd[0] + w[m] * cdf[m]
    src[m] = np.where(w[m] < 1, 2, 3)
    return CL, CD, src, dict(n=int(len(a)), a_lo=float(lo), a_hi=float(hi))


class PolarSet:
    """tabulated polars of all sections for one XFOIL case; sections without their own polar in this
    case (sensitivity cases are run on every 10th section) take the two nearest computed sections,
    interpolated linearly in radius."""

    def __init__(self, case, kfac=None, only=None, gap='linear', envelope=None):
        ks = sorted({int(k.split('_')[1]) for k in POL if k.startswith(case + '_')})
        if only is not None:
            ks = [k for k in ks if k in only]
        self.case = case; self.ks = ks
        self.tab = {}
        for k in ks:
            for lv in ('lo', 'hi'):
                self.tab[(k, lv)] = tabulate(POL[f'{case}_{k:03d}_{lv}'], gap)
        self.CL = np.zeros((2, N, len(AG))); self.CD = np.zeros((2, N, len(AG)))
        self.SRC = np.zeros((2, N, len(AG)), np.int8)
        ksa = np.array(ks)
        for i in range(N):
            if i in ks:
                for j, lv in enumerate(('lo', 'hi')):
                    self.CL[j, i], self.CD[j, i], self.SRC[j, i], _ = self.tab[(i, lv)]
            else:
                jn = np.searchsorted(ksa, i)
                k0 = ksa[max(jn - 1, 0)]; k1 = ksa[min(jn, len(ksa) - 1)]
                w = 0.0 if k1 == k0 else float(np.clip((r[i] - r[k0]) / (r[k1] - r[k0]), 0, 1))
                for j, lv in enumerate(('lo', 'hi')):
                    t0 = self.tab[(k0, lv)]; t1 = self.tab[(k1, lv)]
                    self.CL[j, i] = (1 - w) * t0[0] + w * t1[0]
                    self.CD[j, i] = (1 - w) * t0[1] + w * t1[1]
                    self.SRC[j, i] = np.maximum(t0[2], t1[2])
        # holes longer than GAP_MAX inside a polar are NOT bridged along alpha: the values are taken from the
        # nearest sections (inward and outward, at most 3 mm away) whose own XFOIL polar covers that angle
        self.n_radial_fill = 0
        ksl = list(ks)
        for j in range(2):
            for n, i in enumerate(ksl):
                hole = self.SRC[j, i] == 4
                if not hole.any():
                    continue
                acc_cl = np.zeros(len(AG)); acc_cd = np.zeros(len(AG)); acc_w = np.zeros(len(AG))
                for step in (-1, +1):
                    got = np.zeros(len(AG), bool)
                    m = n + step
                    while 0 <= m < len(ksl) and abs(r[ksl[m]] - r[i]) <= 3.0e-3 and not got[hole].all():
                        kk = ksl[m]
                        okm = hole & ~got & (self.tab[(kk, ('lo', 'hi')[j])][2] <= 1)
                        w = 1.0 / abs(r[kk] - r[i])
                        acc_cl[okm] += w * self.tab[(kk, ('lo', 'hi')[j])][0][okm]
                        acc_cd[okm] += w * self.tab[(kk, ('lo', 'hi')[j])][1][okm]
                        acc_w[okm] += w
                        got |= okm
                        m += step
                f = hole & (acc_w > 0)
                self.CL[j, i, f] = acc_cl[f] / acc_w[f]; self.CD[j, i, f] = acc_cd[f] / acc_w[f]
                self.SRC[j, i, f] = 5
                self.n_radial_fill += int(f.sum())
        self.kfac = np.ones(N) if kfac is None else kfac
        # XFOIL has two converged solution branches at some angles (separation bubble closed or open); which one a
        # section lands on depends on the marching path, so neighbouring sections 0.25 mm apart can differ by 0.3
        # in Cl.  envelope='high' / 'low' brackets this: at every angle the section takes, among its own value and
        # the CONVERGED values of the sections within ENV_MM of it, the one with the highest / lowest lift
        if envelope in ('high', 'low'):
            CL0 = self.CL.copy(); CD0 = self.CD.copy(); S0 = self.SRC.copy()
            cols = np.arange(len(AG))
            for j in range(2):
                for i in range(N):
                    nb = np.where(np.abs(r - r[i]) <= ENV_MM * 1e-3 + 1e-9)[0]
                    ok = S0[j, nb] == 0
                    ok[list(nb).index(i)] = True
                    sc = np.where(ok, CL0[j, nb], -np.inf if envelope == 'high' else np.inf)
                    pick = np.argmax(sc, axis=0) if envelope == 'high' else np.argmin(sc, axis=0)
                    self.CL[j, i] = CL0[j, nb][pick, cols]; self.CD[j, i] = CD0[j, nb][pick, cols]

    def clcd(self, idx, alpha_deg, W):
        """Cl, Cd of sections idx at angle alpha_deg and relative speed W (own Reynolds number)."""
        idx = np.asarray(idx); a = np.asarray(alpha_deg, float); W = np.asarray(W, float)
        x = (np.clip(a, AG[0], AG[-1]) - AG[0]) / (AG[1] - AG[0])
        i0 = np.clip(np.floor(x).astype(int), 0, len(AG) - 2); f = x - i0
        re_ = W * c[idx] / NU
        lam = np.clip(np.log(np.maximum(re_, 1.0) / RE_LO[idx]) / np.log(RE_HI[idx] / RE_LO[idx]), 0, 1)
        def ev(T):
            lo = T[0, idx, i0] * (1 - f) + T[0, idx, i0 + 1] * f
            hi = T[1, idx, i0] * (1 - f) + T[1, idx, i0 + 1] * f
            return lo * (1 - lam) + hi * lam
        return ev(self.CL) * self.kfac[idx], ev(self.CD)

    def source(self, idx, alpha_deg):
        idx = np.asarray(idx); a = np.asarray(alpha_deg, float)
        i0 = np.clip(np.round((np.clip(a, AG[0], AG[-1]) - AG[0]) / (AG[1] - AG[0])).astype(int), 0, len(AG) - 1)
        return np.maximum(self.SRC[0, idx, i0], self.SRC[1, idx, i0])


ALL = np.arange(N)

# ----------------------------------------------------------------------------- (3) prescribed flow

def prescribed(ps, Q_cfm, detail=False):
    va = Q_cfm / CFM / A_ANN
    W = np.hypot(U, va); phi = np.arctan2(va, U)
    alpha = np.degrees(beta - phi)
    cl, cd = ps.clcd(ALL, alpha, W)
    cn = cl * np.cos(phi) - cd * np.sin(phi); ct = cl * np.sin(phi) + cd * np.cos(phi)
    q = 0.5 * RHO * W ** 2 * c * NB
    dT = q * cn; dM = q * ct * r
    T = float((dT * dr).sum()); M = float((dM * dr).sum())
    out = dict(cfm=float(Q_cfm), v_a=float(va), thrust_N=T, torque_Nm=M, shaft_power_W=M * OMEGA,
               sum_of_section_lift_N=float((q * cl * dr).sum()), sum_of_section_drag_N=float((q * cd * dr).sum()))
    if detail:
        out['sections'] = dict(alpha_deg=alpha, cl=cl, cd=cd, dT_dr=dT, dM_dr=dM, Re=W * c / NU,
                               src=ps.source(ALL, alpha))
    return out


def zero_thrust_flow(ps):
    from scipy.optimize import brentq
    f = lambda q: prescribed(ps, q)['thrust_N']
    qs = np.arange(0, 800.1, 5.0); ts = np.array([f(q) for q in qs])
    i = np.where((ts[:-1] > 0) & (ts[1:] <= 0))[0]
    if not len(i):
        return None
    return float(brentq(f, qs[i[0]], qs[i[0] + 1], xtol=1e-3))

# ----------------------------------------------------------------------------- (4) operating point

PHI = np.radians(np.arange(0.1, 89.0, 0.1))


def strip_state(ps, phi, tiploss):
    """for all sections at inflow angle phi (N,) : W from the swirl equation, coefficients, F."""
    if tiploss:
        f = (NB / 2) * (R_TIP - r) / (r * np.maximum(np.sin(phi), 1e-6))
        F = (2 / np.pi) * np.arccos(np.clip(np.exp(-f), 0, 1)); F = np.maximum(F, 1e-3)
    else:
        F = np.ones(N)
    W = U / np.cos(phi)
    for _ in range(3):                      # W <-> Reynolds number
        cl, cd = ps.clcd(ALL, np.degrees(beta - phi), W)
        ct = cl * np.sin(phi) + cd * np.cos(phi)
        den = 0.5 * sigma * ct + F * np.sin(2 * phi)
        W = np.where(den > 1e-9, 2 * F * U * np.sin(phi) / np.maximum(den, 1e-9), U / np.cos(phi))
        W = np.clip(W, 0.05 * U, 3 * U)
    cl, cd = ps.clcd(ALL, np.degrees(beta - phi), W)
    cn = cl * np.cos(phi) - cd * np.sin(phi); ct = cl * np.sin(phi) + cd * np.cos(phi)
    return W, cl, cd, cn, ct, F


def operating_point(ps, kp, tiploss=False, root='low', detail=False):
    """each annulus:  0.5 sigma W^2 Cn = F kp va^2 ,  0.5 sigma W^2 Ct = 2 F va vt
       va = W sin(phi), vt = U - W cos(phi).  The axial equation divided by W^2 is one equation in phi:
       g(phi) = 0.5 sigma Cn(phi) - F kp sin^2(phi) = 0   (W enters only through the Reynolds number)."""
    G = np.zeros((len(PHI), N))
    for j, ph in enumerate(PHI):
        W, cl, cd, cn, ct, F = strip_state(ps, np.full(N, ph), tiploss)
        G[j] = 0.5 * sigma * cn - F * kp * np.sin(ph) ** 2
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
    W, cl, cd, cn, ct, F = strip_state(ps, phi, tiploss)
    va = W * np.sin(phi); vt = U - W * np.cos(phi)
    q = 0.5 * RHO * W ** 2 * c * NB
    dT = q * cn; dM = q * ct * r
    Q = float((va * 2 * np.pi * r * dr).sum())
    T = float((dT * dr).sum()); M = float((dM * dr).sum())
    Tmom = float((RHO * kp * F * va ** 2 * 2 * np.pi * r * dr).sum())
    alpha = np.degrees(beta - phi)
    out = dict(k_p=kp, tip_loss=bool(tiploss), root=root, cfm=Q * CFM, flow_m3s=Q, thrust_N=T, torque_Nm=M,
               shaft_power_W=M * OMEGA, momentum_thrust_check_N=Tmom,
               sum_of_section_lift_N=float((q * cl * dr).sum()), sum_of_section_drag_N=float((q * cd * dr).sum()),
               mean_axial_velocity_ms=Q / A_ANN, sections_with_several_roots=int((nroots > 1).sum()),
               sections_without_root=int((nroots == 0).sum()))
    if detail:
        out['sections'] = dict(phi_deg=np.degrees(phi), alpha_deg=alpha, v_a=va, v_t_at_blade=vt, W=W, cl=cl, cd=cd,
                               dT_dr=dT, dM_dr=dM, Re=W * c / NU, src=ps.source(ALL, alpha), n_roots=nroots)
    return out

# ----------------------------------------------------------------------------- (5) CFD inflow

def cfd_inflow(ps, mode='mean', dalpha=0.0):
    d = json.load(open(CFD_PROFILES))
    ab = d['circumferential_averages']['above_z+4mm']; be = d['circumferential_averages']['below_z-39mm']
    ra = np.array([x['r_mm'] for x in ab]) * 1e-3; rb = np.array([x['r_mm'] for x in be]) * 1e-3
    uz_a = np.interp(r, ra, [x['Uz'] for x in ab]); ut_a = np.interp(r, ra, [x['Utheta'] for x in ab])
    uz_b = np.interp(r, rb, [x['Uz'] for x in be]); ut_b = np.interp(r, rb, [x['Utheta'] for x in be])
    if mode == 'mean':
        va = -0.5 * (uz_a + uz_b); vt = 0.5 * (ut_a + ut_b)
    elif mode == 'above':
        va = -uz_a; vt = ut_a
    Ut = U - vt
    W = np.hypot(va, Ut); phi = np.arctan2(va, Ut)
    alpha = np.degrees(beta - phi) + dalpha          # dalpha: sensitivity to the inflow angle only
    cl, cd = ps.clcd(ALL, alpha, W)
    cn = cl * np.cos(phi) - cd * np.sin(phi); ct = cl * np.sin(phi) + cd * np.cos(phi)
    q = 0.5 * RHO * W ** 2 * c * NB
    dT = q * cn; dM = q * ct * r
    bf = d['blade_force_per_radius']
    rc = np.array(bf['r_mm']) * 1e-3; fz = np.array(bf['dFz_dr']); mz = -np.array(bf['dMz_dr'])
    # CFD curves on the section radii (for the radius-by-radius comparison)
    fz_i = np.interp(r, rc, fz); mz_i = np.interp(r, rc, mz)
    T = float((dT * dr).sum()); M = float((dM * dr).sum())
    rev = va < 0
    bands = []
    for lo, hi in ((39.9, 55), (55, 70), (70, 85), (85, 95), (95, 105.4)):
        m = (r * 1e3 >= lo) & (r * 1e3 < hi)
        mc = (rc * 1e3 >= lo) & (rc * 1e3 < hi)
        bands.append(dict(r_from_mm=lo, r_to_mm=hi, xfoil_thrust_N=float((dT[m] * dr[m]).sum()),
                          cfd_thrust_N=float(fz[mc].sum() * 1e-3), xfoil_torque_Nm=float((dM[m] * dr[m]).sum()),
                          cfd_torque_Nm=float(mz[mc].sum() * 1e-3)))
    return dict(mode=mode, thrust_N=T, torque_Nm=M, shaft_power_W=M * OMEGA,
                sum_of_section_lift_N=float((q * cl * dr).sum()), sum_of_section_drag_N=float((q * cd * dr).sum()),
                cfd_blade_thrust_N=float(d['blade_pressure_force_total_N']['Fz']),
                cfd_blade_torque_Nm=float(-d['blade_pressure_force_total_N']['Mz_Nm']),
                cfd_curve_integral_thrust_N=float(fz.sum() * 1e-3), cfd_curve_integral_torque_Nm=float(mz.sum() * 1e-3),
                flow_through_bladed_annulus_cfm=float((va * 2 * np.pi * r * dr).sum() * CFM),
                reversed_flow_r_mm=[float(v) for v in r[rev] * 1e3],
                reversed_flow_from_r_mm=(float(r[rev].min() * 1e3) if rev.any() else None),
                thrust_from_reversed_region_N=float((dT[rev] * dr[rev]).sum()),
                bands=bands,
                sections=dict(v_a=va, v_t=vt, W=W, phi_deg=np.degrees(phi), alpha_deg=alpha, cl=cl, cd=cd,
                              dT_dr=dT, dM_dr=dM, cfd_dFz_dr=fz_i, cfd_dM_dr=mz_i, Re=W * c / NU,
                              src=ps.source(ALL, alpha)),
                cfd_raw=dict(r_mm=[float(v) for v in rc * 1e3], dFz_dr=[float(v) for v in fz], dM_dr=[float(v) for v in mz]))

# ----------------------------------------------------------------------------- Weinig cascade factor

def weinig_K(solidity, stagger_rad, n=80):
    """Lattice (interference) coefficient K = Cl(cascade) / Cl(isolated plate) of a cascade of flat plates
    (Weinig 1935), computed directly with a lumped-vortex method and the periodic vortex-row kernel;
    lift referred to the vector-mean velocity.  stagger = angle between chord and the axial direction.
    Limits reproduced: stagger 0 -> (2s/(pi c)) tanh(pi c/(2s)); stagger 90 deg -> (2s/(pi c)) tan(pi c/(2s))."""
    s = 1.0 / solidity                                 # pitch / chord
    d = np.exp(1j * stagger_rad)                       # chord direction; axial = real axis, cascade front = imaginary axis
    xe = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n + 1)))
    xv = xe[:-1] + 0.25 * np.diff(xe); xc = xe[:-1] + 0.75 * np.diff(xe)
    zv = xv * d; zc = xc * d
    nrm = 1j * d                                       # unit normal of the plates
    A = np.zeros((n, n))
    for j in range(n):
        w = (1.0 / (2j * s)) / np.tanh(np.pi * (zc - zv[j]) / s)      # u - i v of a row of unit vortices
        A[:, j] = (np.conj(w) * np.conj(nrm)).real
    alpha = 0.02
    winf = np.exp(1j * (stagger_rad - alpha))          # mean flow at incidence alpha to the plates
    rhs = np.full(n, -(winf * np.conj(nrm)).real)
    g = np.linalg.solve(A, rhs)
    return float(abs(g.sum()) / (np.pi * np.sin(alpha)))

# ----------------------------------------------------------------------------- main

def tolist(d):
    if isinstance(d, dict):
        return {k: tolist(v) for k, v in d.items()}
    if isinstance(d, np.ndarray):
        return [None if (isinstance(v, float) and not np.isfinite(v)) else v for v in np.round(d.astype(float), 5).tolist()] \
            if d.dtype.kind == 'f' else d.tolist()
    if isinstance(d, (np.floating,)):
        return float(d)
    if isinstance(d, (np.integer,)):
        return int(d)
    if isinstance(d, list):
        return [tolist(v) for v in d]
    return d


def convergence_stats(case, alpha_lo, alpha_hi):
    """share of (section, angle) points that XFOIL converged, inside [alpha_lo(k), alpha_hi(k)] (the
    angles the section actually works at), both Reynolds levels, on the 0.25 deg grid."""
    tot = 0; ok = 0; per = []
    da = PMETA['da']
    for key, p in POL.items():
        cs, k, lv = key.split('_'); k = int(k)
        if cs != case:
            continue
        lo = max(PMETA['a_min'], np.floor(alpha_lo[k] / da) * da); hi = min(PMETA['a_max'], np.ceil(alpha_hi[k] / da) * da)
        if hi < lo:
            continue
        grid = np.round(np.arange(lo, hi + 1e-9, da), 3)
        a = set(np.round(p['alpha'], 3).tolist())
        n_ok = sum(1 for g in grid if g in a)
        tot += len(grid); ok += n_ok
        per.append((k, lv, len(grid), n_ok))
    return ok, tot, per


def main():
    base = PolarSet('n5')
    res = dict(meta=dict(
        rpm=RPM, omega=OMEGA, rho=RHO, nu=NU, blades=NB, r_hub_m=R_HUB, r_tip_m=R_TIP, annulus_area_m2=A_ANN,
        n_sections_per_blade=N, cfm_per_m3s=CFM,
        polar_model=dict(
            xfoil=PMETA, gap_max_deg=GAP_MAX, blend_deg=BLEND,
            reynolds='two fixed-Re polars per section (W=U and W=sqrt(U^2+7^2)); coefficients interpolated '
                     'linearly in log(Re) at the actual W c/nu, held constant outside the two',
            flat_plate='C_N = 1/(0.222+0.283/|sin a|) (Hoerner), Cl = C_N cos a sign(a), Cd = C_N |sin a|; '
                       'beyond the last converged XFOIL angle the XFOIL end value is blended linearly into this '
                       'over %.0f deg' % BLEND)))
    # ---- (3)
    flows = np.arange(0, 500.1, 12.5)
    tq = [prescribed(base, q) for q in flows]
    res['thrust_vs_flow'] = tq
    res['zero_thrust_flow_cfm'] = zero_thrust_flow(base)
    res['static_thrust_N'] = tq[0]['thrust_N']
    res['thrust_at'] = {str(int(q)): prescribed(base, q) for q in (0, 175, 200, 435)}
    det = {str(int(q)): tolist(prescribed(base, q, detail=True)['sections']) for q in (0, 175, 200, 435)}
    # where the uniform-flow thrust curve itself crosses the three "thrust the air needs" curves (no swirl, one v_a
    # for the whole annulus) -- the crossings seen in the figure; the strip-by-strip points of (4) are the headline
    from scipy.optimize import brentq
    cross = []
    for kp in (0.5, 1.18, 2.0):
        f = lambda q: prescribed(base, q)['thrust_N'] - RHO * kp * (q / CFM / A_ANN) ** 2 * A_ANN
        try:
            qc = float(brentq(f, 1.0, res['zero_thrust_flow_cfm'] or 600.0, xtol=1e-3))
            pc = prescribed(base, qc)
            cross.append(dict(k_p=kp, cfm=qc, thrust_N=pc['thrust_N'], shaft_power_W=pc['shaft_power_W']))
        except Exception as e:
            cross.append(dict(k_p=kp, error=str(e)))
    res['uniform_flow_crossings'] = cross
    # ---- (4)
    ops = []
    for kp, name in ((0.50, 'duct-like, jet leaves at the rotor area (k_p = 0.50)'),
                     (1.18, 'propeller in a hole, sigma_d = 0.65 (k_p = 1.18)'),
                     (2.00, 'free rotor (k_p = 2.0)')):
        o = operating_point(base, kp, detail=True)
        o['closure'] = name
        hi = operating_point(base, kp, root='high')
        o['if_highest_root_taken'] = dict(cfm=hi['cfm'], thrust_N=hi['thrust_N'], shaft_power_W=hi['shaft_power_W'])
        tl = operating_point(base, kp, tiploss=True)
        o['with_prandtl_tip_loss'] = dict(cfm=tl['cfm'], thrust_N=tl['thrust_N'], shaft_power_W=tl['shaft_power_W'])
        ops.append(o)
    # ---- (5)
    cf = cfd_inflow(base)
    cf_above = cfd_inflow(base, 'above')
    # ---- sensitivities
    sens = {}
    def summary(ps):
        out = dict(static_thrust_N=prescribed(ps, 0)['thrust_N'], thrust_175_N=prescribed(ps, 175)['thrust_N'],
                   thrust_200_N=prescribed(ps, 200)['thrust_N'], thrust_435_N=prescribed(ps, 435)['thrust_N'],
                   zero_thrust_flow_cfm=zero_thrust_flow(ps))
        for kp in (0.5, 1.18, 2.0):
            o = operating_point(ps, kp)
            out[f'op_kp{kp:g}'] = dict(cfm=o['cfm'], thrust_N=o['thrust_N'], shaft_power_W=o['shaft_power_W'])
        cc = cfd_inflow(ps)
        out['cfd_inflow'] = dict(thrust_N=cc['thrust_N'], torque_Nm=cc['torque_Nm'])
        return out
    ks = set(PMETA['sensitivity_sections'])
    have = {k.split('_')[0] for k in POL}
    sens['baseline_all_sections'] = summary(base)
    # the baseline restricted to the same sections as the sensitivity cases (so that only the setting differs)
    sens['baseline_on_every_10th_section'] = summary(PolarSet('n5', only=ks))
    if 'n9' in have:
        sens['ncrit_9_on_every_10th_section'] = summary(PolarSet('n9'))
    if 'turb' in have:
        sens['fully_turbulent_xtr_0.05_on_every_10th_section'] = summary(PolarSet('turb'))
    chk = set(PMETA.get('check_sections', []))
    if chk and {'p240', 'nose2', 'taper2'} & have:
        sens['baseline_on_the_5_check_sections'] = summary(PolarSet('n5', only=chk))
        for cs, nm in (('p240', 'check_240_panels_on_5_sections'), ('nose2', 'check_elliptic_nose_2to1_on_5_sections'),
                       ('taper2', 'check_tail_taper_2_thicknesses_on_5_sections')):
            if cs in have:
                sens[nm] = summary(PolarSet(cs))
    # short gaps between converged neighbours: linear interpolation (baseline) against holding either neighbour
    sens['gaps_hold_lower_angle_neighbour'] = summary(PolarSet('n5', gap='left'))
    sens['gaps_hold_higher_angle_neighbour'] = summary(PolarSet('n5', gap='right'))
    # XFOIL's two solution branches: upper / lower envelope over the sections within ENV_MM (see PolarSet)
    sens['solution_branch_upper_envelope_within_1mm'] = summary(PolarSet('n5', envelope='high'))
    sens['solution_branch_lower_envelope_within_1mm'] = summary(PolarSet('n5', envelope='low'))
    # Reynolds number: baseline polars taken at one level only
    for lv, nm in ((0, 'reynolds_low_level_only'), (1, 'reynolds_high_level_only')):
        ps = PolarSet('n5'); ps.CL[1 - lv] = ps.CL[lv]; ps.CD[1 - lv] = ps.CD[lv]
        sens[nm] = summary(ps)
    # no blend: flat plate immediately beyond the last converged angle is covered by BLEND -> report BLEND=0.5
    # cascade (Weinig) factor on Cl
    K = np.array([weinig_K(sigma[i], np.pi / 2 - beta[i]) for i in range(N)])
    psK = PolarSet('n5', kfac=K)
    sens['weinig_cascade_factor_on_cl'] = summary(psK)
    sens['weinig_cascade_factor_on_cl']['K_hub_mid_tip'] = [float(K[5]), float(K[N // 2]), float(K[N - 20])]
    # flat-plate model everywhere outside XFOIL without blending
    # range of each operating point over the variants that were computed (transition setting, Reynolds level,
    # gap treatment, cascade factor, tip loss, root choice); the transition variants are applied as the ratio
    # to the baseline evaluated on the same every-10th sections
    for o in ops:
        key = 'op_kp%g' % o['k_p']
        b10 = sens['baseline_on_every_10th_section'][key]
        cand = {'baseline': (o['cfm'], o['thrust_N'])}
        for nm, v in sens.items():
            if nm.startswith('baseline') or key not in v:
                continue
            if 'every_10th' in nm:
                cand[nm] = (o['cfm'] * v[key]['cfm'] / b10['cfm'], o['thrust_N'] * v[key]['thrust_N'] / b10['thrust_N'])
            elif 'check_' in nm:
                b5 = sens['baseline_on_the_5_check_sections'][key]
                cand[nm] = (o['cfm'] * v[key]['cfm'] / b5['cfm'], o['thrust_N'] * v[key]['thrust_N'] / b5['thrust_N'])
            else:
                cand[nm] = (v[key]['cfm'], v[key]['thrust_N'])
        cand['prandtl_tip_loss'] = (o['with_prandtl_tip_loss']['cfm'], o['with_prandtl_tip_loss']['thrust_N'])
        cand['highest_root'] = (o['if_highest_root_taken']['cfm'], o['if_highest_root_taken']['thrust_N'])
        o['variants'] = {k: dict(cfm=float(v[0]), thrust_N=float(v[1])) for k, v in cand.items()}
        o['cfm_low'] = float(min(v[0] for v in cand.values())); o['cfm_high'] = float(max(v[0] for v in cand.values()))
        o['thrust_low_N'] = float(min(v[1] for v in cand.values())); o['thrust_high_N'] = float(max(v[1] for v in cand.values()))
    res['operating_points'] = [tolist({k: v for k, v in o.items() if k != 'sections'}) for o in ops]
    res['with_cfd_inflow'] = tolist({k: v for k, v in cf.items() if k not in ('sections',)})
    res['with_cfd_inflow_upstream_plane_only'] = dict(thrust_N=cf_above['thrust_N'], torque_Nm=cf_above['torque_Nm'])
    res['with_cfd_inflow']['angle_of_attack_sensitivity'] = {
        ('%+.0f_deg' % da_): dict(thrust_N=cfd_inflow(base, dalpha=da_)['thrust_N'], torque_Nm=cfd_inflow(base, dalpha=da_)['torque_Nm'])
        for da_ in (-2.0, -1.0, 1.0, 2.0)}
    res['sensitivities'] = tolist(sens)
    # ---- convergence statistics inside the angles actually used
    a_all = [np.array(det[q]['alpha_deg']) for q in det] + [np.array(o['sections']['alpha_deg']) for o in ops] \
        + [np.array(cf['sections']['alpha_deg'])]
    # working range per section: prescribed flows 0..435 CFM (alpha = pitch - phi) and the operating points
    a_lo = np.degrees(beta - np.arctan2(435 / CFM / A_ANN, U)); a_hi = np.degrees(beta)
    a_lo = np.minimum(a_lo, np.min([a for a in a_all], axis=0)); a_hi = np.maximum(a_hi, np.max([a for a in a_all], axis=0))
    ok, tot, per = convergence_stats('n5', a_lo, a_hi)
    # narrower: the operating band 175..200 CFM and the three operating points
    b_all = [np.array(det['175']['alpha_deg']), np.array(det['200']['alpha_deg'])] + [np.array(o['sections']['alpha_deg']) for o in ops]
    b_lo = np.min(b_all, axis=0); b_hi = np.max(b_all, axis=0)
    ok2, tot2, _ = convergence_stats('n5', b_lo, b_hi)
    tried = sum(len(p['tried']) for k, p in POL.items() if k.startswith('n5_'))
    conv = sum(len(p['alpha']) for k, p in POL.items() if k.startswith('n5_'))
    nominal = PMETA['nominal_points'] * sum(1 for k in POL if k.startswith('n5_'))
    empty = [k for k, p in POL.items() if k.startswith('n5_') and len(p['alpha']) < 2]
    res['xfoil'] = dict(
        ncrit_baseline=5.0, reynolds_min=float(RE_LO.min()), reynolds_max=float(RE_HI.max()),
        reynolds_lo_hub_mid_tip=[float(RE_LO[5]), float(RE_LO[N // 2]), float(RE_LO[N - 20])],
        polars_baseline=sum(1 for k in POL if k.startswith('n5_')),
        points_nominal_grid=nominal, points_attempted=tried, points_converged=conv,
        converged_fraction_of_nominal_grid=conv / nominal,
        converged_fraction_in_working_range=ok / tot, working_range_points=tot,
        working_range_definition='per section: all angles between the smallest and largest angle of attack met in '
                                 'the prescribed-flow sweep 0..435 CFM, the three operating points and the CFD-inflow '
                                 'case, clipped to the XFOIL sweep -14..+20 deg, both Reynolds levels',
        converged_fraction_in_operating_band=ok2 / max(tot2, 1), operating_band_points=tot2,
        operating_band_definition='angles met between 175 and 200 CFM (prescribed) and at the three operating points',
        polars_without_converged_points=empty,
        hangs=sum(p['hangs'] for k, p in POL.items() if k.startswith('n5_')))
    # where XFOIL did not converge: nominal 0.25 deg grid points without a converged value, in 2 deg bins of alpha
    grid = np.round(np.arange(PMETA['a_min'], PMETA['a_max'] + 1e-9, PMETA['da']), 3)
    miss = np.zeros(len(grid), int); longest = 0.0; nlong = 0; early = []
    for key, p in POL.items():
        if not key.startswith('n5_'):
            continue
        a = set(np.round(p['alpha'], 3).tolist())
        miss += np.array([0 if g in a else 1 for g in grid])
        if len(p['alpha']) > 1:
            gmax = float(np.max(np.diff(p['alpha'])))
            longest = max(longest, gmax); nlong += int(gmax > GAP_MAX + 1e-9)
            if p['alpha'][-1] < PMETA['a_max'] - 1.0 or p['alpha'][0] > PMETA['a_min'] + 1.0:
                early.append([key, p['alpha'][0], p['alpha'][-1]])
    edges = np.arange(PMETA['a_min'], PMETA['a_max'] + 0.1, 2.0)
    res['xfoil']['not_converged_by_alpha_bin'] = [
        dict(alpha_from=float(lo), alpha_to=float(lo + 2), n=int(miss[(grid >= lo) & (grid < lo + 2 + (1e-9 if lo + 2 >= PMETA['a_max'] else 0))].sum()))
        for lo in edges[:-1]]
    res['xfoil']['longest_gap_between_converged_neighbours_deg'] = longest
    res['xfoil']['polars_with_a_hole_longer_than_2deg'] = nlong
    res['xfoil']['polars_ending_more_than_1deg_inside_the_sweep'] = early
    res['xfoil']['points_filled_from_neighbour_sections'] = int(base.n_radial_fill)
    # share of thrust that rests on each kind of polar value
    def shares(secs):
        src = np.array(secs['src']); dT = np.array(secs['dT_dr']) * dr
        tot_ = np.abs(dT).sum()
        return {nm: float(np.abs(dT[src == v]).sum() / tot_) for v, nm in
                ((0, 'xfoil_converged'), (1, 'interpolated_short_gap'), (2, 'blend_to_flat_plate'), (3, 'flat_plate'),
                 (4, 'long_hole_bridged_along_alpha'), (5, 'long_hole_filled_from_neighbour_sections'))}
    res['thrust_share_by_polar_source'] = {
        'prescribed_%s_cfm' % q: shares(det[q]) for q in det}
    for o in ops:
        res['thrust_share_by_polar_source']['op_kp%g' % o['k_p']] = shares(o['sections'])
    res['thrust_share_by_polar_source']['cfd_inflow'] = shares(cf['sections'])
    # ---- per-section tables
    table = []
    for i, s in enumerate(SEC):
        row = {k: s[k] for k in ('i', 'r_mm', 'dr_mm', 'chord_mm', 'pitch_deg', 'thickness_mm', 't_over_c',
                                 'camber_max_frac', 'camber_max_x', 'solidity', 'U_ms')}
        row['Re_lo'] = float(RE_LO[i]); row['Re_hi'] = float(RE_HI[i]); row['weinig_K'] = float(K[i])
        for lv in ('lo', 'hi'):
            p = POL.get(f'n5_{i:03d}_{lv}')
            row[f'xfoil_{lv}'] = None if p is None else dict(
                n_converged=len(p['alpha']), n_tried=len(p['tried']),
                a_first=(p['alpha'][0] if p['alpha'] else None), a_last=(p['alpha'][-1] if p['alpha'] else None))
        table.append(row)
    res['sections'] = table
    res['section_loads'] = dict(
        r_mm=tolist(r * 1e3),
        prescribed=det,
        operating_points={('kp%g' % o['k_p']): tolist(o['sections']) for o in ops},
        cfd_inflow=tolist(cf['sections']))
    # ---- check against the earlier section table (analysis/sections.json), read only now that the own table exists
    try:
        ref = json.load(open(os.path.join(REPO, 'analysis', 'sections.json')))['sections']
        rmm = r * 1e3
        cmp_rows = []
        for s in ref:
            if not (rmm[0] <= s['r'] <= rmm[-1]):
                continue
            ch = float(np.interp(s['r'], rmm, c * 1e3)); pt = float(np.interp(s['r'], rmm, np.degrees(beta)))
            ptv = float(np.interp(s['r'], rmm, [q['pitch_vertex_deg'] for q in SEC]))
            th = float(np.interp(s['r'], rmm, [q['thickness_mm'] for q in SEC]))
            cmp_rows.append(dict(r_mm=s['r'], chord_b_mm=ch, chord_ref_mm=s['chord'], d_chord_mm=ch - s['chord'],
                                 pitch_b_deg=pt, pitch_ref_deg=s['pitch_deg'], d_pitch_deg=pt - s['pitch_deg'],
                                 pitch_b_farthest_vertices_deg=ptv, thickness_b_mm=th, thickness_ref_mm=s.get('thickness')))
        res['compare_with_sections_json'] = dict(
            note='builder-B values (cut from the STL, chord through the centres of the rounded edges) minus the earlier '
                 'parametric table, at the radii of that table',
            rows=cmp_rows,
            max_abs_d_chord_mm=max(abs(q['d_chord_mm']) for q in cmp_rows),
            max_abs_d_pitch_deg=max(abs(q['d_pitch_deg']) for q in cmp_rows),
            mean_d_chord_mm=float(np.mean([q['d_chord_mm'] for q in cmp_rows])),
            mean_d_pitch_deg=float(np.mean([q['d_pitch_deg'] for q in cmp_rows])))
    except Exception as e:                     # the check is optional
        res['compare_with_sections_json'] = dict(error=str(e))
    json.dump(res, open(os.environ.get('XFB_RESULTS', os.path.join(HERE, 'results.json')), 'w'), indent=None, separators=(',', ':'))
    # ---- console summary
    print('static thrust %.3f N ; zero-thrust flow %.1f CFM' % (res['static_thrust_N'], res['zero_thrust_flow_cfm'] or -1))
    for q in ('0', '175', '200', '435'):
        t = res['thrust_at'][q]; print('  Q=%s CFM: T=%.3f N  P=%.2f W' % (q, t['thrust_N'], t['shaft_power_W']))
    print('  uniform-flow crossings:', ['kp %.2f: %.0f CFM %.2f N' % (c_['k_p'], c_.get('cfm', -1), c_.get('thrust_N', -1)) for c_ in res['uniform_flow_crossings']])
    for o in res['operating_points']:
        print('  kp=%.2f range over variants: %.0f..%.0f CFM, %.3f..%.3f N' % (o['k_p'], o['cfm_low'], o['cfm_high'], o['thrust_low_N'], o['thrust_high_N']))
        print('  kp=%.2f: Q=%.1f CFM T=%.3f N P=%.2f W  (mom %.3f; multi-root sections %d; high root: %.1f CFM; tip loss: %.1f CFM %.3f N)' % (
            o['k_p'], o['cfm'], o['thrust_N'], o['shaft_power_W'], o['momentum_thrust_check_N'], o['sections_with_several_roots'],
            o['if_highest_root_taken']['cfm'], o['with_prandtl_tip_loss']['cfm'], o['with_prandtl_tip_loss']['thrust_N']))
    print('  CFD inflow: T=%.3f N (CFD %.3f)  torque=%.4f N m (CFD %.4f); reversed flow from r=%s mm' % (
        cf['thrust_N'], cf['cfd_blade_thrust_N'], cf['torque_Nm'], cf['cfd_blade_torque_Nm'], cf['reversed_flow_from_r_mm']))
    print('     upstream plane only: T=%.3f ; alpha -2/-1/+1/+2 deg: %s' % (cf_above['thrust_N'], ' '.join('%.3f' % v['thrust_N'] for v in res['with_cfd_inflow']['angle_of_attack_sensitivity'].values())))
    for b in cf['bands']:
        print('     r %5.1f-%5.1f: T xfoil %.3f cfd %.3f | M xfoil %.4f cfd %.4f' % (b['r_from_mm'], b['r_to_mm'], b['xfoil_thrust_N'], b['cfd_thrust_N'], b['xfoil_torque_Nm'], b['cfd_torque_Nm']))
    print('  xfoil converged fraction: nominal grid %.3f, working range %.3f, operating band %.3f' % (
        res['xfoil']['converged_fraction_of_nominal_grid'], res['xfoil']['converged_fraction_in_working_range'],
        res['xfoil']['converged_fraction_in_operating_band']))
    for k, v in res['sensitivities'].items():
        print('  %-48s T0 %.3f T175 %.3f T200 %.3f T435 %.3f Q0 %s | ops %s | cfd-inflow %.3f' % (
            k, v['static_thrust_N'], v['thrust_175_N'], v['thrust_200_N'], v['thrust_435_N'],
            ('%.0f' % v['zero_thrust_flow_cfm']) if v['zero_thrust_flow_cfm'] else 'none',
            ' '.join('%.0f/%.3f' % (v['op_kp%g' % kp]['cfm'], v['op_kp%g' % kp]['thrust_N']) for kp in (0.5, 1.18, 2.0)),
            v['cfd_inflow']['thrust_N']))


if __name__ == '__main__':
    main()
