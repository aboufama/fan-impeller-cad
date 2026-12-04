#!/usr/bin/env python3
"""Reviewer's own strip code (independent of analysis/xfoil_a/thrust.py and analysis/xfoil_b/03_strip.py).

Polars are tabulated on a common angle grid; integration in radius is done three ways:
    'mid'   sum(f * dr)                       (what both builders do)
    'trap'  trapezoid over the section radii r_0 .. r_N-1 only
    'trap+' trapezoid plus the two half strips at the ends (end values held)
"""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
AN = os.path.dirname(HERE)
RHO, NU, NB = 1.20, 1.5e-5, 6
OMEGA = 130.899694
CFM = 2118.88
R_HUB, R_TIP = 0.0399, 0.1054
A_ANN = math.pi * (R_TIP ** 2 - R_HUB ** 2)
AG = np.round(np.arange(-95.0, 135.0 + 1e-9, 0.05), 4)


def trapz(y, x):
    y = np.asarray(y, float); x = np.asarray(x, float)
    return float(((y[1:] + y[:-1]) * 0.5 * np.diff(x)).sum())


def hoerner(alpha_deg, cd0=0.0):
    a = np.radians(np.asarray(alpha_deg, float))
    s = np.sin(a)
    cn = s / (0.222 * np.abs(s) + 0.283)
    return cn * np.cos(a), np.abs(cn * s) + cd0


def tab_A(a, cl, cd, blend=6.0):
    """builder A's stated rule: linear inside the block, outside
       C = C_fp(a) + [C_last - C_fp(a_last)] exp(-|a - a_last| / blend), flat plate with Cd + 0.02; Cd >= 0.004"""
    a = np.asarray(a, float); cl = np.asarray(cl, float); cd = np.asarray(cd, float)
    fl, fd = hoerner(AG, 0.02)
    CL = np.interp(AG, a, cl); CD = np.interp(AG, a, cd)
    l0, d0 = hoerner(a[0], 0.02); l1, d1 = hoerner(a[-1], 0.02)
    lo, hi = AG < a[0], AG > a[-1]
    CL[lo] = fl[lo] + (cl[0] - l0) * np.exp(-(a[0] - AG[lo]) / blend)
    CD[lo] = fd[lo] + (cd[0] - d0) * np.exp(-(a[0] - AG[lo]) / blend)
    CL[hi] = fl[hi] + (cl[-1] - l1) * np.exp(-(AG[hi] - a[-1]) / blend)
    CD[hi] = fd[hi] + (cd[-1] - d1) * np.exp(-(AG[hi] - a[-1]) / blend)
    SRC = np.where(lo | hi, 3, 0)
    return CL, np.maximum(CD, 0.004), SRC


def tab_B(a, cl, cd, blend=4.0):
    """builder B's stated rule: linear inside, beyond the ends a linear blend over `blend` deg into the flat plate"""
    a = np.asarray(a, float); cl = np.asarray(cl, float); cd = np.asarray(cd, float)
    fl, fd = hoerner(AG, 0.0)
    CL = np.interp(AG, a, cl); CD = np.interp(AG, a, cd)
    w = np.clip((AG - a[-1]) / blend, 0, 1); m = AG > a[-1]
    CL[m] = (1 - w[m]) * cl[-1] + w[m] * fl[m]; CD[m] = (1 - w[m]) * cd[-1] + w[m] * fd[m]
    w2 = np.clip((a[0] - AG) / blend, 0, 1); m2 = AG < a[0]
    CL[m2] = (1 - w2[m2]) * cl[0] + w2[m2] * fl[m2]; CD[m2] = (1 - w2[m2]) * cd[0] + w2[m2] * fd[m2]
    SRC = np.where(m | m2, 3, 0)
    return CL, CD, SRC


def block(a, a_start, gap_max=2.0):
    """indices of the run of converged angles without a gap > gap_max that contains a_start (A's rule)"""
    a = np.asarray(a, float)
    cuts = np.where(np.diff(a) > gap_max + 1e-9)[0]
    blocks = np.split(np.arange(len(a)), cuts + 1)
    for b in blocks:
        if a_start is not None and a[b[0]] - 1e-9 <= a_start <= a[b[-1]] + 1e-9:
            return b
    return max(blocks, key=len)


class Rotor:
    """strips + tabulated polars.  CL/CD arrays: (nlev, nsec, len(AG)); nlev = 1 (fixed Re) or 2 (lo/hi)."""

    def __init__(self, r, dr, c, beta_deg, CL, CD, re_lo=None, re_hi=None, name=''):
        self.r = np.asarray(r, float); self.dr = np.asarray(dr, float); self.c = np.asarray(c, float)
        self.beta = np.radians(beta_deg); self.CL = np.asarray(CL); self.CD = np.asarray(CD)
        self.re_lo, self.re_hi = re_lo, re_hi
        self.n = len(self.r); self.U = OMEGA * self.r
        self.sigma = NB * self.c / (2 * math.pi * self.r)
        self.name = name
        self.clfac = np.ones(self.n)

    def sub(self, idx):
        idx = np.asarray(idx)
        R = Rotor(self.r[idx], self.dr[idx], self.c[idx], np.degrees(self.beta[idx]), self.CL[:, idx], self.CD[:, idx],
                  None if self.re_lo is None else self.re_lo[idx], None if self.re_hi is None else self.re_hi[idx],
                  self.name + ':sub')
        return R

    def coef(self, alpha_deg, W):
        a = np.clip(np.asarray(alpha_deg, float), AG[0], AG[-1] - 1e-9)
        x = (a - AG[0]) / (AG[1] - AG[0])
        i0 = np.floor(x).astype(int); f = x - i0
        k = np.arange(self.n)
        ev = lambda T, lv: T[lv, k, i0] * (1 - f) + T[lv, k, i0 + 1] * f      # noqa: E731
        if self.CL.shape[0] == 1:
            return ev(self.CL, 0) * self.clfac, ev(self.CD, 0)
        re_ = np.asarray(W, float) * self.c / NU
        lam = np.clip(np.log(np.maximum(re_, 1.0) / self.re_lo) / np.log(self.re_hi / self.re_lo), 0, 1)
        return (ev(self.CL, 0) * (1 - lam) + ev(self.CL, 1) * lam) * self.clfac, ev(self.CD, 0) * (1 - lam) + ev(self.CD, 1) * lam

    # ------------------------------------------------------------------ integration in radius
    def integ(self, f, how='mid'):
        f = np.asarray(f, float)
        if how == 'mid':
            return float((f * self.dr).sum())
        t = trapz(f, self.r)
        if how == 'trap':
            return t
        return t + f[0] * 0.5 * self.dr[0] + f[-1] * 0.5 * self.dr[-1]

    # ------------------------------------------------------------------ (3) prescribed uniform axial flow
    def prescribed(self, q_cfm, how='mid', detail=False):
        va = q_cfm / CFM / A_ANN
        W = np.hypot(self.U, va); phi = np.arctan2(va, self.U)
        alpha = np.degrees(self.beta - phi)
        cl, cd = self.coef(alpha, W)
        q = 0.5 * RHO * W ** 2 * self.c * NB
        dT = q * (cl * np.cos(phi) - cd * np.sin(phi))
        dM = q * (cl * np.sin(phi) + cd * np.cos(phi)) * self.r
        if detail:
            return dict(alpha=alpha, cl=cl, cd=cd, dT=dT, dM=dM, W=W)
        return self.integ(dT, how), self.integ(dM, how)

    def zero_thrust(self, how='mid'):
        qs = np.arange(0.0, 700.1, 1.0)
        T = np.array([self.prescribed(q, how)[0] for q in qs])
        k = np.where((T[:-1] > 0) & (T[1:] <= 0))[0]
        if not len(k):
            return None
        k = k[0]
        return float(qs[k] + T[k] / (T[k] - T[k + 1]))

    # ------------------------------------------------------------------ (4) operating point, strip by strip
    def operating(self, kp, pick='high', how='mid', detail=False, tiploss=None):
        """0.5 sigma W^2 Cn = F kp va^2 ; 0.5 sigma W^2 Ct = 2 F va vt ; va = W sin phi, vt = U - W cos phi.
        Root search of g(phi) = 0.5 sigma Cn - F kp sin^2 phi on a 0.02-degree grid of phi, then bisection.
        tiploss: None, or 'F' (Prandtl factor in the momentum terms)."""
        PH = np.radians(np.arange(0.02, 85.0, 0.02))

        def state(phi):
            if tiploss:
                f = (NB / 2) * (R_TIP - self.r) / (self.r * np.maximum(np.sin(phi), 1e-6))
                F = np.maximum((2 / np.pi) * np.arccos(np.clip(np.exp(-f), 0, 1)), 1e-3)
            else:
                F = np.ones(self.n)
            W = self.U / np.cos(phi)
            for _ in range(4):
                cl, cd = self.coef(np.degrees(self.beta - phi), W)
                ct = cl * np.sin(phi) + cd * np.cos(phi)
                den = 0.5 * self.sigma * ct + F * np.sin(2 * phi)
                W = np.where(den > 1e-9, 2 * F * self.U * np.sin(phi) / np.maximum(den, 1e-9), self.U / np.cos(phi))
                W = np.clip(W, 0.02 * self.U, 4 * self.U)
            cl, cd = self.coef(np.degrees(self.beta - phi), W)
            cn = cl * np.cos(phi) - cd * np.sin(phi); ct = cl * np.sin(phi) + cd * np.cos(phi)
            return W, cl, cd, cn, ct, F

        G = np.zeros((len(PH), self.n))
        for j, ph in enumerate(PH):
            W, cl, cd, cn, ct, F = state(np.full(self.n, ph))
            G[j] = 0.5 * self.sigma * cn - F * kp * np.sin(ph) ** 2
        phi = np.zeros(self.n); nroots = np.zeros(self.n, int)
        for i in range(self.n):
            g = G[:, i]
            idx = np.where((g[:-1] > 0) & (g[1:] <= 0))[0]
            nroots[i] = len(idx)
            if not len(idx):
                phi[i] = np.nan
                continue
            j = idx[-1] if pick == 'high' else idx[0]
            phi[i] = PH[j] + (PH[j + 1] - PH[j]) * g[j] / (g[j] - g[j + 1])
        ok = np.isfinite(phi)
        ph = np.where(ok, phi, 1e-3)
        W, cl, cd, cn, ct, F = state(ph)
        va = np.where(ok, W * np.sin(ph), 0.0); vt = np.where(ok, self.U - W * np.cos(ph), 0.0)
        q = 0.5 * RHO * W ** 2 * self.c * NB
        dT = np.where(ok, q * cn, 0.0); dM = np.where(ok, q * ct * self.r, 0.0)
        Q = self.integ(va * 2 * np.pi * self.r, how)
        out = dict(kp=kp, cfm=Q * CFM, thrust_N=self.integ(dT, how), torque_Nm=self.integ(dM, how),
                   power_W=self.integ(dM, how) * OMEGA, n_multi=int((nroots > 1).sum()), n_none=int((~ok).sum()),
                   cfm_F=self.integ(F * va * 2 * np.pi * self.r, how) * CFM,
                   momentum_N=self.integ(RHO * kp * F * va ** 2 * 2 * np.pi * self.r, how))
        if detail:
            out.update(alpha=np.degrees(self.beta - ph), phi=np.degrees(ph), va=va, vt=vt, W=W, cl=cl, cd=cd, dT=dT, dM=dM,
                       nroots=nroots)
        return out

    # ------------------------------------------------------------------ (5) CFD inflow
    def cfd(self, prof, mode='mean', how='mid', reversed_rule='as-is', dalpha=0.0, detail=False):
        up = prof['circumferential_averages']['above_z+4mm']; dn = prof['circumferential_averages']['below_z-39mm']
        ru = np.array([p['r_mm'] for p in up]) * 1e-3; rd = np.array([p['r_mm'] for p in dn]) * 1e-3
        g = lambda P, rr, k: np.interp(self.r, rr, np.array([p[k] for p in P]))        # noqa: E731
        va_u, va_d = -g(up, ru, 'Uz'), -g(dn, rd, 'Uz')
        vt_u, vt_d = g(up, ru, 'Utheta'), g(dn, rd, 'Utheta')
        if mode == 'mean':
            va, vt = 0.5 * (va_u + va_d), 0.5 * (vt_u + vt_d)
        elif mode == 'above':
            va, vt = va_u, vt_u
        elif mode == 'below':
            va, vt = va_d, vt_d
        elif mode == 'above_va_mean_vt':
            va, vt = va_u, 0.5 * (vt_u + vt_d)
        if reversed_rule == 'clamp':
            va = np.maximum(va, 0.0)
        ut = self.U - vt
        W = np.hypot(va, ut); phi = np.arctan2(va, ut)
        alpha = np.degrees(self.beta - phi) + dalpha
        cl, cd = self.coef(alpha, W)
        q = 0.5 * RHO * W ** 2 * self.c * NB
        dT = q * (cl * np.cos(phi) - cd * np.sin(phi)); dM = q * (cl * np.sin(phi) + cd * np.cos(phi)) * self.r
        if reversed_rule == 'exclude':
            m = va < 0
            dT = np.where(m, 0.0, dT); dM = np.where(m, 0.0, dM)
        out = dict(thrust_N=self.integ(dT, how), torque_Nm=self.integ(dM, how),
                   flow_cfm=self.integ(va * 2 * np.pi * self.r, how) * CFM,
                   reversed_from_mm=(float(self.r[va < 0].min() * 1e3) if (va < 0).any() else None),
                   thrust_reversed_N=float((dT * self.dr)[va < 0].sum()))
        if detail:
            out.update(va=va, vt=vt, va_u=va_u, va_d=va_d, alpha=alpha, phi=np.degrees(phi), cl=cl, cd=cd, dT=dT, dM=dM, W=W)
        return out


# ---------------------------------------------------------------------------------------------------- loaders
def load_A(blend=6.0):
    """builder A's per-section table in results.json: geometry + the XFOIL points A used (after A's selection)."""
    R = json.load(open(os.path.join(AN, 'xfoil_a', 'results.json')))
    P = R['per_section']
    r = np.array([p['r_mm'] for p in P]) * 1e-3; dr = np.array([p['dr_mm'] for p in P]) * 1e-3
    c = np.array([p['chord_mm'] for p in P]) * 1e-3; beta = np.array([p['pitch_deg'] for p in P])
    CL = np.zeros((1, len(P), len(AG))); CD = np.zeros_like(CL)
    for j, p in enumerate(P):
        rows = p['xfoil_points_used']['rows']
        a = [q[0] for q in rows]; cl = [q[1] for q in rows]; cd = [q[2] for q in rows]
        CL[0, j], CD[0, j], _ = tab_A(a, cl, cd, blend)
    return Rotor(r, dr, c, beta, CL, CD, name='A'), R


def load_B(blend=4.0, case='n5', only=None):
    """builder B's geometry table (results.json 'sections') + B's converged XFOIL points (polars_b.json),
    two Reynolds levels; every gap bridged linearly (B instead fills three holes > 2 deg from neighbours)."""
    R = json.load(open(os.path.join(AN, 'xfoil_b', 'results.json')))
    PJ = json.load(open(os.path.join(AN, 'xfoil_b', 'polars_b.json')))['polars']
    S = R['sections']
    idx = list(range(len(S))) if only is None else list(only)
    r = np.array([S[i]['r_mm'] for i in idx]) * 1e-3; dr = np.array([S[i]['dr_mm'] for i in idx]) * 1e-3
    c = np.array([S[i]['chord_mm'] for i in idx]) * 1e-3; beta = np.array([S[i]['pitch_deg'] for i in idx])
    CL = np.zeros((2, len(idx), len(AG))); CD = np.zeros_like(CL)
    for j, i in enumerate(idx):
        for l, lv in enumerate(('lo', 'hi')):
            p = PJ['%s_%03d_%s' % (case, i, lv)]
            CL[l, j], CD[l, j], _ = tab_B(p['alpha'], p['cl'], p['cd'], blend)
    re_lo = np.array([S[i]['Re_lo'] for i in idx]); re_hi = np.array([S[i]['Re_hi'] for i in idx])
    return Rotor(r, dr, c, beta, CL, CD, re_lo, re_hi, name='B'), R


def cfd_profiles():
    return json.load(open(os.path.join(AN, 'flowviz', 'cfd_radial_profiles.json')))
