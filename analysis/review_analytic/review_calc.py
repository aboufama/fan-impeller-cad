#!/usr/bin/env python3
"""Reviewer's INDEPENDENT strip calculation of the free-delivery flow (analysis/review_analytic/).

Written from scratch from analysis/sections.json; nothing is imported from analysis/bemt or analysis/cascade.
Run:  python3 analysis/review_analytic/review_calc.py      (about 20 s, one thread) -> review_calc.json

Frame (re-derived, see report.md section 2): u = r*theta, +u counter-clockwise seen from +Z.  The chord of every
section rises from the clockwise (low-z) edge to the counter-clockwise (high-z) edge at the pitch beta, i.e. the
blade surface is a right-handed helicoid.  A right-handed screw turned counter-clockwise (seen from +Z) advances
toward +Z, so CCW: rotor thrust +Z, air toward -Z, high edge leads; CW: thrust -Z, air +Z, low (hooked) edge leads.

Model
-----
1. Inviscid section: periodic lumped-vortex cascade in the physical (u, z) plane (cot kernel, 1/4-3/4 rule).
   With the VECTOR-MEAN relative velocity W as onset, the circulation is linear in W, so
   C_L = a sin(alpha - a0), alpha = beta - phi (phi = angle of W above the plane of rotation).
2. Viscous section (deliberately simple, different from both estimates):
   C_L = smoothmin(ka * a * sin(alpha - kc*a0), C_Lmax);  C_D = C_D0(Re, camber) + ks * ka*a*sin^2(alpha - kc*a_ideal)
   (ks = share of the leading-edge suction that is lost), and at least the drag of a force normal to the chord
   once the lift is capped.
3. Strip momentum / energy (per annulus, unknown phi):
      swirl :  0.5 sigma W^2 C_t = 2 Fm v_b v_t
      axial :  0.5 sigma W^2 C_n = Fa * ( v_b^2 / (2 sigma_d^2) ) - Fs * S
   v_b = W sin(phi) axial velocity at the blade, v_t = U - W cos(phi) = half the swirl behind the rotor,
   sigma_d = far-jet area / stream-tube area at the rotor (K_tot = 1/sigma_d^2), S = swirl pressure terms.
   Tip-factor variants: 'glauert' (Fm = Fa = Fs = F, as estimate A), 'devries' (Fm = 1, Fa = F^2, Fs = 1: what
   estimate B does), 'none'.   Q = sum F v_b dA in all variants.
   Swirl variants: 'none' (S = 0), 'sre' (S = I, simple radial equilibrium at the rotor exit, as estimate B),
   'full' (S = I/sigma_d - 0.5 v_th^2 (1/sigma_d - 1), general momentum theory, as estimate A's option).
4. Closure: sigma_d is NOT chosen by taste but from the axial momentum balance of the whole flow,
      jet momentum (incl. pressure deficit) = blade thrust + suction on the upstream wall face,
   F_wall = c_w * rho * Q^2 (c_w from potential flow: point sink ... sharp-edged orifice).  With the 'full'
   swirl terms the swirl contributions cancel in this balance, which leaves
      1/sigma_d - 1/(2 sigma_d^2) = f_eff,   f_eff = c_w Q^2 / sum(F v_b^2 dA).
"""
import json
import math
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
SECTIONS = os.path.join(os.path.dirname(HERE), "sections.json")
RHO, NU, RPM = 1.20, 1.5e-5, 1250.0
CFM = 2118.88
R_RING = 0.1143
DEG = math.pi / 180


# --------------------------------------------------------------------------------------------- geometry
class Geo:
    def __init__(self, camber_scale=1.0, dpitch_deg=0.0, n=36):
        d = json.load(open(SECTIONS))
        S = d["sections"]
        assert all(s["low_edge_is"] == "cw" for s in S)
        self.B = d["n_blades"]
        self.r_hub, self.r_tip = d["r_hub_wall"] * 1e-3, d["r_tip"] * 1e-3
        rs = np.array([s["r"] for s in S]) * 1e-3
        self.rs = rs
        self.xc = np.array(S[0]["camber_x_c"])
        fc = PchipInterpolator(rs, [s["chord"] * 1e-3 for s in S])
        fp = PchipInterpolator(rs, [s["pitch_deg"] for s in S])
        fy = PchipInterpolator(rs, np.array([s["camber_y_c"] for s in S]), axis=0)
        e = np.linspace(self.r_hub, self.r_tip, n + 1)
        self.r, self.dr = 0.5 * (e[1:] + e[:-1]), np.diff(e)
        self.dA = math.pi * (e[1:] ** 2 - e[:-1] ** 2)
        rc = np.clip(self.r, rs[0], rs[-1])
        self.c = fc(rc) * np.where(self.r > rs[-1], np.clip((self.r_tip - self.r) / (self.r_tip - rs[-1]), 0, 1) ** 0.6, 1.0)
        self.beta = (fp(rc) + dpitch_deg) * DEG
        self.y = fy(rc) * camber_scale
        self.A_ann = math.pi * (self.r_tip ** 2 - self.r_hub ** 2)


# --------------------------------------------------------------------------------------------- inviscid cascade
def cascade(xc, yc, chord, beta, s, direction, n=100):
    """Lumped-vortex cascade in the physical plane.  Returns (a, a0, a_ideal): lift slope per rad on the mean
    velocity, zero-lift angle and shock-free (zero leading-edge load) angle, both as chord angles of attack.
    s = None: isolated section."""
    cs = CubicSpline(xc, yc)
    t = 0.5 * (1 - np.cos(np.linspace(0, math.pi, n + 1)))            # 0..1 from the leading edge
    x = (1.0 - t) if direction == "CCW" else t                       # CCW: high edge (x_c = 1) leads
    e_t = np.array([math.cos(beta), math.sin(beta)])
    e_n = np.array([-math.sin(beta), math.cos(beta)])                # chord normal with a +Z component
    P = chord * (np.outer(x, e_t) + np.outer(cs(x), e_n))            # nodes, leading -> trailing edge
    zeta = P[:, 0] + 1j * P[:, 1]
    dz = np.diff(zeta)
    zv, zc = zeta[:-1] + 0.25 * dz, zeta[:-1] + 0.75 * dz
    nrm = np.column_stack([-dz.imag, dz.real]) / np.abs(dz)[:, None]
    D = zc[:, None] - zv[None, :]
    if s is None:
        w = -1j / (2 * math.pi * D)                                   # u - i v of a counter-clockwise unit vortex
    else:
        w = -1j / (2 * s) / np.tan(math.pi * D / s)
    A = w.real * nrm[:, 0:1] + (-w.imag) * nrm[:, 1:2]
    Gu = np.linalg.solve(A, -nrm[:, 0])                               # onset (1, 0)
    Gz = np.linalg.solve(A, -nrm[:, 1])                               # onset (0, 1)
    d = -1.0 if direction == "CCW" else 1.0                           # mean relative velocity = d * (U', v)
    # pumping circulation (counter-clockwise positive in both directions, see report):
    #   Gamma = d (U' Gu + v Gz) = 0.5 a W c sin(beta - phi - a0)
    gu, gz = d * Gu.sum(), d * Gz.sum()
    a = 2 * math.hypot(gu, gz) / chord
    phi0 = math.atan2(gu, -gz)                                        # zero-lift flow angle
    phi_i = math.atan2(d * Gu[0], -d * Gz[0])                         # leading-edge panel unloaded
    return a, beta - phi0, beta - phi_i


def cascade_selftest():
    out = {}
    x = np.linspace(0, 1, 41)
    a, a0, ai = cascade(x, 0 * x, 1.0, 30 * DEG, None, "CW")
    out["isolated flat plate a/2pi"] = a / (2 * math.pi)
    h = 0.05
    a, a0, ai = cascade(x, 4 * h * x * (1 - x), 1.0, 20 * DEG, None, "CCW")
    out["isolated 5 pct parabolic arc, CCW frame: a0 deg (thin-airfoil -2h = %.2f)" % (-2 * h / DEG)] = a0 / DEG
    a, a0, ai = cascade(x, 4 * h * x * (1 - x), 1.0, 20 * DEG, None, "CW")
    out["same arc run CW (bulge on the pressure side): a0 deg (expect +%.2f)" % (2 * h / DEG)] = a0 / DEG
    # Weinig limits: plates normal to the row (stagger 0, beta = 90 deg): K = (2 s / pi c) tanh(pi c / 2 s);
    #                plates along the row (beta = 0):                     K = (2 s / pi c) tan(pi c / 2 s)
    for sc in (1.0, 1.5, 2.5):
        a, _, _ = cascade(x, 0 * x, 1.0, 90 * DEG, sc, "CW")
        out["flat cascade normal to row s/c=%.1f: K (exact %.4f)" % (sc, 2 * sc / math.pi * math.tanh(math.pi / (2 * sc)))] = a / (2 * math.pi)
    for sc in (1.5, 2.5):
        a, _, _ = cascade(x, 0 * x, 1.0, 1e-9, sc, "CW")
        out["flat cascade along row s/c=%.1f: K (exact %.4f)" % (sc, 2 * sc / math.pi * math.tan(math.pi / (2 * sc)))] = a / (2 * math.pi)
    return out


# --------------------------------------------------------------------------------------------- viscous section
PAR0 = dict(
    ka=0.90,                 # lift-slope factor of thin plates at Re 2e4-5e4
    kc={"CCW": 0.65, "CW": 0.65},      # share of the inviscid zero-lift shift that survives (flap-like hook at low Re)
    clmax0=0.75, clmax_h=4.5, clmax_hi=1.30,   # CCW: cap = clmax0 + clmax_h * equivalent camber
    clmax_cw=0.55,           # CW: hooked edge leads, separated; between a separated flat plate and a clean one
    ks={"CCW": 0.5, "CW": 1.0},        # share of the leading-edge suction that is lost
    cd_f=0.018, cd_h=4.0,    # C_D0 = cd_f sqrt(1e5/Re) + cd_h * camber^2  (thin cambered plates, Re 4e4-6e4)
    cd_extra={"CCW": 0.0, "CW": 0.04},  # separation bubble behind the leading hook in CW
    cd_scale=1.0,
)


def smoothmin(x, m, p=6.0):
    x = np.maximum(x, 1e-9)
    return (x ** -p + m ** -p) ** (-1.0 / p)


def polar(alpha, sec, Re, P, direction):
    a = P["ka"] * sec["a"]
    kc = P["kc"][direction]
    a0, ai = kc * sec["a0"], kc * sec["ai"]
    lin = a * np.sin(alpha - a0)
    if direction == "CCW":
        clmax = min(max(P["clmax0"] + P["clmax_h"] * sec["h_eq"], 0.5), P["clmax_hi"])
    else:
        clmax = P["clmax_cw"]
    cl = np.where(lin >= 0, smoothmin(lin, clmax), -smoothmin(-lin, 0.6))
    cd0 = P["cd_f"] * np.sqrt(1e5 / np.maximum(Re, 3e3)) + P["cd_h"] * sec["h"] ** 2 + P["cd_extra"][direction]
    cd = cd0 + P["ks"][direction] * a * np.sin(alpha - ai) ** 2
    cd = np.maximum(cd, cd0 + np.abs(cl * np.tan(alpha)) * (np.abs(lin) > clmax))      # capped: force normal to chord
    return cl, cd * P["cd_scale"]


# --------------------------------------------------------------------------------------------- rotor
class Rotor:
    def __init__(self, direction, geo=None, par=None, rpm=RPM, casc=True):
        self.dir, self.geo = direction, geo or Geo()
        self.P = dict(PAR0, **(par or {}))
        self.omega = rpm * 2 * math.pi / 60
        g = self.geo
        self.sec = []
        for i in range(len(g.r)):
            s = 2 * math.pi * g.r[i] / g.B
            a, a0, ai = cascade(g.xc, g.y[i], g.c[i], g.beta[i], s if casc else None, direction)
            ysign = g.y[i] if direction == "CCW" else -g.y[i]         # camber toward the suction side
            self.sec.append(dict(a=a, a0=a0, ai=ai, h=float(np.max(np.abs(g.y[i]))), h_eq=0.5 * math.tan(-a0),
                                 hs=float(ysign[np.argmax(np.abs(ysign))])))

    def _eval(self, i, phi, sd, tip, swirl, I_out):
        g, P = self.geo, self.P
        r, c, beta = g.r[i], g.c[i], g.beta[i]
        U, sigma = self.omega * r, g.B * c / (2 * math.pi * r)
        sp, cp = np.sin(phi), np.cos(phi)
        if tip == "none":
            F = np.ones_like(phi)
        else:
            F = (2 / math.pi) * np.arccos(np.exp(-np.minimum(0.5 * g.B * (g.r_tip - r) / (r * sp), 40.0)))
            F = np.maximum(F, 1e-4)
        Fm, Fa, Fs = (F, F, F) if tip == "glauert" else ((1.0, F * F, 1.0) if tip == "devries" else (1.0, 1.0, 1.0))
        W = U * cp
        for _ in range(4):
            cl, cd = polar(beta - phi, self.sec[i], W * c / NU, P, self.dir)
            cn, ct = cl * cp - cd * sp, cl * sp + cd * cp
            den = 0.5 * sigma * ct + 2 * Fm * sp * cp
            W = np.where(den > 1e-6, 2 * Fm * U * sp / np.where(den > 1e-6, den, 1.0), np.nan)
        vb, vt = W * sp, U - W * cp
        vth = 2 * vt
        if swirl == "none":
            S = 0.0 * vb
        elif swirl == "sre":
            S = I_out + 0.0 * vb
        else:
            S = I_out / sd - 0.5 * vth ** 2 * (1 / sd - 1)
        R = 0.5 * sigma * W ** 2 * cn - (Fa * vb ** 2 / (2 * sd ** 2) - Fs * S)
        return R, dict(phi=phi, F=F, W=W, vb=vb, vth=vth, cl=cl, cd=cd, cn=cn, ct=ct, S=S, alpha=beta - phi)

    def run(self, sd=0.5, tip="glauert", swirl="full", wI="F"):
        """sd: sigma_d.  Returns a dict of integrated quantities and radial arrays."""
        g = self.geo
        n = len(g.r)
        phis = np.arange(0.3, 85.0, 0.25) * DEG
        rows, I_out, idle, multi = [None] * n, 0.0, 0, 0
        for i in reversed(range(n)):
            R, _ = self._eval(i, phis, sd, tip, swirl, I_out)
            ok = np.isfinite(R)
            idx = [k for k in range(len(phis) - 1) if ok[k] and ok[k + 1] and R[k] > 0 >= R[k + 1]]
            if not idx:
                idle += 1
                rows[i] = dict(phi=np.nan, F=0.0, W=self.omega * g.r[i], vb=0.0, vth=0.0, cl=0.0, cd=0.0, cn=0.0, ct=0.0,
                               S=0.0, alpha=np.nan)
                continue
            multi += len(idx) > 1
            k = idx[-1]
            f = lambda p: float(self._eval(i, np.array([p]), sd, tip, swirl, I_out)[0][0])
            ph = brentq(f, phis[k], phis[k + 1], xtol=1e-8)
            _, s = self._eval(i, np.array([ph]), sd, tip, swirl, I_out)
            rows[i] = {k_: float(np.atleast_1d(v)[0]) for k_, v in s.items()}
            w = rows[i]["F"] if wI == "F" else 1.0
            I_out += w * rows[i]["vth"] ** 2 / g.r[i] * g.dr[i]
        a = {k: np.array([row[k] for row in rows]) for k in rows[0]}
        q = 0.5 * RHO * a["W"] ** 2 * g.c * g.B
        T = float(np.sum(q * a["cn"] * g.dr))
        M = float(np.sum(q * a["ct"] * g.r * g.dr))
        Q = float(np.sum(a["F"] * a["vb"] * g.dA))
        mom2 = float(np.sum(a["F"] * a["vb"] ** 2 * g.dA))            # sum F v_b^2 dA
        return dict(Q=Q, cfm=Q * CFM, T=T, P=self.omega * M, idle=idle, multi=multi, mom2=mom2,
                    beta_m=mom2 * g.A_ann / Q ** 2 if Q > 0 else float("nan"),
                    J_axial=RHO * mom2 / sd, radial=a)

    def run_consistent(self, c_w, tip="glauert", swirl="full"):
        """sigma_d from the axial momentum balance with the wall suction F_wall = c_w rho Q^2."""
        sd = 0.5 if c_w <= 0 else 0.56
        for _ in range(25):
            r = self.run(sd, tip, swirl)
            if r["Q"] <= 0 or r["idle"] > 0.2 * len(self.geo.r):
                break
            f = c_w * r["Q"] ** 2 / r["mom2"]
            new = 0.5 if f < 1e-9 else (1 - math.sqrt(max(1 - 2 * f, 0.0))) / (2 * f)
            if abs(new - sd) < 1e-5:
                sd = new
                break
            sd = new
        r = self.run(sd, tip, swirl)
        r["sigma_d"], r["K_tot"], r["F_wall"] = sd, 1 / sd ** 2, c_w * RHO * r["Q"] ** 2
        r["f_eff"] = c_w * r["Q"] ** 2 / r["mom2"] if r["mom2"] > 0 else float("nan")
        return r


# --------------------------------------------------------------------------------------------- wall suction
def wall_suction_cw(r_in, r_out, r_wall, n=400):
    """c_w = F_wall / (rho Q^2) for a uniform sink over the annulus r_in..r_out in the plane of a wall that starts
    at r_wall (potential flow into the half-space; F_wall = integral of 0.5 rho u_r^2 over the wall face)."""
    # radial velocity on the plane at radius R from a unit-flux ring sink of radius a (half-space): elliptic integrals
    from scipy.special import ellipk, ellipe
    aa = np.linspace(r_in, r_out, 60)
    aa = 0.5 * (aa[1:] + aa[:-1])
    wa = aa / aa.sum()                                               # flux share of each ring (uniform normal velocity)
    R = np.concatenate([np.linspace(r_wall, 0.4, n), np.linspace(0.4, 4.0, 200)[1:]])
    ur = np.zeros_like(R)
    for a_, w_ in zip(aa, wa):
        # ring of total flux w_ into the half-space = ring source of strength 2 w_ in full space
        k2 = 4 * a_ * R / (a_ + R) ** 2
        K, E = ellipk(k2), ellipe(k2)
        # radial velocity of a full-space ring source of unit strength: (1/(4 pi^2)) * ... closed form
        ur += 2 * w_ * (1 / (4 * math.pi ** 2)) * (2 / (R * (a_ + R))) * (K + (R ** 2 - a_ ** 2) / (R - a_) ** 2 * E) * 0.5
    y = 0.5 * ur ** 2 * 2 * math.pi * R
    F = float(np.sum(0.5 * (y[1:] + y[:-1]) * np.diff(R))) + 1 / (8 * math.pi * R[-1] ** 2)
    return F


# --------------------------------------------------------------------------------------------- main
def summary(r):
    return dict(Q=r["Q"], cfm=r["cfm"], T=r["T"], P=r["P"], idle=r["idle"], multi=r["multi"], beta_m=r["beta_m"],
                **{k: r[k] for k in ("sigma_d", "K_tot", "F_wall", "f_eff") if k in r})


def main():
    out = {"selftest": cascade_selftest()}
    for k, v in out["selftest"].items():
        print("  %-80s %.4f" % (k, v))
    geo = Geo()
    A_open = math.pi * R_RING ** 2
    cw = dict(point_sink=1 / (8 * math.pi * R_RING ** 2),
              uniform_sink_over_blades=wall_suction_cw(geo.r_hub, geo.r_tip, R_RING),
              sharp_orifice_filled=0.2978 / A_open)
    out["c_w"] = cw
    print("c_w (1/m2):", {k: round(v, 2) for k, v in cw.items()}, " f on bladed annulus:", {k: round(v * geo.A_ann, 3) for k, v in cw.items()})
    rot = {d: Rotor(d, geo) for d in ("CCW", "CW")}

    # sections and no-load flows (sign check against the geometry audit: 430 / 254 CFM)
    out["sections"] = {}
    for d in ("CCW", "CW"):
        a0 = np.array([s["a0"] for s in rot[d].sec])
        v0 = rot[d].omega * geo.r * np.tan(np.clip(geo.beta - a0, 0, 80 * DEG))
        out["sections"][d] = dict(r_mm=(geo.r * 1e3).tolist(), chord_mm=(geo.c * 1e3).tolist(), pitch_deg=(geo.beta / DEG).tolist(),
                                  a_over_2pi=[s["a"] / (2 * math.pi) for s in rot[d].sec], a0_deg=(a0 / DEG).tolist(),
                                  ai_deg=[s["ai"] / DEG for s in rot[d].sec], noload_cfm=float(np.sum(v0 * geo.dA)) * CFM)
        print("no-load flow %s (inviscid cascade zero lift): %.0f CFM" % (d, out["sections"][d]["noload_cfm"]))
    out["noload_flat_cfm"] = float(np.sum(rot["CCW"].omega * geo.r * np.tan(geo.beta) * geo.dA)) * CFM

    # ---- closure scan with identical blade model: both closures asked for, and everything between
    out["scan"] = {}
    print("\nclosure scan (own blade model): sigma_d, K_tot, CFM for tip/swirl variants")
    for d in ("CCW", "CW"):
        for sd in (1.0, 0.816, 0.65, 0.611, 0.577, 0.55, 0.5):
            row = {}
            for tip in ("glauert", "devries", "none"):
                for sw in ("none", "sre", "full"):
                    r = rot[d].run(sd, tip, sw)
                    row["%s/%s" % (tip, sw)] = summary(r)
            out["scan"]["%s_%.3f" % (d, sd)] = row
            print("%-3s sd=%.3f K=%.2f | glauert none/sre/full %5.0f %5.0f %5.0f%s | devries %5.0f %5.0f %5.0f | F=1 %5.0f %5.0f %5.0f" % (
                d, sd, 1 / sd ** 2, row["glauert/none"]["cfm"], row["glauert/sre"]["cfm"], row["glauert/full"]["cfm"],
                "*" if row["glauert/full"]["idle"] else " ",
                row["devries/none"]["cfm"], row["devries/sre"]["cfm"], row["devries/full"]["cfm"],
                row["none/none"]["cfm"], row["none/sre"]["cfm"], row["none/full"]["cfm"]))

    # ---- momentum-consistent closure
    out["consistent"] = {}
    print("\nmomentum-consistent closure (sigma_d from wall suction), glauert tip factor")
    for d in ("CCW", "CW"):
        for name, c in [("open (no wall)", 0.0)] + list(cw.items()):
            for sw in ("full", "sre", "none"):
                r = rot[d].run_consistent(c, "glauert", sw)
                out["consistent"]["%s|%s|%s" % (d, name, sw)] = summary(r)
                print("%-3s %-26s swirl=%-4s sigma_d=%.3f K=%.2f f_eff=%.3f  Q=%.4f = %5.0f CFM  T=%.3f N  Fwall=%.3f N  P=%.2f W idle=%d beta_m=%.2f" % (
                    d, name, sw, r["sigma_d"], r["K_tot"], r["f_eff"], r["Q"], r["cfm"], r["T"], r["F_wall"], r["P"], r["idle"], r["beta_m"]))

    # ---- radial detail of the reviewer's reference runs
    out["radial"] = {}
    for d in ("CCW", "CW"):
        for name, sd, sw in (("ring_K3", 0.577, "full" if d == "CCW" else "sre"), ("duct_K1", 1.0, "full"), ("open_K4", 0.5, "full" if d == "CCW" else "sre")):
            r = rot[d].run(sd, "glauert", sw)
            a = r["radial"]
            out["radial"]["%s_%s" % (d, name)] = dict(summary(r), swirl=sw, r_mm=(geo.r * 1e3).tolist(), **{k: np.round(v, 4).tolist() for k, v in a.items()})
            print("\n%s %s (sigma_d %.3f, swirl %s): %.0f CFM, T %.3f N, P %.2f W" % (d, name, sd, sw, r["cfm"], r["T"], r["P"]))
            print("   r    alpha  a-ai   cl    cd     F    v_b   v_mean  swirl")
            for i in range(0, len(geo.r), 3):
                kc = rot[d].P["kc"][d]
                print(" %5.1f %6.1f %5.1f %5.2f %6.3f %5.2f %5.2f %6.2f %6.2f" % (geo.r[i] * 1e3, a["alpha"][i] / DEG, (a["alpha"][i] - kc * rot[d].sec[i]["ai"]) / DEG,
                                                                         a["cl"][i], a["cd"][i], a["F"][i], a["vb"][i], a["F"][i] * a["vb"][i], a["vth"][i]))

    # ---- sensitivities of the reviewer's model at fixed closure (ring K_tot 3, glauert; swirl full for CCW, sre for CW)
    out["sens"] = {}
    var = [("base", {}, {}, 1.0),
           ("kc 0.50", dict(kc={"CCW": 0.50, "CW": 0.50}), {}, 1.0), ("kc 0.80", dict(kc={"CCW": 0.80, "CW": 0.80}), {}, 1.0),
           ("ka 0.80", dict(ka=0.80), {}, 1.0), ("ka 1.00", dict(ka=1.00), {}, 1.0),
           ("clmax -0.2", dict(clmax0=0.55, clmax_hi=1.1, clmax_cw=0.35), {}, 1.0), ("clmax +0.2", dict(clmax0=0.95, clmax_hi=1.5, clmax_cw=0.75), {}, 1.0),
           ("drag x0.5", dict(cd_scale=0.5), {}, 1.0), ("drag x2", dict(cd_scale=2.0), {}, 1.0),
           ("camber -15 %", {}, dict(camber_scale=0.85), 1.0), ("camber +15 %", {}, dict(camber_scale=1.15), 1.0),
           ("pitch -1 deg", {}, dict(dpitch_deg=-1.0), 1.0), ("pitch +1 deg", {}, dict(dpitch_deg=1.0), 1.0),
           ("rpm -5 %", {}, {}, 0.95), ("rpm +5 %", {}, {}, 1.05)]
    print("\nsensitivities (ring, K_tot 3, glauert), CFM and % of base")
    for d in ("CCW", "CW"):
        sw = "full" if d == "CCW" else "sre"
        base = None
        for lab, par, gk, rf in var:
            ro = Rotor(d, Geo(**gk) if gk else geo, par, RPM * rf)
            r = ro.run(0.577, "glauert", sw)
            base = base or r["cfm"]
            out["sens"]["%s|%s" % (d, lab)] = dict(summary(r), pct=100 * (r["cfm"] / base - 1))
            print("  %-3s %-14s %6.1f CFM  %+5.1f %%   T %.3f  P %.2f idle %d" % (d, lab, r["cfm"], 100 * (r["cfm"] / base - 1), r["T"], r["P"], r["idle"]))
    r = Rotor("CCW", geo, casc=False).run(0.577, "glauert", "full")
    print("  CCW no cascade interference: %.1f CFM" % r["cfm"])
    out["sens"]["CCW|isolated sections"] = summary(r)
    for nn in (18, 72):
        r = Rotor("CCW", Geo(n=nn)).run(0.577, "glauert", "full")
        print("  CCW %d strips: %.1f CFM" % (nn, r["cfm"]))
        out["sens"]["CCW|%d strips" % nn] = summary(r)

    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items() if k != "radial"}
        if isinstance(o, (np.floating, np.integer)):
            return float(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, list):
            return [clean(v) for v in o]
        if isinstance(o, float) and not math.isfinite(o):
            return None
        return o
    json.dump(clean(out), open(os.path.join(HERE, "review_calc.json"), "w"), indent=1)
    print("\nwritten review_calc.json")


if __name__ == "__main__":
    main()
