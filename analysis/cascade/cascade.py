#!/usr/bin/env python3
"""Cascade-theory estimate of the free-delivery flow of the 6-blade impeller (analytical estimate B).

Route (deliberately not isolated-airfoil BEMT):
  1. unroll the blade row at each radius into a 2-D infinite cascade of thin cambered lines
     (camber line and pitch from analysis/sections.json, spacing 2 pi r / 6);
  2. solve the inviscid cascade flow with a periodic lumped-vortex method (cot kernel, 1/4 - 3/4 rule,
     Kutta condition implicit in the rule) -> outlet flow angle, circulation, leading-edge suction;
  3. blade forces = inviscid circulation (reduced by a viscous factor, camber reduced by a viscous
     decambering factor) + lost leading-edge suction + profile drag from Lieblein's diffusion-factor
     correlation with a low-Reynolds factor;
  4. momentum theorem for the cascade -> exit swirl (Euler work) and static pressure rise of the strip;
  5. energy balance of the strip at free delivery:
        rotor static pressure rise = K_tot * 0.5 rho v^2 (+ back pressure for the fan curve)
     with K_tot = 1 / Cc^2 + K_inlet (Cc = final jet area / annulus area); a Prandtl factor F for the
     free blade tip (blades see v / F).
Units inside: SI.
Run:  python3 analysis/cascade/cascade.py                  everything -> results.json and fig_*.png (1-2 min, one thread)
      python3 analysis/cascade/cascade.py --validate-only  solver checks only
      python3 analysis/cascade/cascade.py --figures-only   redraw the figures from results.json
      python3 analysis/cascade/cascade.py --no-figures     skip the figures
"""
import json
import math
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

# ----------------------------------------------------------------------------- common definitions
RHO = 1.20
NU = 1.5e-5
RPM0 = 1250.0
CFM = 2118.88
NB = 6
R_HUB = 0.03999          # hub radius at mid-height of the blade roots (geometry audit)
R_TIP = 0.10540
R_RING = 0.1143          # 228.6 mm opening
A_BLADED = math.pi * (R_TIP ** 2 - R_HUB ** 2)
A_OPEN = math.pi * (R_RING ** 2 - R_HUB ** 2)      # opening minus hub
A_GAP = math.pi * (R_RING ** 2 - R_TIP ** 2)


# ============================================================================= 1. cascade solver
class Cascade:
    """Inviscid flow through an infinite row of identical thin cambered blades (lumped vortices).

    Plane (u, z): u along the cascade front (blade spacing s), z across it (the fan axis).
    pts: (n+1, 2) nodes of the camber line ordered from the LEADING edge to the TRAILING edge.
    d = +1 if the through-flow goes toward +z (inlet at z = -inf), -1 if toward -z (inlet at z = +inf).

    A row of vortices of circulation G (counter-clockwise positive), spacing s along u, induces
        w = w_u - i w_z = -i G / (2 s) * cot(pi (zeta - zeta0) / s),      zeta = u + i z,
    which tends to w_u = -G/(2s) at z -> +inf and +G/(2s) at z -> -inf.  So with the total circulation G:
        W_u(out) = W_u(in) - d G / s ,      mean velocity W_mu = W_u(in) - d G / (2 s).
    Everything is linear in the inlet velocity (W1u, Wz), so the solution is stored for the two unit inlets.
    """

    def __init__(self, pts, s, d):
        pts = np.asarray(pts, float)
        self.s, self.d = float(s), int(d)
        a, b = pts[:-1], pts[1:]
        dl = b - a
        self.len = np.hypot(dl[:, 0], dl[:, 1])
        self.t = dl / self.len[:, None]                       # tangent, pointing from LE to TE
        self.n = np.column_stack([-self.t[:, 1], self.t[:, 0]])
        self.xv = a + 0.25 * dl                               # bound vortices
        self.xc = a + 0.75 * dl                               # collocation points
        zv = self.xv[:, 0] + 1j * self.xv[:, 1]
        zc = self.xc[:, 0] + 1j * self.xc[:, 1]
        k = -1j / (2 * s) / np.tan(math.pi * (zc[:, None] - zv[None, :]) / s)   # w at colloc i from vortex j
        self.Au, self.Az = k.real, -k.imag
        A = self.Au * self.n[:, 0:1] + self.Az * self.n[:, 1:2]
        # normal velocity of the mean flow: W_mu = W1u - d sum(G)/(2s)
        M = A - self.d * self.n[:, 0:1] / (2 * s)
        rhs = -np.column_stack([self.n[:, 0], self.n[:, 1]])  # unit W1u, unit Wz
        self.G = np.linalg.solve(M, rhs)                      # (n, 2): circulation per unit W1u, per unit Wz
        self.gu, self.gz = self.G.sum(0)
        # W2u = a * W1u + b * Wz
        self.a = 1.0 - self.d * self.gu / s
        self.b = -self.d * self.gz / s
        # velocities at the vortex points (for the pressure force / leading-edge suction)
        dz = zv[:, None] - zv[None, :]
        np.fill_diagonal(dz, 1.0)
        kv = -1j / (2 * s) / np.tan(math.pi * dz / s)
        np.fill_diagonal(kv, 0.0)                             # own images cancel at the vortex itself
        self.Bu, self.Bz = kv.real, -kv.imag

    def solve(self, W1u, Wz):
        """Inviscid solution for the inlet relative velocity (W1u, Wz).  Forces per unit span divided by rho."""
        g = self.G[:, 0] * W1u + self.G[:, 1] * Wz
        Gt = g.sum()
        Wmu = W1u - self.d * Gt / (2 * self.s)
        W2u = W1u - self.d * Gt / self.s
        vu = Wmu + self.Bu @ g                                # local velocity at each bound vortex
        vz = Wz + self.Bz @ g
        fu, fz = g * vz, -g * vu                              # Kutta-Joukowski force on each vortex / rho
        F_tot = np.array([fu.sum(), fz.sum()])               # = Gt * (Wz, -Wmu)
        ft = fu * self.t[:, 0] + fz * self.t[:, 1]            # part along the surface = edge suction
        S = np.array([(ft * self.t[:, 0]).sum(), (ft * self.t[:, 1]).sum()])
        return {"G": Gt, "Wmu": Wmu, "W2u": W2u, "F_tot": F_tot, "S": S, "F_press": F_tot - S}


def camber_nodes(xc, yc, chord, pitch_rad, direction, n=120):
    """Nodes of the unrolled camber line in (u, z), ordered from the leading to the trailing edge.

    sections.json: x_c runs from the LOW-z edge (clockwise end) to the HIGH-z edge (counter-clockwise end)
    along the chord; y_c is positive on the side of the chord normal that has a +Z component; pitch is the
    chord angle above the plane of rotation.  +u = counter-clockwise seen from +Z.
    CCW rotation: blade moves toward +u, the high edge leads.  CW rotation: the low edge leads."""
    cs = CubicSpline(xc, yc)
    xi = np.linspace(0.0, 1.0, n + 1)
    x = 1.0 - xi if direction == "CCW" else xi
    y = cs(x)
    t = np.array([math.cos(pitch_rad), math.sin(pitch_rad)])
    nn = np.array([-math.sin(pitch_rad), math.cos(pitch_rad)])
    return chord * (np.outer(x, t) + np.outer(y, nn))


# ============================================================================= 2. validation
def weinig_flat_plate(c_over_s, theta_p, w_in_u, w_z, d):
    """Exact potential flow through a cascade of flat plates (conformal map of the plate row onto the unit
    circle, Weinig's method), evaluated numerically.  Plates at angle theta_p to the cascade front, spacing 1.
    Returns W_u at the outlet.  Mapping (period 1 along the real axis, t = -R <-> z = +i inf, t = +R <-> -i inf):
        z(t) = 1/(2 pi i) [ ln(R + t) - ln(R - t) - e^{2 i theta_p} ln((t + 1/R)/(t - 1/R)) ]."""
    ph = np.linspace(0, 2 * math.pi, 40001)
    tt = np.exp(1j * ph)
    e2 = np.exp(2j * theta_p)

    def zmap(t, R):
        return (np.log(R + t) - np.log(R - t) - e2 * np.log((t + 1 / R) / (t - 1 / R))) / (2j * math.pi)

    def chord(R):
        x = (zmap(tt, R) * np.exp(-1j * theta_p)).real
        return x.max() - x.min()

    R = brentq(lambda R: chord(R) - c_over_s, 1.0 + 1e-9, 1e4, xtol=1e-14)
    zz = zmap(tt, R)
    x = (zz * np.exp(-1j * theta_p)).real
    i_hi, i_lo = int(np.argmax(x)), int(np.argmin(x))        # plate ends: x max is the high-z end for 0<theta<pi
    i_te = i_hi if d > 0 else i_lo

    # refine the trailing-edge point: stationary point of x(phi)
    def dx(p):
        h = 1e-6
        f = lambda q: (zmap(np.exp(1j * q), R) * np.exp(-1j * theta_p)).real
        return (f(p + h) - f(p - h)) / (2 * h)
    p_te = brentq(dx, ph[i_te] - 1e-3, ph[i_te] + 1e-3, xtol=1e-14)
    t_te = np.exp(1j * p_te)

    def dF(w_top, w_bot):
        a1 = w_top / (2j * math.pi)
        a2 = -w_bot / (2j * math.pi)
        # circle theorem images at -1/R, +1/R; the ln t terms of the images and of the blade circulation
        # cancel exactly because a1 + a2 is purely imaginary (W_z is the same at both infinities)
        return a1 / (t_te + R) + a2 / (t_te - R) + np.conj(a1) / (t_te + 1 / R) + np.conj(a2) / (t_te - 1 / R)

    # unknown outlet W_u (real); w = W_u - i W_z
    def g(X):
        if d > 0:      # inlet at the bottom, outlet at the top
            return dF(X - 1j * w_z, w_in_u - 1j * w_z)
        return dF(w_in_u - 1j * w_z, X - 1j * w_z)
    g0, g1 = g(0.0), g(1.0) - g(0.0)
    X = -g0 / g1
    return X.real, abs(X.imag), R


def validate(verbose=True):
    out = {}
    # (1) isolated flat plate: lattice of spacing 1000 chords, CL = 2 pi sin(alpha); edge suction = pi sin^2
    rows = []
    for alpha_deg in (2.0, 5.0, 10.0):
        al = math.radians(alpha_deg)
        beta = math.radians(30.0)
        x = np.linspace(0, 1, 121)
        pts = np.outer(x, [math.cos(beta), math.sin(beta)])
        cas = Cascade(pts, 1000.0, +1)
        W = np.array([math.cos(beta - al), math.sin(beta - al)])
        r = cas.solve(W[0], W[1])
        cl = 2 * abs(r["G"])
        cs_ = 2 * np.hypot(*r["S"])
        rows.append({"alpha_deg": alpha_deg, "CL": cl, "CL_exact": 2 * math.pi * math.sin(al),
                     "edge_suction_coeff": cs_, "edge_suction_exact": 2 * math.pi * math.sin(al) ** 2,
                     "suction_direction_error_deg": math.degrees(abs(math.atan2(-r["S"][1], -r["S"][0]) - beta))})
    out["isolated_flat_plate"] = rows
    # (2) circular arc, isolated: CL(alpha = 0) = 4 pi h/c (thin-airfoil theory, small camber)
    h = 0.02
    x = np.linspace(0, 1, 121)
    y = 4 * h * x * (1 - x)
    pts = np.column_stack([x, y])
    cas = Cascade(pts, 1000.0, +1)
    r = cas.solve(1.0, 0.0)
    out["isolated_parabolic_arc_2pct"] = {"CL_alpha0": 2 * abs(r["G"]), "thin_airfoil": 4 * math.pi * h}
    # (3) flat-plate cascades against the exact conformal-map (Weinig) solution and the two closed forms
    rows = []
    for sigma in (0.4, 0.75, 1.0, 1.5):
        for beta_deg in (90.0, 60.0, 30.0, 15.0, 0.0):
            beta = math.radians(beta_deg)
            for inc_deg in (5.0,):
                # inlet flow direction: inc_deg below the plate direction (positive incidence for d=+1)
                phi1 = beta - math.radians(inc_deg)
                W1u, Wz = math.cos(phi1), math.sin(phi1)
                if beta_deg == 0.0:
                    W1u, Wz = math.cos(math.radians(inc_deg)), math.sin(math.radians(inc_deg))
                    # plate along the front, flow crossing at +5 deg: use d=+1 with plate at 0 deg
                if beta_deg == 0.0 and sigma >= 1.0:
                    continue                                                  # plates in line would touch
                x = np.linspace(0, 1, 121)
                pts = np.outer(x, [math.cos(beta), math.sin(beta)])           # chord 1
                s = 1.0 / sigma
                cas = Cascade(pts, s, +1)
                r = cas.solve(W1u, Wz)
                row = {"solidity": sigma, "plate_angle_to_front_deg": beta_deg, "W2u_lumped_vortex": r["W2u"]}
                # lattice coefficient K = Gamma / (pi c W_m sin alpha_m)
                Wm = math.hypot(r["Wmu"], Wz)
                al_m = beta - math.atan2(Wz, r["Wmu"])
                row["K_lumped_vortex"] = abs(r["G"]) / (math.pi * Wm * abs(math.sin(al_m)))
                if beta_deg > 0.0:
                    X, imag, R = weinig_flat_plate(sigma, beta, W1u, Wz, +1)
                    Gex = (W1u - X) * s
                    Wmu = 0.5 * (W1u + X)
                    Wm = math.hypot(Wmu, Wz)
                    al_m = beta - math.atan2(Wz, Wmu)
                    row["W2u_exact_map"] = X
                    row["K_exact_map"] = abs(Gex) / (math.pi * Wm * abs(math.sin(al_m)))
                    row["outlet_angle_error_deg"] = math.degrees(math.atan2(Wz, r["W2u"]) - math.atan2(Wz, X))
                if beta_deg == 90.0:
                    row["K_closed_form"] = (2 * s / math.pi) * math.tanh(math.pi / (2 * s))
                if beta_deg == 0.0 and sigma < 1.0:
                    row["K_closed_form"] = (2 * s / math.pi) * math.tan(math.pi / (2 * s))
                rows.append(row)
    out["flat_plate_cascade"] = rows
    # (4) panel-number convergence on a real section is done in main() once the geometry is loaded
    if verbose:
        print("validation: isolated flat plate")
        for r in out["isolated_flat_plate"]:
            print("  alpha %4.1f  CL %.5f (exact %.5f)  edge suction %.5f (exact %.5f)  dir err %.3f deg" % (
                r["alpha_deg"], r["CL"], r["CL_exact"], r["edge_suction_coeff"], r["edge_suction_exact"],
                r["suction_direction_error_deg"]))
        r = out["isolated_parabolic_arc_2pct"]
        print("  parabolic arc 2 %%: CL(0) %.4f, thin-airfoil %.4f" % (r["CL_alpha0"], r["thin_airfoil"]))
        print("validation: flat-plate cascade, lattice coefficient K (lumped vortex / exact map / closed form)")
        for r in out["flat_plate_cascade"]:
            print("  sigma %.2f plate angle %4.0f  K %.4f  %s  %s  %s" % (
                r["solidity"], r["plate_angle_to_front_deg"], r["K_lumped_vortex"],
                ("%.4f" % r["K_exact_map"]) if "K_exact_map" in r else "   -  ",
                ("%.4f" % r["K_closed_form"]) if "K_closed_form" in r else "   -  ",
                ("d(angle) %+.3f deg" % r["outlet_angle_error_deg"]) if "outlet_angle_error_deg" in r else ""))
    return out


# ============================================================================= 3. geometry -> strips
def load_sections():
    d = json.load(open(os.path.join(ROOT, "analysis", "sections.json")))
    S = d["sections"]
    assert d["n_blades"] == NB and all(x["low_edge_is"] == "cw" for x in S)
    return {"r": np.array([x["r"] for x in S]) * 1e-3, "chord": np.array([x["chord"] for x in S]) * 1e-3,
            "pitch": np.array([x["pitch_deg"] for x in S]), "xc": np.array(S[0]["camber_x_c"]),
            "yc": np.array([x["camber_y_c"] for x in S])}


class Geometry:
    """12 annular strips between hub and tip: 10 of 6.0 mm up to r = 100 mm and 2 of 2.7 mm in the tip region,
    where the chord collapses (41.5 mm at r = 100.2, 26.5 mm at 103.9, 0 at 105.4)."""

    def __init__(self, n_inner=10):
        g = self.g = load_sections()
        self.fc = PchipInterpolator(g["r"], g["chord"])
        self.fp = PchipInterpolator(g["r"], g["pitch"])
        self.fy = PchipInterpolator(g["r"], g["yc"], axis=0)
        self.edges = np.concatenate([np.linspace(R_HUB, 0.100, n_inner + 1), [0.1027, R_TIP]])
        self.r = 0.5 * (self.edges[:-1] + self.edges[1:])
        self.dr = np.diff(self.edges)
        self.area = math.pi * (self.edges[1:] ** 2 - self.edges[:-1] ** 2)
        # strip values: chord = mean over the strip, pitch and camber line at the strip mid radius
        self.chord = np.array([np.mean(self.chord_at(np.linspace(a, b, 11))) for a, b in zip(self.edges[:-1], self.edges[1:])])
        rc = np.clip(self.r, g["r"][0], g["r"][-1])
        self.pitch = self.fp(rc)
        self.yc = self.fy(rc)
        self.xc = g["xc"]

    def chord_at(self, r):
        g = self.g
        r = np.asarray(r, float)
        c = self.fc(np.clip(r, g["r"][0], g["r"][-1]))
        # beyond the last section (r = 103.88 mm) the outline closes at the tip radius; the exponent 0.65 reproduces
        # the 14.3 mm chord that the geometry audit cut from the STL at r = 104.8 mm
        k = np.clip((R_TIP - r) / (R_TIP - g["r"][-1]), 0.0, 1.0) ** 0.65
        return np.where(r > g["r"][-1], g["chord"][-1] * k, c)


# ============================================================================= 4. force model and strip closure
DEFAULT = {
    "rpm": RPM0,
    "k_v": 0.90,            # circulation actually reached / inviscid cascade circulation (lift-slope factor, Re ~ 5e4)
    "k_c": 0.75,            # viscous decambering: effective camber / geometric camber (thin bent plates at low Re)
    "k_le": 1.0,            # fraction of the inviscid leading-edge suction that is lost (thin plate: all of it)
    "cl_max": {"CCW": 1.1, "CW": 0.8},   # stall cap on the lift coefficient (mean-velocity based); CCW: cambered
                            # plate with the hook as a flap, CW: flat plate with the hook as a nose spoiler
    "drag_factor": 1.0,     # multiplier on the profile drag
    "re_ref": 2.0e5, "re_exp": 0.5, "re_fac_max": 4.0,   # low-Re factor on Lieblein's wake thickness
    "tip": "prandtl",       # "prandtl": free tip (blades see v / F); "none": F = 1
    "K_tot": 3.0,           # rotor static pressure rise = K_tot * 0.5 rho v^2 at free delivery (3.0: case ring, best)
    "camber_scale": 1.0,    # geometric camber uncertainty
    "pitch_offset_deg": 0.0,
    "swirl_equilibrium": True,    # exit jet in simple radial equilibrium (swirl lowers the static pressure inboard);
                                  # False = strips fully independent
    "n_panels": 120,
}


class Strip:
    pass


class Rotor:
    def __init__(self, direction, geo=None, **par):
        self.P = dict(DEFAULT)
        self.P.update(par)
        P = self.P
        self.direction = direction
        self.d = -1 if direction == "CCW" else +1            # through-flow direction along z
        self.omega = P["rpm"] * 2 * math.pi / 60.0
        geo = geo or Geometry()
        self.geo = geo
        self.strips = []
        for i in range(len(geo.r)):
            st = Strip()
            st.r, st.dr, st.area = geo.r[i], geo.dr[i], geo.area[i]
            st.chord = geo.chord[i]
            st.pitch = geo.pitch[i] + P["pitch_offset_deg"]
            st.s = 2 * math.pi * st.r / NB
            st.sigma = st.chord / st.s
            yc = geo.yc[i] * P["k_c"] * P["camber_scale"]
            pts = camber_nodes(geo.xc, yc, st.chord, math.radians(st.pitch), direction, P["n_panels"])
            cas = Cascade(pts, st.s, self.d)
            st.gu, st.gz, st.a, st.b = cas.gu, cas.gz, cas.a, cas.b
            S10, S01, S11 = cas.solve(1, 0)["S"], cas.solve(0, 1)["S"], cas.solve(1, 1)["S"]
            st.Suu, st.Szz, st.Suz = S10, S01, S11 - S10 - S01      # edge suction is a quadratic form of the inlet
            # metal angles to the plane of rotation at the leading and trailing edge (mean over the end 5 % of chord)
            cs = CubicSpline(geo.xc, yc)
            lo = st.pitch + math.degrees(math.atan(float(cs(0.05) - cs(0.0)) / 0.05))
            hi = st.pitch + math.degrees(math.atan(float(cs(1.0) - cs(0.95)) / 0.05))
            st.metal_le, st.metal_te = (hi, lo) if direction == "CCW" else (lo, hi)
            # zero-lift (no-load) flow angle of the inviscid cascade: gu*U + gz*v = 0
            st.phi0 = math.degrees(math.atan(-st.gu / st.gz))
            self.strips.append(st)

    # ---- blade forces of one strip for the blade-local axial velocity vb (array) -------------------------------
    def state(self, st, vb):
        P, d = self.P, self.d
        vb = np.atleast_1d(np.asarray(vb, float))
        U = self.omega * st.r
        W1u, Wz = d * U, d * vb
        W1 = np.hypot(W1u, Wz)
        Ginv = st.gu * W1u + st.gz * Wz
        Su = st.Suu[0] * W1u ** 2 + st.Suz[0] * W1u * Wz + st.Szz[0] * Wz ** 2
        Sz = st.Suu[1] * W1u ** 2 + st.Suz[1] * W1u * Wz + st.Szz[1] * Wz ** 2
        G = P["k_v"] * Ginv
        # stall cap: |C_L| = 2 |G| / (W_m c) <= cl_max, W_m being the mean of inlet and exit velocity.  Beyond it the
        # circulation and the edge suction are scaled together, so a flat plate keeps a purely normal force.
        clm = P["cl_max"][self.direction] if isinstance(P["cl_max"], dict) else P["cl_max"]
        Gl = G.copy()
        for _ in range(30):
            WmL = np.hypot(W1u - d * Gl / (2 * st.s), Wz)
            Gl = np.sign(G) * np.minimum(np.abs(G), 0.5 * clm * WmL * st.chord)
        fs = np.where(np.abs(G) > 1e-12, Gl / np.where(np.abs(G) > 1e-12, G, 1.0), 1.0)
        G, Su, Sz = Gl, Su * fs, Sz * fs
        Re = W1 * st.chord / NU
        fRe = np.clip((P["re_ref"] / Re) ** P["re_exp"], 1.0, P["re_fac_max"])
        # profile drag from the wake momentum thickness, D = rho W2^2 theta (Lieblein).  The diffusion factor is that
        # of the lift-induced turning alone: the edge-suction loss is a separate mechanism and must not feed back.
        W2uL = W1u - d * G / st.s
        W2L = np.hypot(W2uL, Wz)
        DF = 1 - W2L / W1 + np.abs(W2uL - W1u) / (2 * st.sigma * W1)
        DFc = np.clip(DF, 0.0, 1.0)
        theta = 0.0035 * (1 + 3.5 * DFc + 37 * DFc ** 4) * st.chord
        D = W2L ** 2 * theta * fRe * P["drag_factor"]
        # momentum theorem for one blade passage: tangential blade force fixes the exit swirl.  Lift is normal and
        # drag parallel to the mean relative velocity, which itself depends on the exit swirl -> short iteration.
        W2u = W2uL.copy()
        for _ in range(100):
            Wmu = 0.5 * (W1u + W2u)
            Wm = np.hypot(Wmu, Wz)
            Fu = G * Wz - P["k_le"] * Su + D * Wmu / Wm
            new = W1u - Fu / (vb * st.s)
            # exit swirl limited to 0 ... 1.3 U (only matters at near-zero flow, where the model is not valid anyway)
            new = d * np.clip(d * new, -0.3 * U, U)
            if np.max(np.abs(new - W2u)) < 1e-10:
                W2u = new
                break
            W2u = 0.5 * (W2u + new)
        Wmu = 0.5 * (W1u + W2u)
        Wm = np.hypot(Wmu, Wz)
        Fu = G * Wz - P["k_le"] * Su + D * Wmu / Wm
        Fz = -G * Wmu - P["k_le"] * Sz + D * Wz / Wm
        dps = -d * RHO * Fz / st.s                           # static pressure rise of the blade row (outlet - inlet)
        cu = (W2u - d * U) * (-d)                            # absolute exit swirl, positive in the direction of rotation
        dp0 = RHO * U * cu                                   # Euler work per unit volume
        loss = dp0 - dps - 0.5 * RHO * cu ** 2               # total-pressure loss in the blade row
        if P["tip"] == "prandtl":
            f = 0.5 * NB * (R_TIP - st.r) / (st.r * vb / Wm)
            F = (2 / math.pi) * np.arccos(np.exp(-np.minimum(f, 50.0)))
        else:
            F = np.ones_like(vb)
        phi1 = np.degrees(np.arctan2(vb, U))
        return {"vb": vb, "F": F, "v": F * vb, "stall_factor": fs, "swirl_clipped": (cu > 0.999 * 1.3 * U) * 1.0, "dps": dps, "cu": cu, "dp0": dp0, "loss": loss, "DF": DF, "Re": Re,
                "Fu": Fu * RHO, "Fz": Fz * RHO, "power_span": d * RHO * Fu * U * NB,     # W per metre of radius
                "phi1": phi1, "incidence_chord": st.pitch - phi1, "incidence_metal": st.metal_le - phi1,
                "CL": 2 * np.abs(G) / (Wm * st.chord), "CD_profile": 2 * D / (Wm ** 2 * st.chord),
                "CS_lost": 2 * P["k_le"] * np.hypot(Su, Sz) / (Wm ** 2 * st.chord),
                "phi2": np.degrees(np.arctan2(vb, np.abs(W2u)))}

    # ---- operating point of one strip --------------------------------------------------------------------------
    def solve_strip(self, st, dp_back=0.0, extra=0.0, K_tot=None):
        """Largest blade-local axial velocity at which
              rotor static pressure rise  =  dp_back + K_tot * 0.5 rho (F vb)^2 - extra .
        Returns None if the strip cannot hold dp_back at any forward flow (stalled / reversed)."""
        K = self.P["K_tot"] if K_tot is None else K_tot
        U_tip = self.omega * R_TIP

        def res(vb):
            s_ = self.state(st, vb)
            return s_["dps"] - dp_back + extra - K * 0.5 * RHO * s_["v"] ** 2

        grid = np.linspace(0.02, 1.2, 60) * U_tip
        r = res(grid)
        idx = np.where((r[:-1] > 0) & (r[1:] <= 0))[0]
        if len(idx) == 0:
            return None
        lo, hi = grid[idx[-1]], grid[idx[-1] + 1]
        for _ in range(3):                                     # nested refinement, vectorised
            g2 = np.linspace(lo, hi, 21)
            r2 = res(g2)
            j = np.where((r2[:-1] > 0) & (r2[1:] <= 0))[0][-1]
            lo, hi = g2[j], g2[j + 1]
        r_lo, r_hi = res(np.array([lo, hi]))
        vb = lo + (hi - lo) * r_lo / (r_lo - r_hi)
        s_ = self.state(st, vb)
        if s_["swirl_clipped"][0] > 0:                         # near-zero-flow regime, outside the model
            return None
        return {k: float(v[0]) for k, v in s_.items()}

    def strip_peak(self, st, K_tot=None):
        """Highest back pressure the strip can hold (peak of dps - K q over the forward-flow range)."""
        K = self.P["K_tot"] if K_tot is None else K_tot
        grid = np.linspace(0.02, 1.2, 237) * self.omega * R_TIP
        s_ = self.state(st, grid)
        y = s_["dps"] - K * 0.5 * RHO * s_["v"] ** 2
        j = int(np.argmax(y))
        return float(y[j]), float(s_["v"][j]), float(s_["DF"][j])

    # ---- whole rotor -------------------------------------------------------------------------------------------
    def operate(self, dp_back=0.0, K_tot=None, extra0=None):
        n = len(self.strips)
        extra = np.zeros(n) if extra0 is None else np.array(extra0, float)
        sre = self.P["swirl_equilibrium"]
        for it in range(40 if sre else 1):
            sol = [self.solve_strip(st, dp_back, extra[i] if sre else 0.0, K_tot) for i, st in enumerate(self.strips)]
            if not sre:
                break
            # exit jet in simple radial equilibrium: p(r) = p_ambient - integral_r^Rtip rho cu^2 / r dr
            cu = np.array([s_["cu"] if s_ else 0.0 for s_ in sol])
            g = np.array([RHO * cu[i] ** 2 / st.r * st.dr for i, st in enumerate(self.strips)])
            new = np.array([0.5 * g[i] + g[i + 1:].sum() for i in range(n)])
            if np.max(np.abs(new - extra)) < 0.02:
                break
            extra = 0.5 * (extra + new)
        Q = T = Pw = 0.0
        e_swirl = e_axial = e_loss = 0.0
        rows = []
        for i, (st, s_) in enumerate(zip(self.strips, sol)):
            row = {"r_mm": st.r * 1e3, "dr_mm": st.dr * 1e3, "chord_mm": st.chord * 1e3, "pitch_deg": st.pitch,
                   "solidity": st.sigma, "U": self.omega * st.r, "stalled": s_ is None,
                   "swirl_pressure_deficit_Pa": float(extra[i]) if sre else 0.0}
            if s_ is not None:
                Q += s_["v"] * st.area
                T += s_["dps"] * st.area
                Pw += s_["power_span"] * st.dr
                e_swirl += 0.5 * RHO * s_["cu"] ** 2 * s_["vb"] * st.area
                e_axial += 0.5 * RHO * s_["v"] ** 2 * s_["v"] * st.area
                e_loss += s_["loss"] * s_["vb"] * st.area
                row.update(s_)
            rows.append(row)
        main = rows[:-2]                                        # the ten strips inboard of r = 100 mm
        return {"Q": Q, "cfm": Q * CFM, "thrust_N": T, "shaft_power_W": Pw,
                "n_no_solution": sum(1 for r_ in rows if r_["stalled"]),
                "n_main_no_solution": sum(1 for r_ in main if r_["stalled"]),
                "n_main_lift_capped": sum(1 for r_ in main if (not r_["stalled"]) and r_["stall_factor"] < 0.999),
                "area_fraction_no_solution": sum(st.area for st, r_ in zip(self.strips, rows) if r_["stalled"]) / A_BLADED,
                "power_budget_W": {"shaft": Pw, "blade_row_losses": e_loss, "exit_swirl_kinetic": e_swirl,
                                   "axial_kinetic_at_rotor_plane": e_axial},
                "mean_axial_velocity": Q / A_BLADED, "flow_number_Q_nD3": Q / (self.P["rpm"] / 60.0 * (2 * R_TIP) ** 3),
                "strips": rows, "_extra": extra}


# ============================================================================= 5. study
def wall_suction_coefficient(r_wall_inner):
    """f = F_wall / (rho A v^2): suction force on the upstream face of the flat wall for a uniform sink of velocity v
    over the bladed annulus (potential flow in the half-space, wall from r_wall_inner outward)."""
    from scipy.integrate import quad

    def ur_disc(r, R):         # radial velocity in the wall plane outside a uniform disc sink of unit normal velocity
        f = lambda rp: 2 * rp * quad(lambda t: (r - rp * math.cos(t)) / (r * r + rp * rp - 2 * r * rp * math.cos(t)) ** 1.5,
                                     0, math.pi, limit=200)[0]
        return quad(f, 0, R, limit=200)[0] / (2 * math.pi)

    rr = np.concatenate([np.linspace(r_wall_inner, 0.3, 60), np.linspace(0.3, 3.0, 40)[1:]])
    u = np.array([ur_disc(r, R_TIP) - ur_disc(r, R_HUB) for r in rr])
    y = 0.5 * u * u * 2 * math.pi * rr
    F = float(np.sum(0.5 * (y[1:] + y[:-1]) * np.diff(rr)))
    F += 0.5 * (A_BLADED / (2 * math.pi)) ** 2 * 2 * math.pi / (2 * rr[-1] ** 2)       # point-sink tail beyond 3 m
    return F / A_BLADED, float(u[0])


def K_from_wall_force(f):
    """Loss-free stream, final jet at ambient pressure: rho Q Vj = T_rotor + F_wall with T_rotor = 0.5 rho Vj^2 A gives
    Vj / v = 1 + sqrt(1 - 2 f) and K_tot = (Vj / v)^2."""
    return (1 + math.sqrt(max(1 - 2 * f, 0.0))) ** 2


K_RING_BEST, K_RING_LO, K_RING_HI = 3.0, 2.0, 3.6        # best and the range used for the low / high band
RING_CLOSURES = {
    # name: (K_tot, extra parameters, description)
    "duct_like": (1.5, {}, "jet fills the bladed annulus and leaves the ring parallel at ambient pressure; "
                           "sharp-edged inlet loss 0.5 q: K_tot = 1 + 0.5 (needs re-expansion and mixing inside the ring)"),
    "open_propeller_in_hole": (4.0, {}, "slipstream contracts to half the disc area as in free air, wall carries no "
                                        "force: K_tot = 4 (identical to case open in this model)"),
    "propeller_in_wall_sharp_orifice": (2.7, {}, "loss-free contracting jet, wall suction as for a loaded disc filling a "
                                                 "sharp-edged hole (Kirchhoff, Cc = 0.61, f = 0.30): K_tot = 2.7"),
    "propeller_in_wall_uniform_sink": (3.3, {}, "loss-free contracting jet, wall suction of a uniform sink over the bladed "
                                                "annulus with the wall starting at the ring radius (f = 0.17): K_tot = 3.3"),
    "best": (K_RING_BEST, {}, "propeller in a wall: loss-free contracting jet with the wall suction between the two "
                              "estimates above (f = 0.23): K_tot = 3.0"),
    "fully_ducted_bound": (1.2, {"tip": "none"}, "optimistic bound: jet expands to the whole opening with mixing, no tip "
                                                  "unloading: K_tot = 0.72 + 0.5"),
}
GAP_CD = 0.6                 # discharge coefficient of the open tip gap under back pressure (fan curve only)


def clean(o):
    """strip private keys / numpy types for json"""
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items() if not str(k).startswith("_")}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return [clean(v) for v in o.tolist()]
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, float):
        return float("%.6g" % o)
    return o


def cascade_tables(geo):
    """Inviscid cascade characteristics of every strip, both directions, geometric camber (k_c = 1)."""
    out = {}
    for direction in ("CCW", "CW"):
        R = Rotor(direction, geo=geo, k_c=1.0)
        Rv = Rotor(direction, geo=geo)                      # with the viscous decambering of the best estimate
        rows = []
        for st, sv in zip(R.strips, Rv.strips):
            tab = []
            for phi1 in (5, 10, 15, 20, 25, 30, 35, 40, 45):
                v = math.tan(math.radians(phi1))
                W1u, Wz = R.d * 1.0, R.d * v
                G = st.gu * W1u + st.gz * Wz
                W2u = st.a * W1u + st.b * Wz
                phi2 = math.degrees(math.atan2(v, R.d * W2u))          # exit relative flow angle to the plane
                Wm = math.hypot(0.5 * (W1u + W2u), Wz)
                tab.append({"inlet_angle_deg": phi1, "outlet_angle_deg": phi2,
                            "deviation_deg": st.metal_te - phi2,
                            "turning_deg": phi2 - phi1,
                            # positive = the blade does work on the air (pumping sense) in both directions
                            "circulation_over_W1_chord": G / (math.hypot(1.0, v) * st.chord),
                            "CL_on_mean_velocity": 2 * G / (Wm * st.chord)})
            rows.append({"r_mm": st.r * 1e3, "chord_mm": st.chord * 1e3, "pitch_deg": st.pitch, "solidity": st.sigma,
                         "spacing_mm": st.s * 1e3, "a": st.a, "b": st.b,
                         "zero_lift_flow_angle_deg": st.phi0, "alpha0_deg": st.pitch - st.phi0,
                         "metal_angle_leading_edge_deg": st.metal_le, "metal_angle_trailing_edge_deg": st.metal_te,
                         "a_with_k_c": sv.a, "b_with_k_c": sv.b, "zero_lift_flow_angle_with_k_c_deg": sv.phi0,
                         "table": tab})
        q0 = sum(R.omega * st.r * math.tan(math.radians(st.phi0)) * st.area for st in R.strips)
        q0v = sum(R.omega * st.r * math.tan(math.radians(st.phi0)) * st.area for st in Rv.strips)
        out[direction] = {"strips": rows, "no_load_flow_inviscid_m3s": q0, "no_load_flow_inviscid_cfm": q0 * CFM,
                          "no_load_flow_with_k_c_m3s": q0v, "no_load_flow_with_k_c_cfm": q0v * CFM}
    return out


def fan_curve(direction, geo, K_tot, dp_step=1.0, dp_max=60.0, **par):
    """Fan curve of case ring: flow against the static pressure difference between the two half-spaces."""
    R = Rotor(direction, geo=geo, K_tot=K_tot, **par)
    pts = []
    extra = None
    dp = 0.0
    onset = None
    while dp <= dp_max + 1e-9:
        o = R.operate(dp_back=dp, extra0=extra)
        extra = o["_extra"]
        leak = GAP_CD * A_GAP * math.sqrt(2 * dp / RHO)
        pts.append({"dp_Pa": dp, "Q_rotor_m3s": o["Q"], "Q_rotor_cfm": o["cfm"], "Q_net_of_gap_leak_m3s": o["Q"] - leak,
                    "Q_net_of_gap_leak_cfm": (o["Q"] - leak) * CFM, "shaft_power_W": o["shaft_power_W"],
                    "thrust_N": o["thrust_N"], "n_main_lift_capped": o["n_main_lift_capped"],
                    "n_main_no_solution": o["n_main_no_solution"], "n_no_solution": o["n_no_solution"]})
        if onset is None and (o["n_main_lift_capped"] > 0 or o["n_main_no_solution"] > 0):
            onset = dp
        if o["n_main_no_solution"] >= 3 or o["Q"] <= 0:
            break
        dp += dp_step
    # stall = last point before any of the ten main strips reaches its lift cap (or loses its solution)
    valid = [p for p in pts if onset is None or p["dp_Pa"] < onset - 1e-9]
    if not valid:
        valid = pts[:1]
    pumping = [p for p in pts if p["n_main_no_solution"] == 0]
    out = {"direction": direction, "K_tot": K_tot, "points": pts, "stall_onset_dp_Pa": onset,
           "last_unstalled_point": valid[-1], "last_point_before_collapse": pumping[-1] if pumping else pts[0],
           "gap_discharge_coefficient": GAP_CD,
           "note": "stall onset = first of the ten strips inboard of r = 100 mm reaches its lift cap or loses its "
                   "operating point; points beyond it are outside the validity of the model; small steps before it "
                   "are the two outermost strips (r > 100 mm) ceasing to pump"}
    # operating points on the system curves dp = K 0.5 rho (Q / A_open)^2
    sysp = {}
    for Ksys in (0.5, 1.0, 2.0):
        for key in ("Q_rotor_m3s", "Q_net_of_gap_leak_m3s"):
            f = [p["dp_Pa"] - Ksys * 0.5 * RHO * (max(p[key], 0.0) / A_OPEN) ** 2 for p in valid]
            res = None
            for j in range(len(valid) - 1):
                if f[j] <= 0 < f[j + 1]:
                    t = -f[j] / (f[j + 1] - f[j])
                    q = valid[j][key] + t * (valid[j + 1][key] - valid[j][key])
                    res = {"dp_Pa": valid[j]["dp_Pa"] + t * (valid[j + 1]["dp_Pa"] - valid[j]["dp_Pa"]), "Q_m3s": q,
                           "cfm": q * CFM, "fraction_of_free_delivery": q / pts[0]["Q_rotor_m3s"]}
                    break
            if res is None:
                # no crossing before stall onset: look along the lift-capped branch (outside the validity of the model)
                f = [p["dp_Pa"] - Ksys * 0.5 * RHO * (max(p[key], 0.0) / A_OPEN) ** 2 for p in pumping]
                for j in range(len(pumping) - 1):
                    if f[j] <= 0 < f[j + 1]:
                        t = -f[j] / (f[j + 1] - f[j])
                        q = pumping[j][key] + t * (pumping[j + 1][key] - pumping[j][key])
                        res = {"dp_Pa": pumping[j]["dp_Pa"] + t * (pumping[j + 1]["dp_Pa"] - pumping[j]["dp_Pa"]),
                               "Q_m3s": q, "cfm": q * CFM, "fraction_of_free_delivery": q / pts[0]["Q_rotor_m3s"],
                               "beyond_stall_onset": True}
                        break
            sysp.setdefault("K_%g" % Ksys, {})["with_gap_leak" if "net" in key else "rotor_only"] = res
    out["system_points"] = sysp
    return out


SENS = [
    # label, parameters, group (members of a group are alternatives; the band takes the worst of each sign per group)
    ("camber -15 % (geometry)", {"camber_scale": 0.85}, "camber geometry"),
    ("camber +15 % (geometry)", {"camber_scale": 1.15}, "camber geometry"),
    ("pitch -1 deg", {"pitch_offset_deg": -1.0}, "pitch"),
    ("pitch +1 deg", {"pitch_offset_deg": +1.0}, "pitch"),
    ("viscous decambering k_c 0.60", {"k_c": 0.60}, "decambering"),
    ("viscous decambering k_c 0.90", {"k_c": 0.90}, "decambering"),
    ("circulation factor k_v 0.80", {"k_v": 0.80}, "circulation factor"),
    ("circulation factor k_v 1.00", {"k_v": 1.00}, "circulation factor"),
    ("profile drag x 0.5", {"drag_factor": 0.5}, "profile drag"),
    ("profile drag x 2", {"drag_factor": 2.0}, "profile drag"),
    ("half the edge suction kept (k_le 0.5)", {"k_le": 0.5}, "edge suction"),
    ("lift cap -0.2", {"cl_max": {"CCW": 0.9, "CW": 0.6}}, "lift cap"),
    ("lift cap +0.2", {"cl_max": {"CCW": 1.3, "CW": 1.0}}, "lift cap"),
    ("no tip unloading (F = 1)", {"tip": "none"}, "tip model"),
    ("strips fully independent (no radial equilibrium)", {"swirl_equilibrium": False}, "radial treatment"),
    ("rpm -5 %", {"rpm": RPM0 * 0.95}, "rpm"),
    ("rpm +5 %", {"rpm": RPM0 * 1.05}, "rpm"),
    ("numerics: 240 panels", {"n_panels": 240}, "numerics"),
]


def sensitivity(geo, case, K_best, K_lo, K_hi):
    out = {}
    for direction in ("CCW", "CW"):
        base = Rotor(direction, geo=geo, K_tot=K_best).operate()
        rows = []
        variants = list(SENS) + [("closure K_tot %.1f" % K_lo, {"K_tot": K_lo}, "closure"),
                                 ("closure K_tot %.1f" % K_hi, {"K_tot": K_hi}, "closure")]
        for label, par, group in variants:
            p = {"K_tot": K_best}
            p.update(par)
            o = Rotor(direction, geo=geo, **p).operate()
            rows.append({"variant": label, "group": group, "Q_m3s": o["Q"], "cfm": o["cfm"],
                         "delta_percent": 100 * (o["Q"] / base["Q"] - 1), "shaft_power_W": o["shaft_power_W"],
                         "thrust_N": o["thrust_N"], "n_main_lift_capped": o["n_main_lift_capped"],
                         "n_no_solution": o["n_no_solution"]})
        # finer radial discretisation
        g2 = Geometry(n_inner=20)
        o = Rotor(direction, geo=g2, K_tot=K_best).operate()
        rows.append({"variant": "numerics: 22 strips", "group": "numerics", "Q_m3s": o["Q"], "cfm": o["cfm"],
                     "delta_percent": 100 * (o["Q"] / base["Q"] - 1), "shaft_power_W": o["shaft_power_W"],
                     "thrust_N": o["thrust_N"], "n_main_lift_capped": o["n_main_lift_capped"],
                     "n_no_solution": o["n_no_solution"]})
        # band: root-sum-square over groups of the largest deviation of each sign; rpm is a definition, not an
        # uncertainty, and is left out.  Case ring adds the flow through the open tip gap (+-6 %) and, on the low
        # side, 3 % for the separated flow off the bluff hub; case open adds 3 % on the low side for the hub.
        lo2 = hi2 = 0.0
        groups = {}
        for r_ in rows:
            if r_["group"] in ("rpm", "numerics"):
                continue
            g = groups.setdefault(r_["group"], [0.0, 0.0])
            g[0] = min(g[0], r_["delta_percent"])
            g[1] = max(g[1], r_["delta_percent"])
        extra_terms = {"gap flow (not modelled)": (-6.0, 6.0), "hub separation (not modelled)": (-3.0, 0.0)} \
            if case == "ring" else {"hub separation (not modelled)": (-3.0, 0.0)}
        for k, (a, b) in extra_terms.items():
            groups[k] = [a, b]
        for a, b in groups.values():
            lo2 += a * a
            hi2 += b * b
        lo, hi = -math.sqrt(lo2), math.sqrt(hi2)
        out[direction] = {"best_Q_m3s": base["Q"], "best_cfm": base["cfm"], "variants": rows,
                          "group_extremes_percent": {k: v for k, v in groups.items()},
                          "band_percent": [lo, hi],
                          "Q_low_m3s": base["Q"] * (1 + lo / 100), "Q_high_m3s": base["Q"] * (1 + hi / 100),
                          "cfm_low": base["cfm"] * (1 + lo / 100), "cfm_high": base["cfm"] * (1 + hi / 100)}
    return out


def figures(res):
    """Static PNG figures for report.md (matplotlib).  Colours: direction CCW = blue, CW = orange (validated pair);
    radius is ordinal -> one-hue ramp; reference lines and system curves are neutral grey."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    INK, INK2, GRID, SURF = "#191919", "#666666", "#e6e6e6", "#ffffff"
    COL = {"CCW": "#257de0", "CW": "#f47230"}
    RAMP = ["#84b9f3", "#257de0", "#0e3d7e"]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
                         "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left",
                         "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
                         "legend.frameon": False, "lines.linewidth": 1.6, "lines.solid_capstyle": "round"})

    def dot(ax, x, y, c, **kw):
        ax.plot([x], [y], "o", ms=6.5, mfc=c, mec=SURF, mew=1.4, zorder=5, **kw)

    def finish(fig, name):
        fig.savefig(os.path.join(HERE, name), dpi=150)
        plt.close(fig)

    # ---- 1. cascade characteristic: outlet angle against inlet angle ------------------------------------------------
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 4.2), sharey=True, constrained_layout=True)
    pick = (2, 6, 9)
    for ax, d in zip(axs, ("CCW", "CW")):
        strips = res["cascade"][d]["strips"]
        ax.plot([0, 50], [0, 50], color="#b5b5b5", lw=0.9, zorder=1)
        ax.text(46.5, 44.2, "no turning", color=INK2, fontsize=8, rotation=38, ha="right", va="bottom")
        ends = []
        for c, i in zip(RAMP, pick):
            st = strips[i]
            x = np.linspace(4.0, 46.0, 85)
            v = np.tan(np.radians(x))
            y = np.degrees(np.arctan2(v, st["a"] + st["b"] * v))      # W2u = a W1u + b Wz
            ax.plot(x, y, color=c, label="r = %.0f mm" % st["r_mm"])
            ends.append([y[-1], "%.0f mm" % st["r_mm"]])
            op = res["cases"]["ring_best"][d]["strips"][i]
            dot(ax, op["phi1"], np.interp(op["phi1"], x, y), c)
        ends.sort()
        for k in range(1, len(ends)):                                 # keep the end labels 2 deg apart
            ends[k][0] = max(ends[k][0], ends[k - 1][0] + 2.0)
        for yv, txt in ends:
            ax.text(46.8, yv, txt, color=INK, fontsize=8, va="center")
        ax.set_title("%s: %s edge leads" % (d, "high" if d == "CCW" else "low (hooked)"))
        ax.set_xlabel("inlet relative flow angle to the plane of rotation (deg)")
        ax.set_xlim(0, 53)
        ax.set_ylim(0, 50)
        ax.legend(loc="lower right", title="inviscid cascade, dot = inlet angle at free delivery", title_fontsize=8, fontsize=8)
    axs[0].set_ylabel("outlet relative flow angle (deg)")
    fig.suptitle("Periodic lumped-vortex cascade: outlet angle against inlet angle (geometric camber)", x=0.01, ha="left",
                 fontsize=11, fontweight="bold")
    finish(fig, "fig_cascade.png")

    # ---- 2. radial distributions at free delivery, case ring, best closure -----------------------------------------
    fig, axs = plt.subplots(1, 3, figsize=(11.5, 3.9), constrained_layout=True)
    spec = (("v", "mean axial velocity (m/s)"), ("cu", "exit swirl velocity (m/s)"), ("dps", "static pressure rise of the blade row (Pa)"))
    for ax, (key, lab) in zip(axs, spec):
        for d in ("CCW", "CW"):
            rows = [r_ for r_ in res["cases"]["ring_best"][d]["strips"] if not r_["stalled"]]
            x = [r_["r_mm"] for r_ in rows]
            y = [r_[key] for r_ in rows]
            ax.plot(x, y, color=COL[d], label=d, marker="o", ms=4.5, mec=SURF, mew=0.9)
            j = int(np.argmax(y))
            ax.annotate(d, (x[j], y[j]), xytext=(0, 7), textcoords="offset points", ha="center", color=INK, fontsize=8)
        ax.set_title(lab)
        ax.set_xlabel("radius (mm)")
        ax.set_xlim(38, 108)
        ax.set_ylim(bottom=0)
    axs[0].legend(loc="lower center", fontsize=8, ncol=2)
    fig.suptitle("Case ring, free delivery, 1250 rpm, best closure (K_tot = %.1f): radial distributions" % res["cases"]["ring_best"]["CCW"]["K_tot"], x=0.01, ha="left",
                 fontsize=11, fontweight="bold")
    finish(fig, "fig_radial.png")

    # ---- 3. fan curves with system curves ------------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8.2, 5.0), constrained_layout=True)
    qmax = 280.0
    qq = np.linspace(0, qmax, 100)
    for Ksys in (0.5, 1.0, 2.0):
        yy = Ksys * 0.5 * RHO * (qq / CFM / A_OPEN) ** 2
        ax.plot(qq, yy, color="#b5b5b5", lw=0.9, zorder=1)
        ax.text(qmax + 3, min(yy[-1], 29.0), "K = %g" % Ksys, color=INK2, fontsize=8, va="center")
    for d in ("CCW", "CW"):
        fc = res["fan_curves"][d]["best"]
        on = fc["stall_onset_dp_Pa"]
        pts = [p for p in fc["points"] if on is None or p["dp_Pa"] < on - 1e-9]
        cap = [p for p in fc["points"] if p["n_main_no_solution"] == 0 and p["dp_Pa"] >= pts[-1]["dp_Pa"] - 1e-9]
        ax.plot([p["Q_rotor_cfm"] for p in pts], [p["dp_Pa"] for p in pts], color=COL[d], label="%s rotor annulus" % d)
        ax.plot([p["Q_net_of_gap_leak_cfm"] for p in pts], [p["dp_Pa"] for p in pts], color=COL[d], ls=(0, (4, 2)), lw=1.3,
                label="%s net of back-flow through the tip gap (Cd 0.6)" % d)
        ax.plot([p["Q_rotor_cfm"] for p in cap], [p["dp_Pa"] for p in cap], color=COL[d], ls=(0, (1, 2)), lw=1.3,
                label="%s beyond stall onset (lift-capped strips)" % d)
        dot(ax, pts[-1]["Q_rotor_cfm"], pts[-1]["dp_Pa"], COL[d])
        ax.annotate("%s stall onset\n%.1f Pa, %.0f CFM" % (d, pts[-1]["dp_Pa"], pts[-1]["Q_rotor_cfm"]),
                    (pts[-1]["Q_rotor_cfm"], pts[-1]["dp_Pa"]), xytext=(9, -4), textcoords="offset points", fontsize=8,
                    color=INK, ha="left", va="center")
        ax.annotate("%s: no operating\npoint above %.0f Pa" % (d, cap[-1]["dp_Pa"]), (cap[-1]["Q_rotor_cfm"], cap[-1]["dp_Pa"]),
                    xytext=(-7, 3), textcoords="offset points", fontsize=8, color=INK, ha="right", va="bottom")
        ax.annotate("%.0f CFM" % pts[0]["Q_rotor_cfm"], (pts[0]["Q_rotor_cfm"], 0), xytext=(5, 4), textcoords="offset points",
                    fontsize=8, color=INK, ha="left")
    ax.set_xlim(0, qmax + 28)
    ax.set_ylim(0, 30)
    ax.set_yticks([0, 5, 10, 15, 20, 25, 30])
    ax.set_xlabel("flow per impeller (CFM)")
    ax.set_ylabel("static pressure difference across the wall (Pa)")
    ax.set_title("Case ring, 1250 rpm, best closure: fan curve and system curves dp = K 0.5 rho (Q/A)^2")
    ax.legend(loc="upper right", fontsize=7.5)
    finish(fig, "fig_fancurve.png")

    # ---- 4. effect of the closure ------------------------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8.2, 4.6), constrained_layout=True)
    ax.axhline(435, color="#b5b5b5", lw=0.9)
    ax.text(5.02, 440, "published 870 CFM / 2", color=INK2, fontsize=8, ha="right", va="bottom")
    names = {1.5: "duct-like", 3.0: "best: propeller\nin a wall", 4.0: "open propeller"}
    for d in ("CCW", "CW"):
        rows = res["flow_vs_K_tot"][d]
        ax.plot([r_["K_tot"] for r_ in rows], [r_["cfm"] for r_ in rows], color=COL[d], label=d)
        for r_ in rows:
            if r_["K_tot"] in names:
                dot(ax, r_["K_tot"], r_["cfm"], COL[d])
                ax.annotate("%.0f" % r_["cfm"], (r_["K_tot"], r_["cfm"]), xytext=(0, 7), textcoords="offset points",
                            ha="center", fontsize=8, color=INK)
    for K, nm in names.items():
        ax.text(K, 14, nm, color=INK2, fontsize=8, ha="center", va="bottom")
    ax.set_xlim(0.9, 5.1)
    ax.set_ylim(0, 470)
    ax.set_xlabel("K_tot = rotor static pressure rise / axial dynamic pressure at the rotor")
    ax.set_ylabel("flow per impeller (CFM)")
    ax.set_title("Free-delivery flow against the closure, 1250 rpm")
    ax.legend(loc="center right", fontsize=8)
    finish(fig, "fig_closure.png")

    # ---- 5. sensitivities, case ring ------------------------------------------------------------------------------------------
    fig, axs = plt.subplots(1, 2, figsize=(11.0, 5.6), sharey=True, constrained_layout=True)
    order = [r_["variant"] for r_ in res["sensitivity"]["ring"]["CCW"]["variants"]]
    order = sorted(order, key=lambda v: abs([r_ for r_ in res["sensitivity"]["ring"]["CCW"]["variants"] if r_["variant"] == v][0]["delta_percent"]))
    for ax, d in zip(axs, ("CCW", "CW")):
        s_ = res["sensitivity"]["ring"][d]
        val = {r_["variant"]: r_["delta_percent"] for r_ in s_["variants"]}
        y = np.arange(len(order))
        ax.barh(y, [val[v] for v in order], height=0.55, color=COL[d])
        ax.axvline(0, color="#b5b5b5", lw=0.9)
        for yi, v in zip(y, order):
            x = val[v]
            ax.text(x + (0.4 if x >= 0 else -0.4), yi, "%+.1f" % x, va="center", ha="left" if x >= 0 else "right", fontsize=7.5, color=INK)
        ax.set_yticks(y)
        ax.set_yticklabels(order, fontsize=8, color=INK)
        allv = [r_["delta_percent"] for dd in ("CCW", "CW") for r_ in res["sensitivity"]["ring"][dd]["variants"]]
        ax.set_xlim(min(-14.0, min(allv) - 4.0), max(14.0, max(allv) + 4.0))
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("change of the free-delivery flow (%)")
        ax.set_title("%s (best %.0f CFM)" % (d, s_["best_cfm"]))
    fig.suptitle("Case ring: one-at-a-time sensitivities of the free-delivery flow", x=0.01, ha="left", fontsize=11, fontweight="bold")
    finish(fig, "fig_sensitivity.png")



def main():
    import time
    t0 = time.time()
    res = {"meta": {
        "what": "cascade-theory estimate of the free-delivery flow of one impeller (analytical estimate B)",
        "definitions": {"rho": RHO, "nu": NU, "rpm": RPM0, "cfm_per_m3s": CFM, "r_hub_m": R_HUB, "r_tip_m": R_TIP,
                        "r_ring_m": R_RING, "A_bladed_m2": A_BLADED, "A_opening_minus_hub_m2": A_OPEN, "A_gap_m2": A_GAP,
                        "CCW": "impeller turns counter-clockwise seen from +Z; high-z edge leads; air moves toward -Z",
                        "CW": "impeller turns clockwise seen from +Z; low-z edge leads; air moves toward +Z"},
        "parameters_best_estimate": DEFAULT,
        "closure": "per strip: rotor static pressure rise = dp_back + K_tot * 0.5 rho (F v_b)^2 - swirl pressure deficit; "
                   "mean axial velocity v = F v_b; Q = sum v dA over the bladed annulus"}}
    print("validation ..."); sys.stdout.flush()
    res["validation"] = validate(verbose=True)
    geo = Geometry()
    res["geometry"] = [{"r_mm": geo.r[i] * 1e3, "r_inner_mm": geo.edges[i] * 1e3, "r_outer_mm": geo.edges[i + 1] * 1e3,
                        "area_m2": geo.area[i], "chord_mm": geo.chord[i] * 1e3, "pitch_deg": geo.pitch[i],
                        "solidity": NB * geo.chord[i] / (2 * math.pi * geo.r[i]),
                        "max_camber_frac": float(geo.yc[i][np.argmax(np.abs(geo.yc[i]))])} for i in range(len(geo.r))]
    res["cascade"] = cascade_tables(geo)
    # panel convergence of the cascade coefficients on a real section
    conv = []
    for npan in (30, 60, 120, 240):
        R = Rotor("CCW", geo=geo, k_c=1.0, n_panels=npan)
        st = R.strips[6]
        conv.append({"n_panels": npan, "r_mm": st.r * 1e3, "a": st.a, "b": st.b, "zero_lift_flow_angle_deg": st.phi0})
    res["validation"]["panel_convergence_r79_CCW"] = conv
    for d in ("CCW", "CW"):
        print("%s inviscid no-load flow %.4f m3/s = %.0f CFM (geometry audit: %s)" % (
            d, res["cascade"][d]["no_load_flow_inviscid_m3s"], res["cascade"][d]["no_load_flow_inviscid_cfm"],
            "0.203 / 430" if d == "CCW" else "0.120 / 254"))

    # ---- wall suction and the closure constant it implies --------------------------------------------------------
    f_ring, u_lip = wall_suction_coefficient(R_RING)
    res["closure_ring"] = {
        "relation": "loss-free stream, jet ends at ambient pressure: Vj/v = 1 + sqrt(1 - 2 f), K_tot = (Vj/v)^2, "
                    "f = F_wall / (rho A v^2)",
        "f_uniform_sink_wall_from_ring_radius": f_ring, "radial_velocity_at_ring_lip_over_v": u_lip,
        "K_tot_uniform_sink": K_from_wall_force(f_ring),
        "f_sharp_edged_hole_filled_by_disc_Kirchhoff": 0.297, "K_tot_sharp_edged_hole": K_from_wall_force(0.297),
        "f_sharp_edged_hole_same_flow_through_whole_opening": 0.297 * A_BLADED / (math.pi * R_RING ** 2),
        "K_tot_sharp_edged_hole_whole_opening": K_from_wall_force(0.297 * A_BLADED / (math.pi * R_RING ** 2)),
        "f_open_propeller": 0.0, "K_tot_open_propeller": 4.0, "f_bellmouth": 0.5, "K_tot_bellmouth": 1.0,
        "K_tot_best": K_RING_BEST, "f_for_best": 0.5 * (1 - (math.sqrt(K_RING_BEST) - 1) ** 2),
        "K_tot_band": [K_RING_LO, K_RING_HI]}
    print("wall suction, uniform sink over the bladed annulus, wall from the ring radius: f = %.3f -> K_tot = %.2f" % (
        f_ring, K_from_wall_force(f_ring)))

    # ---- cases --------------------------------------------------------------------------------------------------
    cases = {}
    air = {"CCW": "-Z", "CW": "+Z"}
    thrust_dir = {"CCW": "+Z", "CW": "-Z"}
    for name, (K, par, desc) in RING_CLOSURES.items():
        for d in ("CCW", "CW"):
            o = Rotor(d, geo=geo, K_tot=K, **par).operate()
            o.update({"case": "ring", "closure": name, "closure_description": desc, "K_tot": K, "direction": d,
                      "air_moves_toward": air[d], "thrust_on_rotor_toward": thrust_dir[d]})
            cases.setdefault("ring_" + name, {})[d] = o
    for d in ("CCW", "CW"):
        o = Rotor(d, geo=geo, K_tot=4.0).operate()
        o.update({"case": "open", "closure": "open propeller, far wake at twice the disc velocity", "K_tot": 4.0,
                  "direction": d, "air_moves_toward": air[d], "thrust_on_rotor_toward": thrust_dir[d]})
        cases.setdefault("open", {})[d] = o
    for d in ("CCW", "CW"):
        o = Rotor(d, geo=geo, K_tot=1.0, tip="none", k_c=1.0, k_v=1.0, k_le=0.0, drag_factor=0.0,
                  cl_max=9.9).operate()
        o.update({"case": "ring", "closure": "hard_upper_bound", "K_tot": 1.0, "direction": d, "air_moves_toward": air[d],
                  "thrust_on_rotor_toward": thrust_dir[d],
                  "closure_description": "ideal bellmouth duct (K_tot = 1), inviscid cascade turning, no losses, no tip unloading"})
        cases.setdefault("ring_hard_upper_bound", {})[d] = o
    # axial force balance and what a thrust-based rating would make of it (side note, see report)
    for name, c in cases.items():
        for d in ("CCW", "CW"):
            o = c[d]
            m2 = sum(RHO * r_["v"] ** 2 * st.area for r_, st in zip(o["strips"], Rotor(d, geo=geo).strips) if not r_["stalled"])
            K = o["K_tot"]
            # x = final jet velocity / velocity at the rotor: sqrt(K_tot) for the loss-free contracting jet,
            # 1 for the closures in which the jet leaves parallel (duct-like, bellmouth bound)
            x = None if name == "ring_fully_ducted_bound" else 1.0 if name in ("ring_duct_like", "ring_hard_upper_bound") \
                else math.sqrt(K)
            o["momentum_flux_at_rotor_plane_N"] = m2
            if x is None:
                continue
            o["jet_velocity_over_rotor_velocity"] = x
            o["jet_momentum_flux_N"] = m2 * x
            o["wall_or_housing_suction_force_N"] = m2 * (x - 0.5 * K)        # 0 for the open propeller
            o["total_axial_force_N"] = o["thrust_N"] + o["wall_or_housing_suction_force_N"]
            o["thrust_rating_cfm"] = {
                "basis": "total axial force (rotor + wall) and the tip-circle area, as an air-circulator thrust test would use",
                "AMCA_230_12_or_later_sqrt(A_F_over_rho)": CFM * math.sqrt(math.pi * R_TIP ** 2 * o["total_axial_force_N"] / RHO),
                "AMCA_230_99_sqrt(2_A_F_over_rho)": CFM * math.sqrt(2 * math.pi * R_TIP ** 2 * o["total_axial_force_N"] / RHO)}
    res["cases"] = cases
    print("\ncase / closure              dir   K_tot   Q m3/s   CFM   P W    T N   capped  no-solution")
    for name, c in cases.items():
        for d in ("CCW", "CW"):
            o = c[d]
            print("%-27s %-4s  %4.1f   %.4f  %4.0f  %5.2f  %.3f   %d       %d" % (
                name, d, o["K_tot"], o["Q"], o["cfm"], o["shaft_power_W"], o["thrust_N"], o["n_main_lift_capped"],
                o["n_no_solution"]))
    sys.stdout.flush()

    # ---- flow against K_tot (for the closure figure) -------------------------------------------------------------
    res["flow_vs_K_tot"] = {}
    for d in ("CCW", "CW"):
        rows = []
        for K in (1.0, 1.2, 1.5, 2.0, 2.7, 3.0, 3.3, 3.6, 4.0, 5.0):
            o = Rotor(d, geo=geo, K_tot=K).operate()
            rows.append({"K_tot": K, "Q_m3s": o["Q"], "cfm": o["cfm"], "shaft_power_W": o["shaft_power_W"],
                         "thrust_N": o["thrust_N"], "n_main_lift_capped": o["n_main_lift_capped"]})
        res["flow_vs_K_tot"][d] = rows

    # ---- fan curves (case ring) ------------------------------------------------------------------------------------
    print("\nfan curves ..."); sys.stdout.flush()
    res["fan_curves"] = {}
    for d in ("CCW", "CW"):
        res["fan_curves"][d] = {}
        for name in ("best", "duct_like", "open_propeller_in_hole"):
            K = RING_CLOSURES[name][0]
            fc = fan_curve(d, geo, K, dp_step=0.5 if name == "best" else 1.0)
            res["fan_curves"][d][name] = fc
            lp = fc["last_unstalled_point"]
            print("  %s %-22s K_tot %.1f: free delivery %.0f CFM; stall onset at %s Pa (last unstalled point %.1f Pa, %.0f CFM rotor, %.0f CFM net of gap leak); last point before collapse %.1f Pa, %.0f CFM" % (
                d, name, K, fc["points"][0]["Q_rotor_cfm"], fc["stall_onset_dp_Pa"], lp["dp_Pa"], lp["Q_rotor_cfm"], lp["Q_net_of_gap_leak_cfm"],
                fc["last_point_before_collapse"]["dp_Pa"], fc["last_point_before_collapse"]["Q_rotor_cfm"]))
            for k, v in fc["system_points"].items():
                fmt = lambda x: "no crossing" if not x else "%.0f CFM at %.1f Pa%s" % (
                    x["cfm"], x["dp_Pa"], " (beyond stall onset)" if x.get("beyond_stall_onset") else "")
                print("      system %s: rotor only %s | with gap leak %s" % (k, fmt(v["rotor_only"]), fmt(v["with_gap_leak"])))
            sys.stdout.flush()

    # ---- sensitivities and bands --------------------------------------------------------------------------------------
    print("\nsensitivities ..."); sys.stdout.flush()
    res["sensitivity"] = {"ring": sensitivity(geo, "ring", K_RING_BEST, K_RING_LO, K_RING_HI),
                          "open": sensitivity(geo, "open", 4.0, 3.2, 4.8)}
    for case in ("ring", "open"):
        for d in ("CCW", "CW"):
            s_ = res["sensitivity"][case][d]
            print("  %s %s: best %.0f CFM, band %+.0f %% / %+.0f %% -> %.0f ... %.0f CFM" % (
                case, d, s_["best_cfm"], s_["band_percent"][0], s_["band_percent"][1], s_["cfm_low"], s_["cfm_high"]))
            for r_ in s_["variants"]:
                print("      %-48s %4.0f CFM  %+5.1f %%" % (r_["variant"], r_["cfm"], r_["delta_percent"]))

    # ---- summary ---------------------------------------------------------------------------------------------------
    summ = []
    for case, key in (("ring", "ring_best"), ("open", "open")):
        for d in ("CCW", "CW"):
            o, s_ = cases[key][d], res["sensitivity"][case][d]
            summ.append({"case": case, "direction": d, "air_moves_toward": air[d], "K_tot": o["K_tot"],
                         "Q_m3s_low": s_["Q_low_m3s"], "Q_m3s_best": o["Q"], "Q_m3s_high": s_["Q_high_m3s"],
                         "cfm_low": s_["cfm_low"], "cfm_best": o["cfm"], "cfm_high": s_["cfm_high"],
                         "shaft_power_W": o["shaft_power_W"], "thrust_N": o["thrust_N"],
                         "wall_suction_force_N": o["wall_or_housing_suction_force_N"],
                         "total_axial_force_N": o["total_axial_force_N"],
                         "thrust_rating_cfm_AMCA_230_12_or_later": o["thrust_rating_cfm"]["AMCA_230_12_or_later_sqrt(A_F_over_rho)"],
                         "thrust_rating_cfm_AMCA_230_99": o["thrust_rating_cfm"]["AMCA_230_99_sqrt(2_A_F_over_rho)"],
                         "thrust_on_rotor_toward": thrust_dir[d], "mean_axial_velocity_bladed_annulus": o["mean_axial_velocity"],
                         "flow_number_Q_nD3": o["flow_number_Q_nD3"],
                         "fraction_of_published_435_cfm": o["cfm"] / 435.0})
    res["summary"] = summ
    print("\nsummary (per impeller, 1250 rpm)")
    for r_ in summ:
        print("  %-5s %-4s air %s: Q %.3f (%.3f ... %.3f) m3/s = %.0f (%.0f ... %.0f) CFM, P %.1f W, rotor thrust %.2f N, "
              "total axial force %.2f N -> thrust rating %.0f CFM (AMCA 230-12+) / %.0f CFM (AMCA 230-99)" % (
            r_["case"], r_["direction"], r_["air_moves_toward"], r_["Q_m3s_best"], r_["Q_m3s_low"], r_["Q_m3s_high"],
            r_["cfm_best"], r_["cfm_low"], r_["cfm_high"], r_["shaft_power_W"], r_["thrust_N"], r_["total_axial_force_N"],
            r_["thrust_rating_cfm_AMCA_230_12_or_later"], r_["thrust_rating_cfm_AMCA_230_99"]))
    json.dump(clean(res), open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print("wrote results.json  (%.0f s)" % (time.time() - t0))
    if "--no-figures" not in sys.argv:
        figures(clean(res))
        print("wrote figures  (%.0f s)" % (time.time() - t0))


if __name__ == "__main__":
    if "--figures-only" in sys.argv:
        figures(json.load(open(os.path.join(HERE, "results.json"))))
    elif "--validate-only" in sys.argv:
        validate()
    else:
        main()
