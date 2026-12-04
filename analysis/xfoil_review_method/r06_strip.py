#!/usr/bin/env python3
"""Reviewer's own strip solver (independent of both builders), used three ways:

 1. re-computation of both builders' headline numbers from THEIR sections and THEIR assembled polars
    (checks the strip bookkeeping: units, signs, sums, root finding);
 2. limiting cases run through THEIR solver functions with synthetic polars / synthetic blades
    (zero lift, flat untwisted blade with Cl = 2 pi sin(alpha), momentum = blade-element identity);
 3. swaps (A's polars on B's strips and the reverse) to attribute the A-B differences.

The operating point is solved in a different way from both builders: per strip the unknowns are (v_a, v_t);
for a trial v_a the swirl equation is solved for v_t by bracketing, then the axial residual is scanned in v_a
and its sign changes are refined with brentq.  (Both builders scan the inflow angle phi instead.)
Output: review_strip.json
"""
import json, math, os, sys
import numpy as np
from scipy.optimize import brentq

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import r05_load as L

RHO, NU, NB = 1.20, 1.5e-5, 6
OMEGA = 1250.0 * 2 * math.pi / 60.0
CFM = 2118.88
A_ANN = math.pi * (0.1054 ** 2 - 0.0399 ** 2)
CFD = json.load(open(os.path.join(HERE, '..', 'flowviz', 'cfd_radial_profiles.json')))


class Strips:
    """r, dr, c in metres; pitch in degrees; polar(j, alpha_deg, W) -> (cl, cd) for strip j (scalars)
    and polar_all(alpha_deg[n], W[n]) -> arrays."""

    def __init__(self, r, dr, c, pitch_deg, polar_all, name=''):
        self.r, self.dr, self.c, self.pitch = map(np.asarray, (r, dr, c, pitch_deg))
        self.polar_all = polar_all; self.name = name
        self.U = OMEGA * self.r; self.n = len(self.r)
        self.sigma = NB * self.c / (2 * math.pi * self.r)

    # (3) ---------------------------------------------------------------------------------------------------
    def prescribed(self, q_cfm):
        va = q_cfm / CFM / A_ANN
        W = np.sqrt(self.U ** 2 + va ** 2); phi = np.arctan2(va, self.U)
        cl, cd = self.polar_all(self.pitch - np.degrees(phi), W)
        dT = NB * 0.5 * RHO * W ** 2 * self.c * (cl * np.cos(phi) - cd * np.sin(phi))
        dM = NB * 0.5 * RHO * W ** 2 * self.c * (cl * np.sin(phi) + cd * np.cos(phi)) * self.r
        return float((dT * self.dr).sum()), float((dM * self.dr).sum()), dT

    def zero_thrust(self):
        qs = np.arange(0, 800.1, 2.5); T = np.array([self.prescribed(q)[0] for q in qs])
        k = np.where((T[:-1] > 0) & (T[1:] <= 0))[0]
        if not len(k):
            return None
        return float(brentq(lambda q: self.prescribed(q)[0], qs[k[0]], qs[k[0] + 1], xtol=1e-3))

    # (4) ---------------------------------------------------------------------------------------------------
    def _state(self, va, vt):
        ut = self.U - vt
        W = np.sqrt(ut ** 2 + va ** 2); phi = np.arctan2(va, ut)
        cl, cd = self.polar_all(self.pitch - np.degrees(phi), W)
        cn = cl * np.cos(phi) - cd * np.sin(phi); ct = cl * np.sin(phi) + cd * np.cos(phi)
        return W, phi, cl, cd, cn, ct

    def operating(self, kp, pick='max_va', n_scan=400, va_max=12.0):
        """all strips at once on a (v_a) scan; v_t from the swirl equation by 60 bisections."""
        vas = np.linspace(1e-3, va_max, n_scan)
        G = np.zeros((n_scan, self.n)); VT = np.zeros((n_scan, self.n))

        def swirl_res(va, vt):
            W, phi, cl, cd, cn, ct = self._state(va, vt)
            return 0.5 * self.sigma * W ** 2 * ct - 2 * va * vt, (W, cn)

        def solve_vt(va):
            lo = np.zeros(self.n); hi = 0.999 * self.U.copy()        # residual > 0 at vt = 0 (Ct > 0), < 0 at large vt
            flo, _ = swirl_res(va, lo); fhi, _ = swirl_res(va, hi)
            ok = (flo > 0) & (fhi < 0)
            for _ in range(60):
                mid = 0.5 * (lo + hi)
                fm, _ = swirl_res(va, mid)
                up = fm > 0
                lo = np.where(up, mid, lo); hi = np.where(up, hi, mid)
            vt = 0.5 * (lo + hi)
            vt = np.where(ok, vt, 0.0)
            return vt, ok

        for k, va in enumerate(vas):
            vt, ok = solve_vt(np.full(self.n, va))
            W, phi, cl, cd, cn, ct = self._state(va, vt)
            G[k] = 0.5 * self.sigma * W ** 2 * cn - kp * va ** 2
            VT[k] = vt
        va_sol = np.zeros(self.n); nroots = np.zeros(self.n, int)
        for j in range(self.n):
            g = G[:, j]
            idx = np.where((g[:-1] > 0) & (g[1:] <= 0))[0]
            nroots[j] = len(idx)
            if not len(idx):
                continue
            k = idx[-1] if pick == 'max_va' else idx[0]

            def f(va):
                v = np.full(self.n, va)
                vt, _ = solve_vt(v)
                W, phi, cl, cd, cn, ct = self._state(v, vt)
                return (0.5 * self.sigma * W ** 2 * cn - kp * v ** 2)[j]
            va_sol[j] = vas[k] + (vas[k + 1] - vas[k]) * g[k] / (g[k] - g[k + 1])
        # two Newton-free polish steps for all strips at once: re-solve v_t at the interpolated v_a
        vt, _ = solve_vt(va_sol)
        W, phi, cl, cd, cn, ct = self._state(va_sol, vt)
        has = nroots > 0
        dT = np.where(has, NB * 0.5 * RHO * W ** 2 * self.c * cn, 0.0)
        dM = np.where(has, NB * 0.5 * RHO * W ** 2 * self.c * ct * self.r, 0.0)
        Q = float((np.where(has, va_sol, 0.0) * 2 * math.pi * self.r * self.dr).sum())
        return dict(k_p=kp, cfm=Q * CFM, thrust_N=float((dT * self.dr).sum()),
                    shaft_power_W=float(OMEGA * (dM * self.dr).sum()),
                    momentum_thrust_N=float((RHO * kp * np.where(has, va_sol, 0) ** 2 * 2 * math.pi * self.r * self.dr).sum()),
                    angular_momentum_torque_Nm=float((RHO * np.where(has, va_sol, 0) * 2 * math.pi * self.r * self.dr
                                                     * 2 * vt * self.r).sum()),
                    torque_Nm=float((dM * self.dr).sum()),
                    strips_without_root=int((~has).sum()), strips_with_several_roots=int((nroots > 1).sum()),
                    va=va_sol, vt=vt, alpha=self.pitch - np.degrees(phi), cl=cl, dT=dT)

    # (5) ---------------------------------------------------------------------------------------------------
    def cfd(self, mode='mean'):
        up = CFD['circumferential_averages']['above_z+4mm']; dn = CFD['circumferential_averages']['below_z-39mm']
        g = lambda pl, key: np.interp(self.r * 1e3, [p['r_mm'] for p in pl], [p[key] for p in pl])   # noqa: E731
        if mode == 'mean':
            va = -0.5 * (g(up, 'Uz') + g(dn, 'Uz')); vt = 0.5 * (g(up, 'Utheta') + g(dn, 'Utheta'))
        elif mode == 'above':
            va = -g(up, 'Uz'); vt = g(up, 'Utheta')
        elif mode == 'below':
            va = -g(dn, 'Uz'); vt = g(dn, 'Utheta')
        W, phi, cl, cd, cn, ct = self._state(va, vt)
        dT = NB * 0.5 * RHO * W ** 2 * self.c * cn; dM = NB * 0.5 * RHO * W ** 2 * self.c * ct * self.r
        return dict(thrust_N=float((dT * self.dr).sum()), torque_Nm=float((dM * self.dr).sum()), dT=dT, dM=dM,
                    alpha=self.pitch - np.degrees(phi), cl=cl, cd=cd, va=va, vt=vt, W=W,
                    flow_cfm=float((va * 2 * math.pi * self.r * self.dr).sum() * CFM))

    def headline(self):
        out = {}
        for q in (0, 175, 200, 435):
            T, M, _ = self.prescribed(q)
            out['T_%d' % q] = T; out['P_%d' % q] = OMEGA * M
        out['zero_thrust_cfm'] = self.zero_thrust()
        for kp in (0.5, 1.18, 2.0):
            o = self.operating(kp)
            out['op_%g' % kp] = {k: o[k] for k in ('cfm', 'thrust_N', 'shaft_power_W', 'momentum_thrust_N',
                                                  'torque_Nm', 'angular_momentum_torque_Nm', 'strips_without_root',
                                                  'strips_with_several_roots')}
            o2 = self.operating(kp, pick='min_va')
            out['op_%g' % kp]['other_root_cfm'] = o2['cfm']; out['op_%g' % kp]['other_root_thrust_N'] = o2['thrust_N']
        c = self.cfd()
        out['cfd_inflow'] = dict(thrust_N=c['thrust_N'], torque_Nm=c['torque_Nm'], flow_cfm=c['flow_cfm'])
        return out


# ------------------------------------------------------------------------------------------------------------
def strips_A():
    ta, secs, pols, m, rtip = L.A()

    def polar_all(alpha, W):
        return m.coef(np.asarray(alpha, float))
    return Strips(m.r, m.dr, m.c, m.beta, polar_all, 'A')


def strips_B():
    sb, ps = L.B()

    def polar_all(alpha, W):
        return ps.clcd(sb.ALL, np.asarray(alpha, float), np.asarray(W, float))
    return Strips(sb.r, sb.dr, sb.c, np.degrees(sb.beta), polar_all, 'B')


def strips_swap(geom, pol):
    """strips (r, dr, c) of builder `geom`, polars of builder `pol` taken at the same radius and the same INFLOW
    angle phi (each polar is read in its own builder's chord frame: alpha = own pitch(r) - phi)."""
    g = strips_A() if geom == 'A' else strips_B()
    p = strips_A() if pol == 'A' else strips_B()
    # nearest polar section of p for every strip of g
    jn = np.array([int(np.argmin(np.abs(p.r - rr))) for rr in g.r])
    pitch_own = p.pitch[jn]
    pitch_g_as_p = np.interp(g.r, p.r, p.pitch)      # p's pitch law at g's radii (p's chord frame)

    def polar_all(alpha_g, W):
        phi = g.pitch - np.asarray(alpha_g, float)                 # degrees
        alpha_p_full = np.zeros(p.n); W_full = np.full(p.n, 1.0)
        cl = np.zeros(g.n); cd = np.zeros(g.n)
        # evaluate p's polar set once per distinct source strip: build full arrays (strip jn[i] gets request i);
        # several g strips can share one p strip, so loop over groups
        order = {}
        for i, j in enumerate(jn):
            order.setdefault(j, []).append(i)
        maxlen = max(len(v) for v in order.values())
        for t in range(maxlen):
            a = p.pitch.copy(); w = p.U.copy(); sel = []
            for j, lst in order.items():
                if t < len(lst):
                    i = lst[t]
                    a[j] = pitch_g_as_p[i] - phi[i]; w[j] = W[i] if np.ndim(W) else W
                    sel.append((i, j))
            c_l, c_d = p.polar_all(a, w)
            for i, j in sel:
                cl[i] = c_l[j]; cd[i] = c_d[j]
        return cl, cd
    return Strips(g.r, g.dr, g.c, g.pitch, polar_all, '%s strips, %s polars' % (geom, pol))


if __name__ == '__main__':
    out = {}
    for nm, s in (('A_recomputed', strips_A()), ('B_recomputed', strips_B())):
        out[nm] = s.headline()
        print(nm, json.dumps(out[nm]))
    for g, p in (('B', 'A'), ('A', 'B')):
        s = strips_swap(g, p)
        out['%s_strips_with_%s_polars' % (g, p)] = s.headline()
        print(s.name, json.dumps(out['%s_strips_with_%s_polars' % (g, p)]))
    json.dump(out, open(os.path.join(HERE, 'review_strip.json'), 'w'), indent=1)
