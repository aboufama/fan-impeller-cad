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
Units inside: SI.  Run:  python3 analysis/cascade/cascade.py   (about a minute, single thread)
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
    "K_tot": 2.0,           # rotor static pressure rise = K_tot * 0.5 rho v^2 at free delivery
    "camber_scale": 1.0,    # geometric camber uncertainty
    "pitch_offset_deg": 0.0,
    "swirl_equilibrium": False,   # add the swirl-induced pressure deficit of the exit jet (simple radial equilibrium)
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

        grid = np.linspace(0.02, 1.2, 119) * U_tip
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
    def operate(self, dp_back=0.0, K_tot=None):
        n = len(self.strips)
        extra = np.zeros(n)
        for it in range(12 if self.P["swirl_equilibrium"] else 1):
            sol = [self.solve_strip(st, dp_back, extra[i], K_tot) for i, st in enumerate(self.strips)]
            if not self.P["swirl_equilibrium"]:
                break
            # exit jet in simple radial equilibrium: p(r) = p_ambient - integral_r^Rtip rho cu^2 / r dr
            cu = np.array([s_["cu"] if s_ else 0.0 for s_ in sol])
            g = np.array([RHO * cu[i] ** 2 / st.r * st.dr for i, st in enumerate(self.strips)])
            new = np.array([0.5 * g[i] + g[i + 1:].sum() for i in range(n)])
            if np.max(np.abs(new - extra)) < 0.01:
                extra = new
                break
            extra = 0.5 * (extra + new)
        Q = T = Pw = 0.0
        rows = []
        for st, s_ in zip(self.strips, sol):
            row = {"r_mm": st.r * 1e3, "dr_mm": st.dr * 1e3, "chord_mm": st.chord * 1e3, "pitch_deg": st.pitch,
                   "solidity": st.sigma, "U": self.omega * st.r, "stalled": s_ is None}
            if s_ is not None:
                Q += s_["v"] * st.area
                T += s_["dps"] * st.area
                Pw += s_["power_span"] * st.dr
                row.update(s_)
            rows.append(row)
        n_stalled = sum(1 for s_ in sol if s_ is None)
        a_stalled = sum(st.area for st, s_ in zip(self.strips, sol) if s_ is None)
        return {"Q": Q, "cfm": Q * CFM, "thrust_N": T, "shaft_power_W": Pw, "n_stalled": n_stalled,
                "area_fraction_stalled": a_stalled / A_BLADED, "strips": rows}


def quick(direction, **par):
    return Rotor(direction, **par).operate()


if __name__ == "__main__":
    if "--validate" in sys.argv:
        validate()
    for direction in ("CCW", "CW"):
        R = Rotor(direction, k_v=1.0, k_c=1.0, k_le=0.0, drag_factor=0.0, tip="none")
        q0 = sum(R.omega * st.r * math.tan(math.radians(st.phi0)) * st.area for st in R.strips)
        print(direction, "inviscid no-load Q %.4f m3/s = %.0f CFM" % (q0, q0 * CFM))
        for st in R.strips:
            print("   r %6.1f chord %5.1f pitch %5.1f sigma %.2f  a %.3f b %+.3f  phi0 %5.1f alpha0 %+5.1f  metal LE %5.1f TE %5.1f" % (
                st.r * 1e3, st.chord * 1e3, st.pitch, st.sigma, st.a, st.b, st.phi0, st.pitch - st.phi0, st.metal_le, st.metal_te))
    for direction in ("CCW", "CW"):
        for K in (1.5, 2.0, 2.7, 4.0):
            R = Rotor(direction, K_tot=K)
            o = R.operate()
            print("%s K_tot %.1f  Q %.4f m3/s %.0f CFM  P %.2f W  T %.3f N  stalled %d" % (direction, K, o["Q"], o["cfm"], o["shaft_power_W"], o["thrust_N"], o["n_stalled"]))
            if K == 2.0:
                for row in o["strips"]:
                    if row["stalled"]:
                        print("   r %6.1f stalled" % row["r_mm"]); continue
                    print("   r %6.1f fs %.2f v %5.2f vb %5.2f F %.2f inc %+5.1f DF %.2f CL %.2f CDp %.3f CSl %.3f cu %5.2f dps %6.1f dp0 %6.1f loss %5.1f Re %6.0f" % (
                        row["r_mm"], row["stall_factor"], row["v"], row["vb"], row["F"], row["incidence_chord"], row["DF"], row["CL"], row["CD_profile"], row["CS_lost"],
                        row["cu"], row["dps"], row["dp0"], row["loss"], row["Re"]))
