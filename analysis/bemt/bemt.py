#!/usr/bin/env python3
"""Blade-element momentum (BEMT) estimate of the free-delivery airflow of the 6-blade impeller.

Run:   python3 analysis/bemt/bemt.py            (writes results.json and report.md next to this file, about 1 min)

Input: analysis/sections.json (18 cylindrical sections of the blade mid-surface).

Frame and signs (checked against the conventions written in sections.json)
--------------------------------------------------------------------------
u = r*theta increases counter-clockwise seen from +Z.  The chord of every section rises from its clockwise
(low-z) edge to its counter-clockwise (high-z) edge at the pitch angle beta.  y_c > 0 is a bulge toward +Z.

  CCW (counter-clockwise seen from +Z): the blade moves toward +u, the HIGH-z edge leads, the -Z face pushes,
       the air goes toward -Z, the suction side is the +Z face.  Airfoil frame: xi = 1 - x_c, eta = +y_c.
  CW : the blade moves toward -u, the LOW-z edge leads, the +Z face pushes, the air goes toward +Z, the suction
       side is the -Z face.  Airfoil frame: xi = x_c, eta = -y_c.

In both cases the angle of attack of the chord is alpha = beta - phi, phi = atan(v_axial / (U - v_swirl_at_blade)),
and in the airfoil frame (chord on the x axis, eta toward the suction side) the neighbouring blades sit along the
direction (cos beta, sin beta) at the spacing s = 2 pi r / 6.  So one cascade routine serves both directions; only
the camber line differs (reversed, and for CW also negated).

Cases (see case_def for the momentum balance)
---------------------------------------------
  open       free rotor, far-wake velocity twice the velocity at the disc.
  ring       rotor in the 228.6 mm sharp-edged opening of a wall, closure B: "propeller in a hole", the jet
             contracts downstream of the rotor to sigma_d = 0.65 of its area at the rotor (best estimate).
  ring_duct  the same opening, closure A: duct-like, the jet leaves without contracting.

Everything in SI units inside the solver (m, m/s, rad); the json is in mm and degrees.

History: session 1 wrote the section model and the solver; session 2 audited it, added the general closure
(sigma_d), the energy / momentum audit, the closure table and report.py.
"""
import json
import math
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):   # small matrices: threads only cost
    os.environ.setdefault(_v, "1")

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SECTIONS = os.path.join(ROOT, "analysis", "sections.json")

RHO, NU = 1.20, 1.5e-5            # common definitions of the study
RPM0 = 1250.0
CFM = 2118.88                     # 1 m3/s in CFM
R_RING = 0.2286 / 2               # radius of the 9 in opening
PUBLISHED_CFM_PER_IMPELLER = 870.0 / 2
N_STRIPS = 60
DEG = math.pi / 180.0
# Momentum closure of the "ring" case (see case_def and report.md, section 2).
# sigma_d = area of the jet far downstream / area of the same stream tube at the rotor.
SIGMA_DUCT = 1.00        # closure A, duct-like: the jet leaves at the area it has at the rotor
SIGMA_HOLE = 0.65        # closure B, propeller in a sharp-edged hole in a wall (best estimate)
SIGMA_HOLE_LOW = 0.50    #   free propeller: no help from the wall at all
SIGMA_HOLE_HIGH = 0.84   #   disc sealed to the ring: orifice flow, Cc = 0.61 of the 228.6 mm bore / bladed annulus
CC_ORIFICE = 0.61        # contraction coefficient of a sharp-edged round orifice
_trapz = getattr(np, "trapezoid", None) or np.trapz      # numpy 2 renamed trapz

# ----------------------------------------------------------------------------------------------------------
# Section model parameters (best estimate).  Sources are discussed in report.md, section 3.
# ----------------------------------------------------------------------------------------------------------
P0 = dict(
    eta_a=0.90,        # measured / inviscid lift-curve slope of thin plates at Re 4e4-1e5
    eta_0=0.58,        # measured / thin-airfoil zero-lift angle of cambered plates at Re 4e4-6e4
    clmax0=0.80,       # maximum lift of a flat plate
    clmax_h=6.8,       # increase of maximum lift per unit camber/chord
    clmax_cap=1.50,    # ceiling (10 % arc: 1.48)
    dclmax=0.0,        # additive shift used by the sensitivity study
    e_stall=11.0 * DEG,       # incidence above the shock-free (ideal) angle at which a cambered plate stalls
    e_stall_flat=9.0 * DEG,   # the same for a flat plate
    d_stall=3.0 * DEG,        # e-folding angle of the drop onto the separated-flow curve
    stall_delay=0.0,   # rotational lift augmentation, fraction of Cl_max added where 3 (c/r)^2 >= 1
    e_lo=2.0 * DEG,    # the camber effect collapses between e_lo/2 and 3 e_lo/2 beyond the shock-free angle
    col_shift=0.0,     # shift of that onset, used by the sensitivity study (positive = later)
    c_inv=0.35,        # lift plateau of a strongly cambered plate once its camber has stopped working
    m1=4.0 * DEG, m2=9.0 * DEG, g2=0.30,   # the plateau holds to m1, falls to g2 of itself at m2 (chord incidence)
    k_bluff=0.70,      # fraction of the flat-plate separated normal force kept in that state
    h_full=0.06,       # concavity depth / chord from which the collapse is complete
    cd_f=0.018,        # flat-plate minimum drag at Re = 1e5; scales with Re^-0.5
    c_h=4.0,           # camber form drag = c_h * (camber/chord)^2
    k_d=3.0,           # drag rise with incidence from the ideal angle, per rad^2 (lost leading-edge suction)
    c_dinv=0.06,       # extra drag in the collapsed state
    cd_scale=1.0,
    c90=1.98,          # drag of a 2-D flat plate normal to the flow
)

# ----------------------------------------------------------------------------------------------------------
# Published low-Reynolds-number plate data used to set and check the section model.
# All values were read off the published figures by eye (about +-0.03 in Cl, +-0.01 in Cd, +-0.3 deg).
# ----------------------------------------------------------------------------------------------------------
REF_DATA = [
    dict(name="Bruining 1979 (TU Delft LR-281, Fig. 4 / Table 2): 10 % circular arc, Re 60 000",
         short="10 % arc, Re 6e4 (Bruining 1979)", camber=0.10, pmax=0.5, Re=6.0e4,
         alpha=[-2.4, 0, 4.1, 5.8, 8, 10.2, 12.1, 14, 16, 18, 20, 25, 30, 35, 40, 50, 60, 70, 80, 90],
         cl=[-0.22, 0.68, 0.86, 0.99, 1.39, 1.45, 1.48, 1.42, 1.21, 1.19, 1.20, 1.21, 1.37, 1.40, 1.41, 1.27, 0.95,
             0.66, 0.33, 0.0],
         cd=[0.074, 0.083, 0.088, 0.10, 0.093, 0.11, 0.147, 0.235, 0.31, 0.36, 0.42, 0.54, 0.76, 0.95, 1.16, 1.49,
             1.64, 1.81, 1.94, 1.95]),
    dict(name="Balla & Vad 2022 (AIAA J., Fig. 4a): 7.1 % circular arc, t/c 3 %, Re 40 000",
         short="7.1 % arc, Re 4e4 (Balla & Vad 2022)", camber=0.071, pmax=0.5, Re=4.0e4,
         alpha=[1.1, 2.9, 4.6, 6.4, 8.2], cl=[0.58, 0.78, 0.95, 1.09, 1.21],
         cd=[0.054, 0.060, 0.070, 0.088, 0.108]),
    dict(name="Balla & Vad 2022 (AIAA J., Fig. 4a): 4.7 % circular arc, t/c 3 %, Re 40 000",
         short="4.7 % arc, Re 4e4 (Balla & Vad 2022)", camber=0.047, pmax=0.5, Re=4.0e4,
         alpha=[1.3, 3.1, 4.9, 6.7, 8.5], cl=[0.45, 0.60, 0.75, 0.86, 0.97],
         cd=[0.030, 0.036, 0.056, 0.083, 0.120]),
    dict(name="Mueller 1999 (as replotted by Balla & Vad 2022, Fig. 4b): 4 % circular arc, Re 60 000",
         short="4 % arc, Re 6e4 (Mueller 1999)", camber=0.04, pmax=0.5, Re=6.0e4,
         alpha=[0, 2, 4, 5, 6, 8, 10], cl=[0.31, 0.50, 0.67, 0.81, 0.90, 0.99, 1.05],
         cd=[0.038, 0.040, 0.042, 0.050, 0.057, 0.086, 0.118]),
    dict(name="Schmitz 1942 (as replotted by Balla & Vad 2022, Fig. 4a): Goe 417a, 6 % camber at 40 % chord, "
              "Re 42 000",
         short="6 % plate Goe 417a, Re 4.2e4 (Schmitz 1942)", camber=0.06, pmax=0.4, Re=4.2e4,
         alpha=[0, 2, 4, 6, 8], cl=[0.37, 0.63, 0.85, 1.00, 1.05], cd=[0.033, 0.022, 0.025, 0.042, 0.080]),
]


def balla_vad_cl(alpha_deg, h_pct, Re):
    """Lift model of Balla & Vad (2022), Eq. 10-12 with Tables 3 and 4.  Valid for circular-arc plates,
    camber 0-8 %, alpha 0-8 deg, Re 4e4-1.4e5.  (I could not reproduce their drag table from the text layer of
    the PDF, so drag is taken from their Fig. 4 instead.)"""
    A = np.array([[7.25e-3, 1.45e-1, -5.76e-3], [7.16e-2, -2.58e-2, 2.28e-3], [6.39e-4, 3.74e-3, -3.59e-4]])
    Bm = np.array([[-3.07e-7, 3.62e-7, -3.59e-8], [-8.72e-8, 6.53e-9, 1.00e-8], [5.23e-8, -9.12e-9, -8.08e-10]])
    bp = sum(A[j, i] * h_pct ** j * alpha_deg ** i for i in range(3) for j in range(3))
    sl = sum(Bm[j, i] * h_pct ** j * alpha_deg ** i for i in range(3) for j in range(3))
    return bp - sl * (1e5 - Re)


# ----------------------------------------------------------------------------------------------------------
# Geometry
# ----------------------------------------------------------------------------------------------------------
class Geometry:
    """Radial interpolation of the json sections.  camber_scale and pitch_offset_deg are for the sensitivity
    study.  Outside the first / last station pitch and camber shape are held; the chord is held toward the hub
    and taken to zero at the tip radius with a square-root (rounded-tip) law."""

    def __init__(self, path=SECTIONS, camber_scale=1.0, pitch_offset_deg=0.0):
        d = json.load(open(path))
        self.B = int(d["n_blades"])
        self.r_hub = d["r_hub_wall"] * 1e-3
        self.r_tip = d["r_tip"] * 1e-3
        S = d["sections"]
        assert all(s["low_edge_is"] == "cw" for s in S), "sign logic below assumes low edge = clockwise edge"
        self.rs = np.array([s["r"] for s in S]) * 1e-3
        self.xc = np.array(S[0]["camber_x_c"])
        self._c = PchipInterpolator(self.rs, np.array([s["chord"] for s in S]) * 1e-3)
        self._p = PchipInterpolator(self.rs, np.array([s["pitch_deg"] for s in S]) * DEG)
        self._y = PchipInterpolator(self.rs, np.array([s["camber_y_c"] for s in S]), axis=0)
        self.camber_scale = camber_scale
        self.pitch_offset = pitch_offset_deg * DEG

    def chord(self, r):
        rc = min(max(r, self.rs[0]), self.rs[-1])
        c = float(self._c(rc))
        if r > self.rs[-1]:
            c *= math.sqrt(max(self.r_tip - r, 0.0) / (self.r_tip - self.rs[-1]))
        return c

    def pitch(self, r):
        return float(self._p(min(max(r, self.rs[0]), self.rs[-1]))) + self.pitch_offset

    def camber(self, r):
        return self._y(min(max(r, self.rs[0]), self.rs[-1])) * self.camber_scale

    def airfoil_frame(self, r, direction):
        """(xi, eta): xi from the leading edge, eta toward the suction side, both in chords."""
        y = self.camber(r)
        if direction == "CCW":
            return (1.0 - self.xc)[::-1].copy(), y[::-1].copy()
        if direction == "CW":
            return self.xc.copy(), -y
        raise ValueError(direction)


# ----------------------------------------------------------------------------------------------------------
# Inviscid section theory: Glauert integrals (isolated, linear) and lumped vortices in cascade
# ----------------------------------------------------------------------------------------------------------
def glauert(xi, eta, n=4001):
    """Thin-airfoil theory.  Returns (alpha_zero_lift, alpha_ideal) in rad.
    alpha_0 = -(1/pi) int_0^pi (d eta/d xi)(cos t - 1) dt,   alpha_ideal = (1/pi) int_0^pi (d eta/d xi) dt,
    with xi = (1 - cos t)/2."""
    t = np.linspace(0.0, math.pi, n)
    slope = CubicSpline(xi, eta)(0.5 * (1 - np.cos(t)), 1)
    a0 = -_trapz(slope * (np.cos(t) - 1.0), t) / math.pi
    ai = _trapz(slope, t) / math.pi
    return a0, ai


def cascade_lvm(xi, eta, beta=None, s_over_c=None, n=120):
    """Lumped-vortex solution of the thin camber line, isolated (s_over_c None) or in an infinite cascade.

    Airfoil frame, chord = 1 on the x axis, onset flow = vector-mean velocity at the angle alpha above the chord,
    neighbours along (cos beta, sin beta) at the spacing s.  A row of clockwise vortices G at z0 + k s e^{i beta}
    induces  u - i v = i G / (2 s e^{i beta}) * cot(pi (z - z0) / (s e^{i beta})),  which is antisymmetric far up-
    and downstream, so the onset flow is the vector mean and the lift per blade is rho W_mean G.
    Vortex at 1/4 and collocation at 3/4 of each of n cosine-spaced panels on the true camber line (no small-angle
    assumption).  Because the problem is linear in the onset velocity, Cl = a sin(alpha - alpha_0) exactly.

    Returns (a, alpha_0, alpha_ideal): lift slope per rad, zero-lift angle, and the angle at which the
    leading-edge panel carries no load (shock-free entry)."""
    t = np.linspace(0.0, math.pi, n + 1)
    xn = 0.5 * (1 - np.cos(t))
    zn = xn + 1j * CubicSpline(xi, eta)(xn)
    dz = np.diff(zn)
    zv, zc = zn[:-1] + 0.25 * dz, zn[:-1] + 0.75 * dz
    nrm = 1j * dz / np.abs(dz)
    D = zc[:, None] - zv[None, :]
    if s_over_c is None:
        wk = 1j / (2 * math.pi * D)
    else:
        e = np.exp(1j * beta)
        wk = 1j / (2 * s_over_c * e) / np.tan(math.pi * D / (s_over_c * e))
    A = np.real(wk * nrm[:, None])
    gx = np.linalg.solve(A, -nrm.real)        # onset along the chord
    gy = np.linalg.solve(A, -nrm.imag)        # onset normal to the chord
    clc, cls = 2 * gx.sum(), 2 * gy.sum()
    return math.hypot(clc, cls), math.atan2(-clc, cls), math.atan2(-gx[0], gy[0])


def arc_camber(h, pmax=0.5, n=41):
    """Circular arc (pmax = 0.5) or a two-parabola line with the maximum at pmax."""
    x = np.linspace(0, 1, n)
    if abs(pmax - 0.5) < 1e-9:
        if h < 1e-9:
            return x, 0 * x
        R = (0.25 + h * h) / (2 * h)
        return x, np.sqrt(R * R - (x - 0.5) ** 2) - (R - h)
    y = np.where(x < pmax, h / pmax ** 2 * (2 * pmax * x - x * x),
                 h / (1 - pmax) ** 2 * (1 - 2 * pmax + 2 * pmax * x - x * x))
    return x, y


# ----------------------------------------------------------------------------------------------------------
# Viscous section model for thin plates at Re 2e4 - 1e5
# ----------------------------------------------------------------------------------------------------------
def cn_flat(a, c90):
    """Normal-force coefficient of a 2-D flat plate in separated flow (Hoerner; Lindenburg 2003)."""
    s = np.sin(np.abs(a))
    return np.sign(a) * c90 * s / (0.56 + 0.44 * s)


def smoothmin(x, m, p=6.0):
    x = np.maximum(x, 1e-9)
    return (x ** -p + m ** -p) ** (-1.0 / p)


def section_polar(alpha, sec, Re, P, c_over_r=0.0):
    """Cl, Cd of a thin cambered plate at the angle of attack alpha (rad, array) of its chord.

    sec holds the inviscid numbers of the section in its cascade, a (lift slope), a0 (zero-lift angle), ai (ideal,
    shock-free angle), and four shape numbers in chords: h (largest camber offset of either sign), h_eq (signed
    camber of the circular arc with the same thin-airfoil zero-lift angle), hook_p (depth of the concavity on the
    pressure side = largest positive offset) and hook_s (the same on the suction side = largest negative offset).

    Viscous model.  The plate lifts like one with eta_0 times its camber: zero-lift angle eta_0 a0, shock-free
    angle eta_0 ai, slope eta_a a.  With e = alpha - eta_0 ai (incidence above the shock-free angle):

      attached     Cl = eta_a a sin(alpha - eta_0 a0), limited smoothly by Cl_max (both signs);
      |e| > e_st   thin-plate stall: over a few degrees the lift goes to the flat-plate separated normal force
                   taken at (alpha - a0);
      collapse     when the leading-edge separation falls into a concave side (e < 0 with a pressure-side
                   concavity, the circular arc at negative incidence; or e > 0 with a nose bent toward the suction
                   side), the camber stops working within e_lo and the plate lifts like a poor flat plate along
                   its chord line: Cl = sign(alpha) max(min(eta_a a sin|alpha|, c_inv g(|alpha|)), k_bluff Cn_fp).

    The function is odd under (alpha, camber) -> (-alpha, -camber), so no separate treatment of negative camber
    is needed."""
    alpha = np.asarray(alpha, float)
    Re = np.maximum(np.asarray(Re, float), 3e3)
    a, a0, h = sec["a"], sec["a0"], sec["h"]
    a0v, aiv = P["eta_0"] * a0, P["eta_0"] * sec["ai"]
    c90 = P["c90"]
    wh = min(1.0, h / P["h_full"])
    cd_base = P["cd_f"] * np.sqrt(1e5 / Re) + P["c_h"] * h * h
    boost = 1.0 + P["stall_delay"] * min(1.0, 3.0 * c_over_r ** 2)
    clmax_p = max(min(P["clmax0"] + P["clmax_h"] * sec["h_eq"], P["clmax_cap"]), 0.3) * boost + P["dclmax"]
    clmax_n = max(min(P["clmax0"] - P["clmax_h"] * sec["h_eq"], P["clmax_cap"]), 0.3) * boost + P["dclmax"]
    clmax_p, clmax_n = max(clmax_p, 0.2), max(clmax_n, 0.2)
    e_st = P["e_stall_flat"] + (P["e_stall"] - P["e_stall_flat"]) * wh
    d = P["d_stall"]

    def cl_pre(al):
        att = P["eta_a"] * a * np.sin(al - a0v)
        return np.where(att >= 0, smoothmin(att, clmax_p), -smoothmin(-att, clmax_n))

    def cl_sep(al):
        return cn_flat(al - a0, c90) * np.cos(al)

    def cd_pre(al):
        return cd_base + P["k_d"] * (al - aiv) ** 2

    def cd_sep(al):
        return cd_base + np.abs(cn_flat(al - a0, c90) * np.sin(al))

    e = alpha - aiv
    a_sp, a_sn = aiv + e_st, aiv - e_st
    wp = np.exp(-np.maximum(alpha - a_sp, 0.0) / d)
    wn = np.exp(-np.maximum(a_sn - alpha, 0.0) / d)
    cl_up = np.where(alpha > a_sp, cl_sep(alpha) + (cl_pre(a_sp) - cl_sep(a_sp)) * wp,
                     np.where(alpha < a_sn, cl_sep(alpha) + (cl_pre(a_sn) - cl_sep(a_sn)) * wn, cl_pre(alpha)))
    cd_up = np.where(alpha > a_sp, cd_sep(alpha) + np.maximum(0.0, cd_pre(a_sp) - cd_sep(a_sp)) * wp,
                     np.where(alpha < a_sn, cd_sep(alpha) + np.maximum(0.0, cd_pre(a_sn) - cd_sep(a_sn)) * wn,
                              cd_pre(alpha)))

    # collapse of the camber effect
    lo = 0.5 * P["e_lo"] + P["col_shift"]
    w_c = (np.clip((-e - lo) / P["e_lo"], 0.0, 1.0) * min(1.0, sec["hook_p"] / P["h_full"])
           + np.clip((e - lo) / P["e_lo"], 0.0, 1.0) * min(1.0, sec["hook_s"] / P["h_full"]))
    aa = np.abs(alpha)
    g = np.where(aa <= P["m1"], 1.0,
                 np.where(aa >= P["m2"], P["g2"], 1.0 + (P["g2"] - 1.0) * (aa - P["m1"]) / (P["m2"] - P["m1"])))
    cl_col = np.sign(alpha) * np.maximum(np.minimum(P["eta_a"] * a * np.sin(aa), P["c_inv"] * g),
                                         P["k_bluff"] * np.abs(cn_flat(aa, c90)) * np.cos(aa))
    cd_col = cd_base + P["c_dinv"] + np.abs(cn_flat(alpha, c90) * np.sin(alpha))

    cl = (1 - w_c) * cl_up + w_c * cl_col
    cd = ((1 - w_c) * cd_up + w_c * cd_col) * P["cd_scale"]
    return cl, cd


def section_regime(alpha, sec, P):
    """(stalled, collapsed) flags of the model above at one angle of attack."""
    aiv = P["eta_0"] * sec["ai"]
    e = alpha - aiv
    e_st = P["e_stall_flat"] + (P["e_stall"] - P["e_stall_flat"]) * min(1.0, sec["h"] / P["h_full"])
    lo = 0.5 * P["e_lo"] + P["col_shift"]
    w_c = (min(max((-e - lo) / P["e_lo"], 0.0), 1.0) * min(1.0, sec["hook_p"] / P["h_full"])
           + min(max((e - lo) / P["e_lo"], 0.0), 1.0) * min(1.0, sec["hook_s"] / P["h_full"]))
    return bool(abs(e) > e_st and w_c < 0.5), bool(w_c >= 0.5), e


# ----------------------------------------------------------------------------------------------------------
# Strips
# ----------------------------------------------------------------------------------------------------------
def build_strips(geom, direction, n=N_STRIPS, cascade=True):
    edges = np.linspace(geom.r_hub, geom.r_tip, n + 1)
    strips = []
    for i in range(n):
        r = 0.5 * (edges[i] + edges[i + 1])
        c, beta = geom.chord(r), geom.pitch(r)
        xi, eta = geom.airfoil_frame(r, direction)
        a0g, aig = glauert(xi, eta)
        a_iso, a0_iso, ai_iso = cascade_lvm(xi, eta)
        s_over_c = 2 * math.pi * r / geom.B / c
        a_c, a0_c, ai_c = cascade_lvm(xi, eta, beta, s_over_c)
        use = (a_c, a0_c, ai_c) if cascade else (a_iso, a0_iso, ai_iso)
        strips.append(dict(r=r, dr=edges[i + 1] - edges[i], c=c, beta=beta, sigma=1.0 / s_over_c,
                           h=float(np.max(np.abs(eta))), hook_p=float(max(np.max(eta), 0.0)),
                           hook_s=float(max(-np.min(eta), 0.0)), h_eq=0.5 * math.tan(-a0g),
                           a=use[0], a0=use[1], ai=use[2],
                           a0_glauert=a0g, ai_glauert=aig, a_iso=a_iso, a0_iso=a0_iso, ai_iso=ai_iso,
                           a_casc=a_c, a0_casc=a0_c, ai_casc=ai_c))
    return strips


# ----------------------------------------------------------------------------------------------------------
# BEMT
# ----------------------------------------------------------------------------------------------------------
def case_def(case, sigma_d=None, tiploss=1.0, gap_ratio=0.0, k_inlet=0.0, swirl_pressure=None):
    """Momentum closure.  On every annulus

        dp_rotor / rho = kp * v_a^2 - S,      kp = (1 / sigma_d^2 + k_inlet) / 2,

    with sigma_d = (area of the stream tube far downstream) / (its area at the rotor) = v_a / v_jet.

    Derivation (both cases).  Upstream the air starts at rest at p0:  p1 = p0 - rho v_a^2 / 2  (k_inlet adds an
    inlet loss in velocity heads).  Downstream of the rotor Bernoulli holds along the stream tube to the far jet,
    where the axial velocity is v_a / sigma_d, the swirl has grown to v_th / sqrt(sigma_d) (angular momentum) and
    the static pressure is p0 minus the radial-equilibrium deficit of the swirl.  That gives kp above and

        S = I / sigma_d - (v_th^2 / 2) (1 / sigma_d - 1),     I(r) = integral_r^R_tip  v_th^2 / r  dr

    (v_th = swirl just behind the rotor).  This is pure energy conservation; what momentum conservation adds is
    the value of sigma_d:

    open  free rotor: no wall, so the blade thrust equals the jet momentum, rho v_a A (v_a / sigma_d) =
          rho v_a^2 A / (2 sigma_d^2), i.e. sigma_d = 1/2, kp = 2, far-wake velocity = 2 v_a.  S is dropped
          (standard blade-element momentum theory; swirl_pressure=True switches it on for the sensitivity study).
    ring  opening in a wall between two half-spaces at the same pressure.  Now  jet momentum = blade thrust +
          suction on the upstream face of the wall, so  blade thrust / jet momentum = 1 / (2 sigma_d):
            sigma_d = 1     closure A, duct-like.  The jet does not contract; half of its momentum is wall / lip
                            suction.  Needs the flow to be guided by the ring and an inlet that can carry the suction.
            sigma_d = 0.61  a uniformly loaded disc that fills a sharp-edged opening.  Exactly the flow through a
                            sharp-edged orifice (see report), Cc = 0.61; 18 % of the jet momentum is wall suction.
            sigma_d = 0.5   free propeller; the wall does nothing.
          Best estimate for the short sharp-edged ring with an 8.9 mm tip gap: SIGMA_HOLE = 0.65 (closure B).
          S is kept for closure A (radial equilibrium of the swirling jet at the exit of a ducted rotor, the usual
          practice for rotor-only fans) and dropped for sigma_d < 1 so that closure B with sigma_d = 1/2 is exactly
          the free rotor; swirl_pressure=True / False overrides this (sensitivity study).
          tiploss scales the Prandtl tip loss, gap_ratio is the mean velocity in the tip gap as a fraction of the
          mean velocity in the bladed annulus (negative = back-flow)."""
    if case == "open":
        sw = False if swirl_pressure is None else swirl_pressure
        return dict(case=case, sigma_d=0.5, kp=2.0, tiploss=1.0, gap_ratio=0.0, swirl_pressure=sw, far_factor=2.0)
    if case == "ring":
        sd = SIGMA_HOLE if sigma_d is None else sigma_d
        sw = (sd > 0.999) if swirl_pressure is None else swirl_pressure
        return dict(case=case, sigma_d=sd, kp=0.5 * (1.0 / sd ** 2 + k_inlet), tiploss=tiploss,
                    gap_ratio=gap_ratio, swirl_pressure=sw, far_factor=1.0 / sd)
    raise ValueError(case)


def _strip_eval(phi, st, U, B, r_tip, cd, P, dpsw_rho):
    """State of one annulus for a trial inflow angle phi (array).  The swirl equation is solved in closed form
    for the relative speed W; the returned residual R is the axial equation (blade thrust minus momentum)."""
    r, c, sigma = st["r"], st["c"], st["sigma"]
    sp, cp = np.sin(phi), np.cos(phi)
    alpha = st["beta"] - phi
    f = 0.5 * B * (r_tip - r) / (r * sp)
    F = 1.0 - cd["tiploss"] * (1.0 - (2 / math.pi) * np.arccos(np.exp(-np.minimum(f, 40.0))))
    F = np.maximum(F, 1e-4)
    W = U * cp
    for _ in range(4):
        Re = np.maximum(W, 0.05) * c / NU
        Cl, Cd = section_polar(alpha, st, Re, P, c / r)
        Cn, Ct = Cl * cp - Cd * sp, Cl * sp + Cd * cp
        den = 0.5 * sigma * Ct + 2 * F * sp * cp
        W = np.where(den > 1e-6, 2 * F * U * sp / np.where(den > 1e-6, den, 1.0), np.nan)
    va, vt = W * sp, U - W * cp
    sd = cd["sigma_d"]
    S = (dpsw_rho / sd - 0.5 * F * (2 * vt) ** 2 * (1.0 / sd - 1.0)) if cd["swirl_pressure"] else 0.0
    R = 0.5 * sigma * W ** 2 * Cn - F * (cd["kp"] * va ** 2 - S)
    return R, dict(phi=phi, alpha=alpha, F=F, W=W, va=va, vt=vt, Cl=Cl, Cd=Cd, Cn=Cn, Ct=Ct, Re=W * c / NU,
                   S=S + 0.0 * va)


def run_bemt(geom, strips, cd, P, rpm=RPM0, root="high"):
    """Solve all annuli (tip to hub, because the swirl pressure term of the ring case is integrated inward)."""
    B, r_tip = geom.B, geom.r_tip
    omega = rpm * 2 * math.pi / 60
    phis = np.arange(0.2, 88.0, 0.2) * DEG
    rows, dpsw_rho, multi = [None] * len(strips), 0.0, 0
    for i in reversed(range(len(strips))):
        st = strips[i]
        U = omega * st["r"]
        R, _ = _strip_eval(phis, st, U, B, r_tip, cd, P, dpsw_rho)
        ok = np.isfinite(R)
        idx = [k for k in range(len(phis) - 1) if ok[k] and ok[k + 1] and R[k] > 0 >= R[k + 1]]
        if not idx:
            # no operating point with positive thrust: the annulus is taken as idle (no blade force, no flow)
            rows[i] = dict(r=st["r"], dr=st["dr"], c=st["c"], beta=st["beta"], sigma=st["sigma"], phi=np.nan,
                           alpha=np.nan, e=np.nan, F=0.0, W=U, va=0.0, vt=0.0, Cl=0.0, Cd=0.0, Cn=0.0, Ct=0.0,
                           Re=U * st["c"] / NU, S=0.0, n_roots=0, dT=0.0, dM=0.0, dD=0.0, DF=np.nan,
                           deHaller=np.nan,
                           stalled=False, against_camber=False)
            continue
        multi += len(idx) > 1
        k = idx[-1] if root == "high" else idx[0]
        fun = lambda p: float(_strip_eval(np.array([p]), st, U, B, r_tip, cd, P, dpsw_rho)[0][0])
        ph = brentq(fun, phis[k], phis[k + 1], xtol=1e-7)
        _, s = _strip_eval(np.array([ph]), st, U, B, r_tip, cd, P, dpsw_rho)
        s = {key: float(v[0]) for key, v in s.items()}
        q = 0.5 * RHO * s["W"] ** 2 * st["c"] * B
        W1 = math.hypot(s["va"], U)
        W2 = math.hypot(s["va"], U - 2 * s["vt"])
        stalled, collapsed, e = section_regime(s["alpha"], st, P)
        rows[i] = dict(r=st["r"], dr=st["dr"], c=st["c"], beta=st["beta"], sigma=st["sigma"], e=e,
                       n_roots=len(idx), dT=q * s["Cn"], dM=q * s["Ct"] * st["r"], dD=q * s["Cd"] * s["W"],
                       DF=1 - W2 / W1 + 2 * s["vt"] / (2 * st["sigma"] * W1), deHaller=W2 / W1,
                       stalled=stalled, against_camber=collapsed, **s)
        if cd["swirl_pressure"]:
            dpsw_rho += s["F"] * (2 * s["vt"]) ** 2 / st["r"] * st["dr"]
    a = {k: np.array([row[k] for row in rows], float) for k in rows[0]}
    dA = 2 * math.pi * a["r"] * a["dr"]
    A_ann = math.pi * (r_tip ** 2 - geom.r_hub ** 2)
    Q_blade = float(np.sum(a["F"] * a["va"] * dA))
    Q_gap = cd["gap_ratio"] * Q_blade / A_ann * math.pi * (R_RING ** 2 - r_tip ** 2)
    Q = Q_blade + Q_gap
    T = float(np.sum(a["dT"] * a["dr"]))
    M = float(np.sum(a["dM"] * a["dr"]))
    Pshaft = omega * M
    far, sd = cd["far_factor"], cd["sigma_d"]
    # far jet: axial velocity far * v_a, swirl v_th / sqrt(sigma_d); the fluxes below are those of the far jet
    jet_mom = float(np.sum(RHO * a["F"] * a["va"] * (far * a["va"]) * dA))
    ke_axial = float(np.sum(0.5 * RHO * a["F"] * a["va"] * (far * a["va"]) ** 2 * dA))
    ke_swirl = float(np.sum(0.5 * RHO * a["F"] * a["va"] * (2 * a["vt"]) ** 2 * dA))       # just behind the rotor
    # energy audit: shaft power = flow * (static rise + swirl head) + profile loss, strip by strip
    dp = RHO * (cd["kp"] * a["va"] ** 2 - a["S"])
    p_flow = float(np.sum(a["F"] * a["va"] * dA * (dp + 0.5 * RHO * (2 * a["vt"]) ** 2)))
    p_profile = float(np.sum(a["dD"] * a["dr"]))
    # momentum audit: thrust from the pressure rise the momentum equation asked for, against the blade forces
    T_mom = float(np.sum(a["F"] * dp * dA))
    U_tip = omega * r_tip
    return dict(Q=Q, Q_blade=Q_blade, Q_gap=Q_gap, cfm=Q * CFM, thrust=T, torque=M, power=Pshaft,
                sigma_d=sd, kp=cd["kp"], jet_momentum=jet_mom, thrust_over_jet_momentum=T / jet_mom if jet_mom else 0.0,
                wall_suction=jet_mom - T, ke_axial=ke_axial, ke_swirl=ke_swirl,
                power_to_flow=p_flow, power_profile_loss=p_profile,
                energy_residual=(Pshaft - p_flow - p_profile) / Pshaft if Pshaft > 0 else float("nan"),
                momentum_residual=(T - T_mom) / T if T > 0 else float("nan"),
                eff_total=p_flow / Pshaft if Pshaft > 0 else float("nan"),
                eff_axial=ke_axial / Pshaft if Pshaft > 0 else float("nan"),
                v_mean=Q_blade / A_ann, flow_coeff=Q_blade / A_ann / U_tip,
                flow_number=Q / (rpm / 60 * (2 * r_tip) ** 3), strips_multi_root=int(multi),
                strips_idle=int(np.sum(a["n_roots"] == 0)),
                span_fraction_stalled=float(np.sum(a["stalled"] * a["dr"]) / np.sum(a["dr"])),
                span_fraction_against_camber=float(np.sum(a["against_camber"] * a["dr"]) / np.sum(a["dr"])),
                radial=a)


# ----------------------------------------------------------------------------------------------------------
# Sensitivity study
# ----------------------------------------------------------------------------------------------------------
CASE_KW = {"ring": {}, "ring_duct": dict(sigma_d=SIGMA_DUCT), "open": {}}      # base closure of each case key
SECTION_GROUPS = ("camber", "pitch", "lift slope", "camber effectiveness", "stall limits", "collapse onset",
                  "against-camber lift", "drag", "cascade correction")


def variations(key):
    """(group, label, geometry kwargs, section-parameter changes, case kwargs, rpm factor, cascade flag).
    'group' collects the two signs of one uncertainty; within a group the largest rise and the largest fall
    of Q are kept, and groups are combined by root-sum-square.  key: 'ring' (closure B), 'ring_duct' (closure A)
    or 'open'."""
    V = [
        ("camber", "camber +15 %", dict(camber_scale=1.15), {}, {}, 1.0, True),
        ("camber", "camber -15 %", dict(camber_scale=0.85), {}, {}, 1.0, True),
        ("pitch", "pitch +1 deg", dict(pitch_offset_deg=1.0), {}, {}, 1.0, True),
        ("pitch", "pitch -1 deg", dict(pitch_offset_deg=-1.0), {}, {}, 1.0, True),
        ("lift slope", "lift slope factor 1.00 (inviscid)", {}, dict(eta_a=1.00), {}, 1.0, True),
        ("lift slope", "lift slope factor 0.80", {}, dict(eta_a=0.80), {}, 1.0, True),
        ("camber effectiveness", "zero-lift-angle factor 0.72", {}, dict(eta_0=0.72), {}, 1.0, True),
        ("camber effectiveness", "zero-lift-angle factor 0.45", {}, dict(eta_0=0.45), {}, 1.0, True),
        ("stall limits", "Cl_max +0.2, stall 3 deg later, rotational stall delay +30 %", {},
         dict(dclmax=0.2, e_stall=14 * DEG, e_stall_flat=12 * DEG, stall_delay=0.3), {}, 1.0, True),
        ("stall limits", "Cl_max -0.2, stall 2.5 deg earlier", {},
         dict(dclmax=-0.2, e_stall=8.5 * DEG, e_stall_flat=6.5 * DEG), {}, 1.0, True),
        ("collapse onset", "camber collapse 2 deg later", {}, dict(col_shift=2 * DEG), {}, 1.0, True),
        ("collapse onset", "camber collapse 2 deg earlier", {}, dict(col_shift=-2 * DEG), {}, 1.0, True),
        ("against-camber lift", "against-camber lift high (plateau 0.50, 100 % of flat plate)", {},
         dict(c_inv=0.50, k_bluff=1.0, g2=0.6), {}, 1.0, True),
        ("against-camber lift", "against-camber lift low (plateau 0.20, 40 % of flat plate)", {},
         dict(c_inv=0.20, k_bluff=0.4, g2=0.15), {}, 1.0, True),
        ("drag", "drag x 0.6", {}, dict(cd_scale=0.6), {}, 1.0, True),
        ("drag", "drag x 1.5", {}, dict(cd_scale=1.5), {}, 1.0, True),
        ("cascade correction", "no cascade correction (isolated-plate slope and angles)", {}, {}, {}, 1.0, False),
        ("rpm", "rpm +5 %", {}, {}, {}, 1.05, True),
        ("rpm", "rpm -5 %", {}, {}, {}, 0.95, True),
    ]
    gap = [
        ("tip gap", "tip loss halved and the gap carries 30 % of the mean velocity forward", {}, {},
         dict(tiploss=0.5, gap_ratio=0.3), 1.0, True),
        ("tip gap", "30 % of the mean velocity flows back through the gap", {}, {}, dict(gap_ratio=-0.3), 1.0, True),
    ]
    if key == "ring":
        V += [
            ("closure (jet contraction)", "sigma_d = %.2f (disc sealed to the ring, orifice analogy)" % SIGMA_HOLE_HIGH,
             {}, {}, dict(sigma_d=SIGMA_HOLE_HIGH), 1.0, True),
            ("closure (jet contraction)", "sigma_d = %.2f (free propeller, no help from the wall)" % SIGMA_HOLE_LOW,
             {}, {}, dict(sigma_d=SIGMA_HOLE_LOW), 1.0, True),
        ] + gap + [
            ("swirl pressure", "swirl terms of the contracting jet included", {}, {}, dict(swirl_pressure=True), 1.0,
             True),
        ]
    elif key == "ring_duct":
        V += gap + [
            ("inlet loss", "sharp-edged inlet, loss 0.5 velocity heads", {}, {}, dict(k_inlet=0.5), 1.0, True),
            ("swirl pressure", "no swirl pressure term at the outlet", {}, {}, dict(swirl_pressure=False), 1.0, True),
        ]
    elif key == "open":
        V += [("swirl pressure", "swirl terms of the contracting wake included (general momentum theory)", {}, {},
               dict(swirl_pressure=True), 1.0, True)]
    return V


def solve(key, direction, geom_kw=None, par=None, case_kw=None, rpm_factor=1.0, cascade=True, root="high",
          n=N_STRIPS, _cache={}):
    """key: 'ring' (closure B), 'ring_duct' (closure A) or 'open'."""
    geom_kw, par = geom_kw or {}, par or {}
    case_kw = dict(CASE_KW[key], **(case_kw or {}))
    ckey = (direction, tuple(sorted(geom_kw.items())), cascade, n)
    if ckey not in _cache:
        g = Geometry(**geom_kw)
        _cache[ckey] = (g, build_strips(g, direction, n=n, cascade=cascade))
    g, strips = _cache[ckey]
    P = dict(P0, **par)
    return run_bemt(g, strips, case_def(key.split("_")[0], **case_kw), P, RPM0 * rpm_factor, root=root), g, strips


def sensitivity(key, direction, base):
    """One-at-a-time variations.  A variation in which more than 10 % of the strips find no operating point is
    marked invalid (the momentum model has broken down, see report) and left out of the bands."""
    rows, groups = [], {}
    for group, label, gk, pk, ck, rf, casc in variations(key):
        res, _, _ = solve(key, direction, gk, pk, ck, rf, casc)
        dq = res["Q"] - base["Q"]
        valid = res["strips_idle"] <= 0.1 * N_STRIPS
        rows.append(dict(group=group, label=label, Q=res["Q"], cfm=res["cfm"], dQ=dq, dQ_pct=100 * dq / base["Q"],
                         power=res["power"], thrust=res["thrust"], valid=valid, strips_idle=res["strips_idle"],
                         strips_multi_root=res["strips_multi_root"]))
        if valid:
            lo, hi = groups.get(group, (0.0, 0.0))
            groups[group] = (min(lo, dq), max(hi, dq))

    def band(names):
        lo = base["Q"] - math.sqrt(sum(v[0] ** 2 for k, v in groups.items() if k in names))
        hi = base["Q"] + math.sqrt(sum(v[1] ** 2 for k, v in groups.items() if k in names))
        return max(lo, 0.0), hi

    low, high = band(set(groups))
    low_s, high_s = band(set(SECTION_GROUPS))
    return dict(rows=rows, low=low, high=high, low_section=low_s, high_section=high_s,
                groups={k: dict(down=v[0], up=v[1]) for k, v in groups.items()})


# ----------------------------------------------------------------------------------------------------------
# Checks and bounds
# ----------------------------------------------------------------------------------------------------------
def check_lvm():
    """The lumped-vortex cascade routine against exact results."""
    x = np.linspace(0, 1, 41)
    out = []
    a, a0, ai = cascade_lvm(x, 0 * x)
    out.append(dict(test="isolated flat plate: slope / 2 pi", got=a / (2 * math.pi), exact=1.0))
    xa, ya = arc_camber(0.05)
    a, a0, ai = cascade_lvm(xa, ya)
    out.append(dict(test="isolated 5 % circular arc: zero-lift angle (deg)", got=a0 / DEG,
                    exact=-math.degrees(math.atan(0.10))))
    g0, gi = glauert(xa, ya)
    out.append(dict(test="Glauert integral, 5 % circular arc: zero-lift angle (deg), thin-airfoil value -2h",
                    got=g0 / DEG, exact=-math.degrees(0.10)))
    for sc in (1.0, 1.5, 2.5):
        a = cascade_lvm(x, 0 * x, math.pi / 2, sc)[0] / (2 * math.pi)
        out.append(dict(test="flat-plate cascade, chords normal to the row, s/c = %.1f: K" % sc, got=a,
                        exact=2 * sc / math.pi * math.tanh(math.pi / (2 * sc))))
    for sc in (1.5, 2.5):
        a = cascade_lvm(x, 0 * x, 1e-9, sc)[0] / (2 * math.pi)
        out.append(dict(test="flat-plate cascade, chords along the row, s/c = %.1f: K" % sc, got=a,
                        exact=2 * sc / math.pi * math.tan(math.pi / (2 * sc))))
    return out


def polar_check():
    """Section model (isolated) against the published plate data in REF_DATA."""
    out = []
    for d in REF_DATA:
        x, y = arc_camber(d["camber"], d["pmax"])
        a, a0, ai = cascade_lvm(x, y)
        sec = dict(a=a, a0=a0, ai=ai, h=d["camber"], h_eq=d["camber"], hook_p=d["camber"], hook_s=0.0)
        al = np.array(d["alpha"], float)
        cl, cdm = section_polar(al * DEG, sec, d["Re"], P0)
        sel = al <= 14
        out.append(dict(name=d["name"], short=d["short"], alpha=d["alpha"], cl_data=d["cl"], cd_data=d["cd"],
                        cl_model=cl.tolist(), cd_model=cdm.tolist(), a0_thin_deg=a0 / DEG, ai_deg=ai / DEG,
                        rms_cl_upto14=float(np.sqrt(np.mean((cl[sel] - np.array(d["cl"])[sel]) ** 2))),
                        rms_cd_upto14=float(np.sqrt(np.mean((cdm[sel] - np.array(d["cd"])[sel]) ** 2)))))
    return out


def bounds(geom, strips_by_dir, rpm=RPM0):
    """No-load ('screw') flows: the axial speed at which a section carries no lift, v0 = omega r tan(beta - a0)."""
    omega = rpm * 2 * math.pi / 60
    out = {}
    st = strips_by_dir["CCW"]
    r = np.array([s["r"] for s in st]); dr = np.array([s["dr"] for s in st]); beta = np.array([s["beta"] for s in st])
    dA = 2 * math.pi * r * dr
    out["screw_flat_pitch_only"] = float(np.sum(omega * r * np.tan(beta) * dA))
    for d in ("CCW", "CW"):
        a0 = np.array([s["a0_casc"] for s in strips_by_dir[d]])
        ang = np.clip(beta - a0, 0, 80 * DEG)
        out["zero_lift_inviscid_" + d] = float(np.sum(omega * r * np.tan(ang) * dA))
        ang = np.clip(beta - P0["eta_0"] * a0, 0, 80 * DEG)
        out["zero_lift_viscous_" + d] = float(np.sum(omega * r * np.tan(ang) * dA))
    return out


# ----------------------------------------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------------------------------------
def jsonable(o):
    if isinstance(o, dict):
        return {k: jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return [jsonable(v) for v in o.tolist()]
    if isinstance(o, (np.floating, float)):
        return None if not math.isfinite(float(o)) else round(float(o), 6)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def radial_table(rad):
    return dict(r_mm=rad["r"] * 1e3, chord_mm=rad["c"] * 1e3, pitch_deg=rad["beta"] / DEG, solidity=rad["sigma"],
                v_axial_at_blade=rad["va"], v_axial_mean=rad["F"] * rad["va"], v_swirl_out=2 * rad["vt"],
                tip_factor=rad["F"], phi_deg=rad["phi"] / DEG, alpha_deg=rad["alpha"] / DEG,
                alpha_minus_ideal_deg=rad["e"] / DEG, cl=rad["Cl"], cd=rad["Cd"], reynolds=rad["Re"],
                dT_dr=rad["dT"], dM_dr=rad["dM"], diffusion_factor=rad["DF"], de_haller=rad["deHaller"],
                stalled=rad["stalled"], against_camber=rad["against_camber"], n_roots=rad["n_roots"])


CASE_TEXT = {
    "ring": "ring, closure B: propeller in a sharp-edged hole in a wall, jet contracts to sigma_d = %.2f" % SIGMA_HOLE,
    "ring_duct": "ring, closure A: duct-like, jet leaves without contraction (sigma_d = 1)",
    "open": "open: free rotor, far-wake velocity = 2 x velocity at the disc (sigma_d = 1/2)",
}


def main():
    geom = Geometry()
    omega = RPM0 * 2 * math.pi / 60
    A_ann = math.pi * (geom.r_tip ** 2 - geom.r_hub ** 2)
    air = {"CCW": "-Z", "CW": "+Z"}
    thr = {"CCW": "+Z", "CW": "-Z"}
    res = dict(meta=dict(
        rho=RHO, nu=NU, rpm=RPM0, omega=omega, n_blades=geom.B, r_hub=geom.r_hub, r_tip=geom.r_tip,
        r_ring=R_RING, annulus_area=A_ann, gap_area=math.pi * (R_RING ** 2 - geom.r_tip ** 2),
        ring_area=math.pi * R_RING ** 2, disc_area=math.pi * geom.r_tip ** 2,
        tip_speed=omega * geom.r_tip, n_strips=N_STRIPS, cfm_per_m3s=CFM, nD3=RPM0 / 60 * (2 * geom.r_tip) ** 3,
        published_cfm_per_impeller=PUBLISHED_CFM_PER_IMPELLER,
        air_direction=air, rotor_thrust_direction=thr,
        sigma_d=dict(duct=SIGMA_DUCT, hole_best=SIGMA_HOLE, hole_low=SIGMA_HOLE_LOW, hole_high=SIGMA_HOLE_HIGH,
                     open=0.5),
        case_keys=CASE_TEXT),
        section_parameters={k: (v / DEG if k in ("e_stall", "e_stall_flat", "d_stall", "e_lo", "m1", "m2", "col_shift")
                                else v)
                            for k, v in P0.items()},
        section_parameter_note="angles e_stall, e_stall_flat, d_stall, e_lo, m1, m2 are listed in degrees")
    res["checks_lumped_vortex"] = check_lvm()
    res["checks_polars"] = polar_check()

    strips_by_dir = {d: build_strips(geom, d) for d in ("CCW", "CW")}
    res["sections"] = {d: [dict(r_mm=s["r"] * 1e3, chord_mm=s["c"] * 1e3, pitch_deg=s["beta"] / DEG,
                                solidity=s["sigma"], camber=s["h"], K=s["a_casc"] / (2 * math.pi),
                                K_isolated=s["a_iso"] / (2 * math.pi),
                                a0_glauert_deg=s["a0_glauert"] / DEG, a0_isolated_deg=s["a0_iso"] / DEG,
                                a0_cascade_deg=s["a0_casc"] / DEG, a_ideal_glauert_deg=s["ai_glauert"] / DEG,
                                a_ideal_cascade_deg=s["ai_casc"] / DEG) for s in strips_by_dir[d]]
                       for d in ("CCW", "CW")}
    res["bounds"] = bounds(geom, strips_by_dir)

    # ---- main cases
    cases = {}
    for key in ("ring", "ring_duct", "open"):
        for direction in ("CCW", "CW"):
            base, _, _ = solve(key, direction)
            low_root, _, _ = solve(key, direction, root="low")
            fine, _, _ = solve(key, direction, n=2 * N_STRIPS)
            sens = sensitivity(key, direction, base)
            rad = base.pop("radial")
            entry = dict(case=key, description=CASE_TEXT[key], direction=direction, air_moves_toward=air[direction],
                         rotor_thrust_toward=thr[direction], **base,
                         Q_low=sens["low"], Q_high=sens["high"], cfm_low=sens["low"] * CFM,
                         cfm_high=sens["high"] * CFM, Q_low_section_only=sens["low_section"],
                         Q_high_section_only=sens["high_section"], Q_stalled_branch=low_root["Q"],
                         Q_with_twice_the_strips=fine["Q"], sensitivity=sens["rows"],
                         sensitivity_groups=sens["groups"], radial=radial_table(rad))
            cases[key + "_" + direction] = entry
            print("%-9s %-3s  Q = %.4f m3/s = %5.0f CFM  [%4.0f .. %4.0f]   P = %5.2f W   T = %.3f N   "
                  "phi = %.3f   stalled span %.0f %%, against camber %.0f %%" % (
                      key, direction, base["Q"], base["cfm"], sens["low"] * CFM, sens["high"] * CFM, base["power"],
                      base["thrust"], base["flow_coeff"], 100 * base["span_fraction_stalled"],
                      100 * base["span_fraction_against_camber"]))
    res["cases"] = cases

    # ---- the ring case as a function of the closure
    table = []
    variants = [
        ("A  duct-like, no contraction (sigma_d = 1), swirl pressure at the outlet", dict(sigma_d=1.0)),
        ("A' duct-like with a sharp-edged inlet loss of 0.5 velocity heads", dict(sigma_d=1.0, k_inlet=0.5)),
        ("A0 duct-like without swirl pressure term", dict(sigma_d=1.0, swirl_pressure=False)),
        ("B+ disc sealed to the ring (orifice analogy)", dict(sigma_d=SIGMA_HOLE_HIGH)),
        ("   sigma_d = 0.75", dict(sigma_d=0.75)),
        ("B  propeller in a hole, best", dict(sigma_d=SIGMA_HOLE)),
        ("   sigma_d = 0.61 (disc filling a sharp-edged thin-wall opening)", dict(sigma_d=CC_ORIFICE)),
        ("   sigma_d = 0.55", dict(sigma_d=0.55)),
        ("B- free propeller (identical to case open)", dict(sigma_d=SIGMA_HOLE_LOW)),
        ("B  with the swirl terms of the contracting jet", dict(sigma_d=SIGMA_HOLE, swirl_pressure=True)),
        ("N  nozzle-like: no contraction, no tip loss (for the catalogue comparison)",
         dict(sigma_d=1.0, tiploss=0.0)),
    ]
    for label, kw in variants:
        row = dict(label=label, case_kw=kw)
        for direction in ("CCW", "CW"):
            r, _, _ = solve("ring", direction, case_kw=kw)
            row[direction] = dict(Q=r["Q"], cfm=r["cfm"], power=r["power"], thrust=r["thrust"], kp=r["kp"],
                                  sigma_d=r["sigma_d"], jet_momentum=r["jet_momentum"],
                                  thrust_over_jet_momentum=r["thrust_over_jet_momentum"],
                                  flow_number=r["flow_number"], flow_coeff=r["flow_coeff"],
                                  strips_idle=r["strips_idle"], strips_multi_root=r["strips_multi_root"],
                                  energy_residual=r["energy_residual"], momentum_residual=r["momentum_residual"])
        table.append(row)
    res["ring_closures"] = table

    # ---- for orientation: variations outside the sensitivity bands
    ex = []
    for label, gk, pk in (("flat blades (camber set to zero)", dict(camber_scale=0.0), {}),
                          ("camber fully effective (zero-lift-angle factor 1.0)", {}, dict(eta_0=1.0)),
                          ("camber nearly useless (zero-lift-angle factor 0.3)", {}, dict(eta_0=0.3)),
                          ("no camber collapse within 10 deg of the ideal angle", {}, dict(col_shift=10 * DEG))):
        row = dict(label=label)
        for key in ("ring", "ring_duct", "open"):
            for direction in ("CCW", "CW"):
                row[key + "_" + direction] = solve(key, direction, gk, pk)[0]["cfm"]
        ex.append(row)
    res["extremes"] = ex

    json.dump(jsonable(res), open(os.path.join(HERE, "results.json"), "w"), indent=1)
    try:
        import report as _report
        _report.write(res, HERE)
    except ImportError:
        print("report.py not found: results.json written, report.md skipped")
    return res


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    main()
