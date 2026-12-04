#!/usr/bin/env python3
"""Step 3: blade-element thrust of the impeller from the XFOIL polars -> results.json, fig_thrust.png

    python3 thrust.py            # needs sections_a.json (sections.py) and polars/ (xfoil_run.py)
    python3 thrust.py --partial  # development only: uses the every-tenth sections that exist so far

One impeller, 6 blades, 1250 rpm counter-clockwise seen from +Z, rho = 1.20 kg/m3.
"""
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RHO, NU, RPM, NB = 1.20, 1.5e-5, 1250.0, 6
OMEGA = RPM * 2.0 * math.pi / 60.0
CFM = 2118.88                                   # 1 m3/s
A_ANN = math.pi * (0.1054 ** 2 - 0.0399 ** 2)   # bladed annulus, 0.0299 m2 (flow <-> axial velocity)
CLOSURES = (("duct-like (jet leaves at the rotor area)", 0.50),
            ("propeller in a hole (sigma_d 0.65)", 1.18),
            ("free rotor", 2.00))
CFD_POINT = (176.0, 0.467, 0.0200)              # net flow CFM, blade thrust N, torque N m
GRID = np.round(np.arange(-12.0, 18.01, 0.5), 3)   # angles attempted with XFOIL
GAP_MAX = 2.0        # deg: gaps between converged neighbours up to this size are bridged by interpolation
BLEND = 6.0          # deg: e-folding angle of the hand-over to the flat-plate model
AL = np.arange(-90.0, 90.001, 0.25)             # dense table of the assembled polars
TENTH_OFFSET = 5


# ---------------------------------------------------------------------------------------------------------------
# section data
# ---------------------------------------------------------------------------------------------------------------
def flat_plate(alpha_deg):
    """Separated flat plate (Hoerner): C_N = 1 / (0.222 + 0.283 / sin a); Cl = C_N cos a, Cd = C_N sin a + 0.02."""
    a = np.radians(alpha_deg)
    s = np.sin(a)
    cn = s / (0.222 * np.abs(s) + 0.283)
    return cn * np.cos(a), np.abs(cn * s) + 0.02


def assemble(pol, prefer_top=False, gap_max=GAP_MAX, blend=BLEND, use_refine=True):
    """XFOIL record of one section -> (cl, cd on AL, info).

    Value of an angle: the converged point reached from the small-angle side (marches "start", "up", "down" and
    the second-pass walk that leaves the small-angle end of a gap); where there is none, the converged point
    reached from the stalled side (the downward sweep "top" and the second-pass walk from the far end of a gap).
    prefer_top swaps the two sides; use_refine=False ignores the quarter-degree second pass.
    Between converged neighbours at most gap_max apart: linear interpolation (0.5-degree grid angles filled this
    way are flagged "interp").  The polar is the block of angles without a longer gap that contains the start
    angle; outside it the flat-plate model is used,
    Cl = Cl_fp(a) + [Cl_last - Cl_fp(a_last)] exp(-|a - a_last| / blend), the same for Cd."""
    a0 = pol.get("alpha_start")
    best, rejected = {}, 0
    for p in pol["points"]:
        if not p["conv"]:
            continue
        mname = p["march"]
        second = mname.startswith("refine")
        if second and not use_refine:
            continue
        if not (0.0 < p["cd"] < 1.0 and abs(p["cl"]) < 2.5):
            rejected += 1
            continue
        a = round(p["alpha"] * 4.0) / 4.0
        if mname == "top":
            stall_side = True
        elif second:
            above = a0 is None or a > a0
            stall_side = (mname == "refine-up") != above
        else:
            stall_side = False
        rank = (0 if stall_side == prefer_top else 2) + (1 if second else 0)
        if a not in best or rank < best[a][0]:
            best[a] = (rank, p)
    a_conv = np.array(sorted(best))
    on_grid = [a for a in best if abs(a * 2 - round(a * 2)) < 1e-9]
    info = {"n_grid": len(GRID), "n_converged": len(on_grid), "n_quarter": len(best) - len(on_grid),
            "n_rejected_unphysical": rejected, "alpha_start": a0, "alpha_top": pol.get("alpha_top")}
    fpl, fpd = flat_plate(AL)
    if len(a_conv) == 0:
        info.update(a_min=None, a_max=None, n_used=0, n_interp=0, n_conv_unused=0, grid=[], used=[],
                    longest_gap_inside=0.0, gaps_cut=[])
        return fpl, fpd, info
    cuts = np.where(np.diff(a_conv) > gap_max + 1e-9)[0]
    blocks = np.split(np.arange(len(a_conv)), cuts + 1)
    blk = None
    for bb in blocks:
        if a0 is not None and a_conv[bb[0]] - 1e-9 <= a0 <= a_conv[bb[-1]] + 1e-9:
            blk = bb
    if blk is None:
        blk = max(blocks, key=len)
    au = a_conv[blk]
    clu = np.array([best[a][1]["cl"] for a in au])
    cdu = np.array([best[a][1]["cd"] for a in au])
    cl = np.interp(AL, au, clu)
    cd = np.interp(AL, au, cdu)
    l0, d0 = flat_plate(au[0]); l1, d1 = flat_plate(au[-1])
    lo, hi = AL < au[0], AL > au[-1]
    cl[lo] = fpl[lo] + (clu[0] - l0) * np.exp(-(au[0] - AL[lo]) / blend)
    cd[lo] = fpd[lo] + (cdu[0] - d0) * np.exp(-(au[0] - AL[lo]) / blend)
    cl[hi] = fpl[hi] + (clu[-1] - l1) * np.exp(-(AL[hi] - au[-1]) / blend)
    cd[hi] = fpd[hi] + (cdu[-1] - d1) * np.exp(-(AL[hi] - au[-1]) / blend)
    cd = np.maximum(cd, 0.004)
    grid = []
    for a in GRID:
        if a in best and au[0] - 1e-9 <= a <= au[-1] + 1e-9:
            src = "xfoil:" + best[a][1]["march"]
        elif au[0] < a < au[-1]:
            src = "interp"
        elif a in best:
            src = "converged, not used (beyond a gap > %.1f deg); flat plate" % gap_max
        else:
            src = "flat plate"
        grid.append(src)
    info.update(a_min=float(au[0]), a_max=float(au[-1]),
                n_used=int(sum(g.startswith("xfoil") for g in grid)),
                n_interp=int(sum(g == "interp" for g in grid)),
                n_conv_unused=int(sum(g.startswith("converged") for g in grid)), grid=grid,
                used=[[float(a), best[a][1]["cl"], best[a][1]["cd"], best[a][1]["march"]] for a in au],
                longest_gap_inside=float(np.diff(au).max()) if len(au) > 1 else 0.0,
                gaps_cut=[[float(a_conv[k]), float(a_conv[k + 1])] for k in cuts])
    return cl, cd, info


class Model:
    """Geometry of the strips plus the assembled polars of one case."""

    def __init__(self, secs, pols, dr_factor=1.0, **kw):
        self.i = np.array([s["i"] for s in secs])
        self.r = np.array([s["r"] for s in secs]) * 1e-3
        self.dr = np.array([s["dr"] for s in secs]) * 1e-3 * dr_factor
        self.c = np.array([s["chord"] for s in secs]) * 1e-3
        self.beta = np.array([s["pitch_deg"] for s in secs])
        self.sigma = NB * self.c / (2 * math.pi * self.r)
        self.U = OMEGA * self.r
        self.clfac = np.ones(len(secs))
        self.cdfac = 1.0
        tabs = [assemble(p, **kw) for p in pols]
        self.cl = np.array([t[0] for t in tabs])
        self.cd = np.array([t[1] for t in tabs])
        self.info = [t[2] for t in tabs]
        self.Re = np.array([p["Re"] for p in pols])
        self.n = len(secs)

    def coef(self, alpha):
        """Cl, Cd at angles alpha (deg), array (..., n_sections)."""
        x = (np.clip(alpha, AL[0], AL[-1]) - AL[0]) / (AL[1] - AL[0])
        i0 = np.clip(np.floor(x).astype(int), 0, len(AL) - 2)
        w = x - i0
        k = np.broadcast_to(np.arange(self.n), i0.shape)
        cl = self.cl[k, i0] * (1 - w) + self.cl[k, i0 + 1] * w
        cd = self.cd[k, i0] * (1 - w) + self.cd[k, i0 + 1] * w
        return cl * self.clfac, cd * self.cdfac


# ---------------------------------------------------------------------------------------------------------------
# (3) prescribed uniform axial velocity, no induced swirl
# ---------------------------------------------------------------------------------------------------------------
def prescribed(m, q_cfm, radial=False):
    q = np.atleast_1d(np.asarray(q_cfm, float))
    va = (q / CFM / A_ANN)[:, None]
    W = np.hypot(m.U, va)
    phi = np.arctan2(va, m.U)
    alpha = m.beta - np.degrees(phi)
    cl, cd = m.coef(alpha)
    qd = 0.5 * RHO * W ** 2 * m.c
    dT = NB * qd * (cl * np.cos(phi) - cd * np.sin(phi))            # N per metre of radius
    dM = NB * qd * (cl * np.sin(phi) + cd * np.cos(phi)) * m.r      # N m per metre of radius
    T = (dT * m.dr).sum(axis=1)
    M = (dM * m.dr).sum(axis=1)
    if radial:
        return T, M, {"alpha": alpha, "cl": cl, "cd": cd, "dT_dr": dT, "dM_dr": dM, "W": W}
    return T, M


def zero_crossing(x, y):
    """First x where y falls through zero (linear interpolation), None if it does not."""
    for k in range(len(x) - 1):
        if y[k] > 0 >= y[k + 1]:
            return float(x[k] + (x[k + 1] - x[k]) * y[k] / (y[k] - y[k + 1]))
    return None


# ---------------------------------------------------------------------------------------------------------------
# (4) operating point: strip by strip, induced swirl included
# ---------------------------------------------------------------------------------------------------------------
PHI = np.radians(np.arange(0.05, 80.0, 0.05))


def operating(m, kp, tiploss=False, pick="high", r_tip=None):
    """Each annulus: 0.5 sigma W^2 C_t = 2 F v_a v_t,  0.5 sigma W^2 C_n = F k_p v_a^2  (F = 1 without tip loss).
    The swirl equation gives W(phi) in closed form; the axial one then reads
        g(phi) = 0.5 sigma C_n(beta - phi) - F k_p sin^2(phi) = 0.
    pick = "high": the root with the largest phi (unstalled), "low": the smallest one."""
    ph = PHI[:, None]
    alpha = m.beta - np.degrees(ph)
    cl, cd = m.coef(alpha)
    cn = cl * np.cos(ph) - cd * np.sin(ph)
    ct = cl * np.sin(ph) + cd * np.cos(ph)
    if tiploss:
        f = NB * (r_tip - m.r) / (2 * m.r * np.sin(ph))
        F = (2 / math.pi) * np.arccos(np.clip(np.exp(-f), 0.0, 1.0))
        F = np.maximum(F, 1e-3)
    else:
        F = np.ones_like(cn)
    g = 0.5 * m.sigma * cn - F * kp * np.sin(ph) ** 2
    out = {k: np.zeros(m.n) for k in ("phi", "alpha", "cl", "cd", "va", "vt", "W", "F", "nroots")}
    for j in range(m.n):
        gj = g[:, j]
        k = np.where((gj[:-1] > 0) & (gj[1:] <= 0))[0]
        out["nroots"][j] = len(k)
        if len(k) == 0:
            out["phi"][j] = 0.0; out["alpha"][j] = m.beta[j]; out["F"][j] = 1.0
            out["W"][j] = m.U[j]
            a_cl, a_cd = m.coef(np.full(m.n, m.beta[j]))
            out["cl"][j], out["cd"][j] = a_cl[j], a_cd[j]
            continue
        kk = k[-1] if pick == "high" else k[0]
        w = gj[kk] / (gj[kk] - gj[kk + 1])
        phi = PHI[kk] + w * (PHI[kk + 1] - PHI[kk])
        lin = lambda arr: arr[kk, j] * (1 - w) + arr[kk + 1, j] * w      # noqa: E731
        Fj, ctj = lin(F), lin(ct)
        W = 2 * Fj * m.U[j] * math.sin(phi) / (0.5 * m.sigma[j] * ctj + 2 * Fj * math.sin(phi) * math.cos(phi))
        out["phi"][j] = phi; out["alpha"][j] = m.beta[j] - math.degrees(phi)
        out["cl"][j], out["cd"][j] = lin(cl), lin(cd)
        out["W"][j] = W; out["F"][j] = Fj
        out["va"][j] = W * math.sin(phi); out["vt"][j] = m.U[j] - W * math.cos(phi)
    ph = out["phi"]
    cn = out["cl"] * np.cos(ph) - out["cd"] * np.sin(ph)
    ct = out["cl"] * np.sin(ph) + out["cd"] * np.cos(ph)
    qd = 0.5 * RHO * out["W"] ** 2 * m.c
    has = out["nroots"] > 0
    dT = np.where(has, NB * qd * cn, 0.0)
    dM = np.where(has, NB * qd * ct * m.r, 0.0)
    out["dT_dr"], out["dM_dr"] = dT, dM
    res = {"k_p": kp, "Q_m3s": float((out["F"] * out["va"] * 2 * math.pi * m.r * m.dr).sum()),
           "thrust_N": float((dT * m.dr).sum()), "torque_Nm": float((dM * m.dr).sum()),
           "thrust_from_momentum_N": float((RHO * kp * out["va"] ** 2 * out["F"] * 2 * math.pi * m.r * m.dr).sum()),
           "strips_without_root": int((~has).sum()), "strips_with_several_roots": int((out["nroots"] > 1).sum())}
    res["cfm"] = res["Q_m3s"] * CFM
    res["shaft_power_W"] = OMEGA * res["torque_Nm"]
    res["radial"] = out
    return res


# ---------------------------------------------------------------------------------------------------------------
# (5) with the inflow of the flow simulation
# ---------------------------------------------------------------------------------------------------------------
def cfd_inflow(m, cfd):
    up = cfd["circumferential_averages"]["above_z+4mm"]
    dn = cfd["circumferential_averages"]["below_z-39mm"]
    rc = np.array([p["r_mm"] for p in up]) * 1e-3
    g = lambda pl, k: np.interp(m.r, rc, np.array([p[k] for p in pl]))      # noqa: E731
    va_up, va_dn = -g(up, "Uz"), -g(dn, "Uz")                 # positive = through-flow (toward -Z)
    va = 0.5 * (va_up + va_dn)
    vt = 0.5 * (g(up, "Utheta") + g(dn, "Utheta"))
    ut = m.U - vt
    W = np.hypot(ut, va)
    phi = np.arctan2(va, ut)
    alpha = m.beta - np.degrees(phi)
    cl, cd = m.coef(alpha)
    qd = 0.5 * RHO * W ** 2 * m.c
    dT = NB * qd * (cl * np.cos(phi) - cd * np.sin(phi))
    dM = NB * qd * (cl * np.sin(phi) + cd * np.cos(phi)) * m.r
    return {"va": va, "va_up": va_up, "va_dn": va_dn, "vt": vt, "W": W, "phi_deg": np.degrees(phi),
            "alpha": alpha, "cl": cl, "cd": cd, "dT_dr": dT, "dM_dr": dM,
            "thrust_N": float((dT * m.dr).sum()), "torque_Nm": float((dM * m.dr).sum())}


# ---------------------------------------------------------------------------------------------------------------
# flat-plate cascade interference factor (Weinig), lumped vortices with the periodic kernel
# ---------------------------------------------------------------------------------------------------------------
def weinig_k(sigma, beta_deg, n=80):
    """Lift of a flat plate in an infinite row (solidity sigma, chord at beta above the row direction) divided by
    the lift of the isolated plate, both at the same angle to the vector-mean velocity."""
    s = 1.0 / sigma
    b = math.radians(beta_deg)
    d = complex(math.sin(b), math.cos(b))                   # x axial, y along the row
    nrm = 1j * d
    zv = d * (np.arange(n) + 0.25) / n
    zc = d * (np.arange(n) + 0.75) / n
    A = np.real(nrm / (2j * s) / np.tanh(math.pi * (zc[:, None] - zv[None, :]) / s))
    A1 = np.real(nrm / (2j * math.pi) / (zc[:, None] - zv[None, :]))
    rhs = -np.ones(n)
    return float(np.linalg.solve(A, rhs).sum() / np.linalg.solve(A1, rhs).sum())


# ---------------------------------------------------------------------------------------------------------------
CFD_DATA = None


def summary(m, r_tip, label):
    """All headline numbers of one model (used for the baseline and for every sensitivity)."""
    qs = np.arange(0.0, 800.1, 5.0)
    T, M = prescribed(m, qs)
    out = {"label": label, "thrust_at_cfm": {}, "power_at_cfm": {}}
    for q in (0, 175, 200, 435):
        k = int(round(q / 5.0))
        out["thrust_at_cfm"][str(q)] = float(T[k]); out["power_at_cfm"][str(q)] = float(OMEGA * M[k])
    out["zero_thrust_cfm"] = zero_crossing(qs, T)
    out["operating"] = {}
    for name, kp in CLOSURES:
        o = operating(m, kp, r_tip=r_tip)
        out["operating"]["%.2f" % kp] = {k: o[k] for k in ("cfm", "thrust_N", "shaft_power_W")}
        need = RHO * kp * (qs / CFM / A_ANN) ** 2 * A_ANN
        out["operating"]["%.2f" % kp]["uniform_cfm"] = zero_crossing(qs, T - need)
    if CFD_DATA is not None:
        cf = cfd_inflow(m, CFD_DATA)
        out["cfd_inflow"] = {"thrust_N": cf["thrust_N"], "torque_Nm": cf["torque_Nm"]}
    return out


def pct(a, b):
    return 100.0 * (a / b - 1.0) if b else float("nan")


def main():
    global CFD_DATA
    partial = "--partial" in sys.argv
    S = json.load(open(os.path.join(HERE, "sections_a.json")))
    secs = S["sections"]
    r_tip = S["r_tip"] * 1e-3

    def load(case, idx):
        return [json.load(open(os.path.join(HERE, "polars", case, "sec_%03d.json" % i))) for i in idx]

    tenth = list(range(TENTH_OFFSET, len(secs), 10))
    if partial:
        tenth = [i for i in tenth if os.path.exists(os.path.join(HERE, "polars", "base", "sec_%03d.json" % i))]
        full = tenth
        dr_full = 10.0
    else:
        full = list(range(len(secs)))
        dr_full = 1.0
    pol_full = load("base", full)
    sec_full = [secs[i] for i in full]
    base = Model(sec_full, pol_full, dr_factor=dr_full)
    R = {"meta": {
        "what": "blade-element (strip) estimate of the thrust of one six-blade impeller with XFOIL section polars",
        "rpm": RPM, "omega": OMEGA, "rho": RHO, "nu": NU, "n_blades": NB, "cfm_per_m3s": CFM,
        "annulus_area_m2": A_ANN, "n_sections_per_blade": base.n, "partial_run": partial,
        "strip_width_mm": float(base.dr[0] * 1e3), "r_first_mm": float(base.r[0] * 1e3),
        "r_last_mm": float(base.r[-1] * 1e3), "r_hub_wall_mm": S["r_hub_wall"], "r_tip_mm": S["r_tip"],
        "span_not_covered": S["span_share_not_covered"], "profile_rule": S["profile_rule"],
        "xfoil": {"version": "6.99 (Debian)", "panels": pol_full[0]["npanel"], "iter": pol_full[0]["iter"],
                  "ncrit_baseline": pol_full[0]["ncrit"], "angles_deg": [float(GRID[0]), float(GRID[-1]), 0.5],
                  "second_pass": "gaps of 1.5 deg or more between converged angles walked into from both ends "
                                 "in 0.25-deg steps by continuation",
                  "reynolds": "W c / nu, W = sqrt((omega r)^2 + 3.2^2) m/s (axial velocity at 203 CFM)"},
        "polar_assembly": {"gap_max_deg": GAP_MAX, "blend_deg": BLEND,
                           "flat_plate": "C_N = 1/(0.222 + 0.283/sin a), Cl = C_N cos a, Cd = C_N sin a + 0.02",
                           "rule": assemble.__doc__}}}

    # ---- (2) what XFOIL delivered --------------------------------------------------------------------------
    att = sum(len(p["points"]) for p in pol_full)
    conv = sum(sum(q["conv"] for q in p["points"]) for p in pol_full)
    n_grid = base.n * len(GRID)
    n_any = sum(i["n_converged"] for i in base.info)
    n_used = sum(i["n_used"] for i in base.info)
    n_interp = sum(i["n_interp"] for i in base.info)
    n_unused = sum(i["n_conv_unused"] for i in base.info)
    R["xfoil_convergence"] = {
        "march_points_attempted": att, "march_points_converged": conv,
        "grid_points": n_grid, "grid_points_with_a_converged_solution": n_any,
        "grid_points_used_from_xfoil": n_used, "grid_points_interpolated_short_gap": n_interp,
        "grid_points_converged_but_not_used": n_unused,
        "grid_points_left_to_flat_plate": n_grid - n_used - n_interp,
        "sections_without_small_angle_start": int(sum(i["alpha_start"] is None for i in base.info)),
        "converged_points_rejected_as_unphysical": int(sum(i["n_rejected_unphysical"] for i in base.info)),
        "xfoil_process_restarts": int(sum(p["restarts"] for p in pol_full)),
        "seconds_total": float(sum(p["seconds"] + p.get("refined", {}).get("seconds", 0.0) for p in pol_full)),
        "Re_min": float(base.Re.min()), "Re_max": float(base.Re.max())}
    ref = [p.get("refined") for p in pol_full]
    cut = [(j, g) for j, inf in enumerate(base.info) for g in inf["gaps_cut"]]
    R["xfoil_convergence"]["second_pass"] = {
        "sections_done": int(sum(x is not None for x in ref)),
        "sections_with_gaps_of_1.5deg_or_more": int(sum(bool(x and x["gaps_attacked"]) for x in ref)),
        "gaps_attacked": int(sum(len(x["gaps_attacked"]) for x in ref if x)),
        "points_attempted": int(sum(x["points_attempted"] for x in ref if x)),
        "points_converged": int(sum(x["points_converged"] for x in ref if x)),
        "quarter_degree_points_used": int(sum(i["n_quarter"] for i in base.info)),
        "gaps_longer_than_gap_max_left": len(cut),
        "sections_with_such_a_gap": len(set(j for j, _ in cut)),
        "gaps_left": [{"i": int(base.i[j]), "r_mm": float(base.r[j] * 1e3), "from_deg": g[0], "to_deg": g[1]}
                      for j, g in cut]}

    # ---- (3) thrust against a prescribed uniform axial velocity ------------------------------------------------
    qs = np.arange(0.0, 800.1, 5.0)
    T, M, rad = prescribed(base, qs, radial=True)
    q0 = zero_crossing(qs, T)
    R["thrust_vs_flow"] = [{"cfm": float(q), "v_a": float(q / CFM / A_ANN), "thrust_N": float(t),
                            "torque_Nm": float(mm), "shaft_power_W": float(OMEGA * mm)}
                           for q, t, mm in zip(qs, T, M) if q <= 500.0 + 1e-9]
    R["zero_thrust_flow_cfm"] = q0
    R["static_thrust_N"] = float(T[0])
    R["thrust_at"] = {str(q): {"thrust_N": float(T[int(q / 5)]), "shaft_power_W": float(OMEGA * M[int(q / 5)])}
                      for q in (0, 175, 200, 435)}
    # share of the strips whose angle lies outside the XFOIL block (flat-plate model) at each flow
    amin = np.array([i["a_min"] if i["a_min"] is not None else 99.0 for i in base.info])
    amax = np.array([i["a_max"] if i["a_max"] is not None else -99.0 for i in base.info])
    outside = (rad["alpha"] < amin) | (rad["alpha"] > amax)
    wgt = np.abs(rad["dT_dr"]) * base.dr
    R["flat_plate_share"] = [{"cfm": float(q), "share_of_strips": float(o.mean()),
                              "share_of_abs_thrust": float((w * o).sum() / max(w.sum(), 1e-12))}
                             for q, o, w in zip(qs, outside, wgt) if q % 25 == 0 and q <= 500]
    # convergence inside the angles the sections actually use between 100 and 300 CFM
    base1 = Model(sec_full, pol_full, dr_factor=dr_full, use_refine=False)     # primary marches only

    def conv_share(model, q_lo, q_hi):
        """0.5-degree angles each section passes through between two flows: how many have an XFOIL value."""
        k1, k2 = int(q_lo / 5), int(q_hi / 5)
        lo_w = rad["alpha"][k1:k2 + 1].min(axis=0); hi_w = rad["alpha"][k1:k2 + 1].max(axis=0)
        tot = ok = intp = anyc = 0
        for j, inf in enumerate(model.info):
            for a in np.arange(math.ceil((lo_w[j] - 0.25) * 2) / 2, hi_w[j] + 0.25 + 1e-9, 0.5):
                tot += 1
                k = int(round((a - GRID[0]) * 2))
                if 0 <= k < len(GRID) and inf["grid"]:
                    src = inf["grid"][k]
                    ok += src.startswith("xfoil"); intp += src == "interp"; anyc += src.startswith("converged")
        return {"points": tot, "converged_and_used": ok, "interpolated_short_gap": intp,
                "converged_but_cut_off": anyc, "flat_plate_model": tot - ok - intp,
                "converged_fraction": ok / max(tot, 1)}

    R["xfoil_convergence"]["working_range"] = dict(
        definition="0.5-degree angles each section passes through between 100 and 300 CFM (prescribed uniform "
                   "flow), all sections", **conv_share(base, 100, 300))
    R["xfoil_convergence"]["working_range_primary_marches_only"] = conv_share(base1, 100, 300)
    R["xfoil_convergence"]["whole_sweep_0_to_500cfm"] = dict(
        definition="the same count for 0 to 500 CFM; it includes the angles above 18 deg and below -12 deg that "
                   "were never attempted with XFOIL", **conv_share(base, 0, 500))

    # ---- (4) operating points -------------------------------------------------------------------------------
    R["operating_points"] = []
    oper = {}
    for name, kp in CLOSURES:
        o = operating(base, kp, r_tip=r_tip)
        ot = operating(base, kp, tiploss=True, r_tip=r_tip)
        ol = operating(base, kp, pick="low", r_tip=r_tip)
        need = RHO * kp * (qs / CFM / A_ANN) ** 2 * A_ANN
        qu = zero_crossing(qs, T - need)
        oper[kp] = o
        rr = o["radial"]
        R["operating_points"].append({
            "closure": name, "k_p": kp, "cfm": o["cfm"], "Q_m3s": o["Q_m3s"], "thrust_N": o["thrust_N"],
            "shaft_power_W": o["shaft_power_W"], "torque_Nm": o["torque_Nm"],
            "thrust_from_momentum_N": o["thrust_from_momentum_N"],
            "strips_without_root": o["strips_without_root"],
            "strips_with_several_roots": o["strips_with_several_roots"],
            "lowest_root_instead": {k: ol[k] for k in ("cfm", "thrust_N", "shaft_power_W")},
            "with_prandtl_tip_loss": {k: ot[k] for k in ("cfm", "thrust_N", "shaft_power_W")},
            "uniform_flow_intersection_cfm": qu,
            "uniform_flow_intersection_thrust_N": float(np.interp(qu, qs, T)) if qu else None,
            "radial": {"r_mm": (base.r * 1e3).round(3).tolist(), "phi_deg": np.degrees(rr["phi"]).round(3).tolist(),
                       "alpha_deg": rr["alpha"].round(3).tolist(), "cl": rr["cl"].round(4).tolist(),
                       "cd": rr["cd"].round(4).tolist(), "v_a": rr["va"].round(3).tolist(),
                       "v_t_at_blade": rr["vt"].round(3).tolist(), "W": rr["W"].round(3).tolist(),
                       "dT_dr_N_per_m": rr["dT_dr"].round(4).tolist(),
                       "dTorque_dr_N": rr["dM_dr"].round(5).tolist()}})

    # ---- (5) with the CFD inflow ----------------------------------------------------------------------------
    cfd = json.load(open(os.path.join(ROOT, "analysis", "flowviz", "cfd_radial_profiles.json")))
    CFD_DATA = cfd
    cf = cfd_inflow(base, cfd)
    bf = cfd["blade_force_per_radius"]
    rc = np.array(bf["r_mm"]); fz = np.array(bf["dFz_dr"]); mz = -np.array(bf["dMz_dr"])
    xT = np.interp(rc, base.r * 1e3, cf["dT_dr"]); xM = np.interp(rc, base.r * 1e3, cf["dM_dr"])
    # lift coefficient the simulation's blade loading corresponds to, with the same W, phi and chord
    gi = lambda v: np.interp(rc, base.r * 1e3, v)                              # noqa: E731
    qd_c = NB * 0.5 * RHO * gi(cf["W"]) ** 2 * gi(base.c)
    ph_c = np.radians(gi(cf["phi_deg"]))
    cn_c, ct_c = fz / qd_c, mz / (rc * 1e-3) / qd_c
    cl_cfd = cn_c * np.cos(ph_c) + ct_c * np.sin(ph_c)
    cdp_cfd = ct_c * np.cos(ph_c) - cn_c * np.sin(ph_c)
    inside = (rc >= base.r[0] * 1e3) & (rc <= base.r[-1] * 1e3)
    rev_mean = base.r[cf["va"] < 0] * 1e3
    rev_dn = base.r[cf["va_dn"] < 0] * 1e3
    bands = []
    for lo, hi in ((39.9, 55), (55, 70), (70, 85), (85, 95), (95, 105.4)):
        mk = (base.r * 1e3 >= lo) & (base.r * 1e3 < hi)
        mc = (rc >= lo) & (rc < hi)
        bands.append({"r_from_mm": lo, "r_to_mm": hi, "xfoil_thrust_N": float((cf["dT_dr"] * base.dr)[mk].sum()),
                      "cfd_thrust_N": float(fz[mc].sum() * 1e-3),
                      "xfoil_torque_Nm": float((cf["dM_dr"] * base.dr)[mk].sum()),
                      "cfd_torque_Nm": float(mz[mc].sum() * 1e-3)})
    R["with_cfd_inflow"] = {
        "treatment": "axial and swirl velocity at the blade = mean of the planes z = +4 mm and z = -39 mm at each "
                     "radius (held at the r = 42 mm value inboard of it); W = sqrt(v_a^2 + (omega r - v_t)^2), "
                     "phi = atan2(v_a, omega r - v_t); where the mean axial velocity is negative phi is negative "
                     "and the same formulas are used (alpha = pitch - phi > pitch)",
        "thrust_N": cf["thrust_N"], "torque_Nm": cf["torque_Nm"], "shaft_power_W": OMEGA * cf["torque_Nm"],
        "cfd_blade_thrust_N": cfd["blade_pressure_force_total_N"]["Fz"],
        "cfd_blade_torque_Nm": -cfd["blade_pressure_force_total_N"]["Mz_Nm"],
        "cfd_net_flow_cfm": CFD_POINT[0],
        "flow_of_the_mean_profile_cfm": float((cf["va"] * 2 * math.pi * base.r * base.dr).sum() * CFM),
        "reversed_mean_axial_flow_from_r_mm": float(rev_mean.min()) if len(rev_mean) else None,
        "reversed_flow_below_blades_from_r_mm": float(rev_dn.min()) if len(rev_dn) else None,
        "bands": bands,
        "per_section": {"r_mm": (base.r * 1e3).round(3).tolist(), "v_a": cf["va"].round(3).tolist(),
                        "v_a_above": cf["va_up"].round(3).tolist(), "v_a_below": cf["va_dn"].round(3).tolist(),
                        "v_t": cf["vt"].round(3).tolist(), "phi_deg": cf["phi_deg"].round(3).tolist(),
                        "alpha_deg": cf["alpha"].round(3).tolist(), "cl": cf["cl"].round(4).tolist(),
                        "cd": cf["cd"].round(4).tolist(), "dT_dr_N_per_m": cf["dT_dr"].round(4).tolist(),
                        "dTorque_dr_N": cf["dM_dr"].round(5).tolist()},
        "on_cfd_radii": {"r_mm": rc.tolist(), "xfoil_dT_dr": xT.round(4).tolist(), "cfd_dFz_dr": fz.tolist(),
                         "xfoil_dTorque_dr": xM.round(5).tolist(), "cfd_dTorque_dr": mz.tolist(),
                         "alpha_deg": gi(cf["alpha"]).round(3).tolist(), "xfoil_cl": gi(cf["cl"]).round(4).tolist(),
                         "cl_the_simulation_loading_corresponds_to": cl_cfd.round(4).tolist(),
                         "cd_pressure_the_simulation_loading_corresponds_to": cdp_cfd.round(4).tolist(),
                         "inside_strip_range": inside.tolist()}}

    # ---- sensitivities --------------------------------------------------------------------------------------
    sb = summary(base, r_tip, "baseline")
    R["baseline_summary"] = sb
    sens = []

    def add(short, what, s, ref, kind, extra=None):
        e = {"short": short, "what": what, "kind": kind,
             "thrust_200cfm_pct": pct(s["thrust_at_cfm"]["200"], ref["thrust_at_cfm"]["200"]),
             "thrust_175cfm_pct": pct(s["thrust_at_cfm"]["175"], ref["thrust_at_cfm"]["175"]),
             "static_thrust_pct": pct(s["thrust_at_cfm"]["0"], ref["thrust_at_cfm"]["0"]),
             "zero_thrust_cfm": s["zero_thrust_cfm"], "zero_thrust_cfm_ref": ref["zero_thrust_cfm"],
             "operating_cfm_pct": {k: pct(s["operating"][k]["cfm"], ref["operating"][k]["cfm"])
                                   for k in s["operating"]},
             "operating_cfm": {k: s["operating"][k]["cfm"] for k in s["operating"]},
             "operating_cfm_ref": {k: ref["operating"][k]["cfm"] for k in ref["operating"]},
             "operating_thrust_pct": {k: pct(s["operating"][k]["thrust_N"], ref["operating"][k]["thrust_N"])
                                      for k in s["operating"]},
             "cfd_inflow_thrust_N": s["cfd_inflow"]["thrust_N"], "cfd_inflow_thrust_N_ref": ref["cfd_inflow"]["thrust_N"],
             "cfd_inflow_thrust_pct": pct(s["cfd_inflow"]["thrust_N"], ref["cfd_inflow"]["thrust_N"]),
             "cfd_inflow_torque_pct": pct(s["cfd_inflow"]["torque_Nm"], ref["cfd_inflow"]["torque_Nm"])}
        if extra:
            e.update(extra)
        sens.append(e)

    # (a) all sections, different assembly or model
    add("stalled-side solution preferred",
        "other XFOIL branch: the downward sweep from stall preferred wherever both converged",
        summary(Model(sec_full, pol_full, dr_factor=dr_full, prefer_top=True), r_tip, "top"), sb, "all sections")
    add("no 0.25-degree second pass",
        "without the quarter-degree second pass (primary 0.5-deg marches only)", summary(base1, r_tip, "norefine"),
        sb, "all sections")
    add("flat-plate offset fading over 3 degrees", "hand-over to the flat plate over 3 deg instead of 6",
        summary(Model(sec_full, pol_full, dr_factor=dr_full, blend=3.0), r_tip, "blend3"), sb, "all sections")
    add("flat-plate offset fading over 12 degrees", "hand-over to the flat plate over 12 deg instead of 6",
        summary(Model(sec_full, pol_full, dr_factor=dr_full, blend=12.0), r_tip, "blend12"), sb, "all sections")
    add("all gaps interpolated",
        "gaps of any length between converged angles interpolated (no cut at gaps > 2 deg)",
        summary(Model(sec_full, pol_full, dr_factor=dr_full, gap_max=99.0), r_tip, "nogapcut"), sb, "all sections")
    add("gaps interpolated only up to 1 degree", "only gaps up to 1 deg interpolated",
        summary(Model(sec_full, pol_full, dr_factor=dr_full, gap_max=1.0), r_tip, "gap1"), sb, "all sections")
    md = Model(sec_full, pol_full, dr_factor=dr_full); md.cdfac = 1.5
    add("drag x 1.5", "section drag x 1.5 (e.g. the real blunt, round trailing edge)",
        summary(md, r_tip, "cd15"), sb, "all sections")
    mk = Model(sec_full, pol_full, dr_factor=dr_full)
    K = np.array([weinig_k(s, b) for s, b in zip(mk.sigma, mk.beta)])
    mk.clfac = K
    add("Weinig cascade factor on lift",
        "cascade correction: Cl multiplied by Weinig's flat-plate lattice factor K(solidity, stagger)",
        summary(mk, r_tip, "weinig"), sb, "all sections, labelled sensitivity (the headline is plain XFOIL)",
        {"K_hub_mid_tip": [float(K[0]), float(K[len(K) // 2]), float(K[-1])], "K_min": float(K.min()),
         "K_max": float(K.max())})
    R["weinig_check"] = {"normal_to_row_s_over_c_1.0": weinig_k(1.0, 90.0), "exact": 0.5839,
                         "along_row_s_over_c_1.5": weinig_k(1 / 1.5, 0.0), "exact_": 1.6540}
    # tip loss and root choice are reported with the operating points; add them here as well
    for sh, nm, kw in (("Prandtl tip loss", "Prandtl tip-loss factor in the momentum equations (F v_a = annulus mean)",
                        {"tiploss": True}),
                       ("smallest root where a strip has several", "smallest root phi taken where a strip has several",
                        {"pick": "low"})):
        s2 = json.loads(json.dumps(sb))            # same polars: only the operating points change
        for name, kp in CLOSURES:
            o = operating(base, kp, r_tip=r_tip, **kw)
            s2["operating"]["%.2f" % kp].update({k: o[k] for k in ("cfm", "thrust_N", "shaft_power_W")})
        add(sh, nm, s2, sb, "all sections, operating points only")
    # (b) every tenth section: variant against the baseline on the same sections
    R["tenth_sections"] = tenth
    pol_b10 = load("base", tenth)
    sec10 = [secs[i] for i in tenth]
    mb10 = Model(sec10, pol_b10, dr_factor=10.0)
    sb10 = summary(mb10, r_tip, "baseline, every tenth section")
    R["baseline_every_tenth_summary"] = sb10

    def case_stats(mc, pc):
        n = len(pc) * len(GRID)
        return {"sections": len(pc), "grid_points": n,
                "march_points_attempted": int(sum(len(p["points"]) for p in pc)),
                "march_points_converged": int(sum(sum(q["conv"] for q in p["points"]) for p in pc)),
                "grid_points_with_a_converged_solution": int(sum(i["n_converged"] for i in mc.info)),
                "grid_points_used_from_xfoil": int(sum(i["n_used"] for i in mc.info)),
                "grid_points_interpolated_short_gap": int(sum(i["n_interp"] for i in mc.info)),
                "share_used_from_xfoil": float(sum(i["n_used"] for i in mc.info)) / n,
                "sections_without_small_angle_start": int(sum(i["alpha_start"] is None for i in mc.info)),
                "xfoil_process_restarts": int(sum(p["restarts"] for p in pc))}

    labels = {"n9": "Ncrit 9 instead of 5", "trip": "fully turbulent: transition forced at 5 % chord on both sides",
              "re08": "Reynolds number x 0.8", "lecirc": "leading edge a semicircle (0.5 t) instead of the 2:1 ellipse"}
    shorts = {"n9": "Ncrit 9", "trip": "fully turbulent", "re08": "Re x 0.8", "lecirc": "semicircular leading edge"}
    R["case_convergence"] = {"base": case_stats(mb10, pol_b10)}
    for case, lab in labels.items():
        have = [i for i in tenth if os.path.exists(os.path.join(HERE, "polars", case, "sec_%03d.json" % i))]
        if len(have) != len(tenth):
            R["case_convergence"][case] = {"missing": len(tenth) - len(have)}
            continue
        pc = load(case, tenth)
        mc = Model(sec10, pc, dr_factor=10.0)
        R["case_convergence"][case] = case_stats(mc, pc)
        add(shorts[case], lab, summary(mc, r_tip, case), sb10,
            "every tenth section (%d), against the baseline on the same sections" % len(tenth),
            {"case": case, "thrust_200cfm_N": summary(mc, r_tip, case)["thrust_at_cfm"]["200"]})
    R["sensitivities"] = sens
    # band of the operating flow per closure: envelope of all one-at-a-time variations
    for op in R["operating_points"]:
        k = "%.2f" % op["k_p"]
        v = [op["cfm"] * (1 + e["operating_cfm_pct"][k] / 100.0) for e in sens]
        op["cfm_low"], op["cfm_high"] = float(min(v + [op["cfm"]])), float(max(v + [op["cfm"]]))

    # ---- per-section table ----------------------------------------------------------------------------------
    k200 = int(200 / 5)
    R["per_section"] = []
    best_cl, best_cd = base.coef(np.tile(GRID[:, None], (1, base.n)))
    fine = np.arange(-4.0, 10.001, 0.25)                    # steepest rise of Cl over one degree, per section
    fcl, _ = base.coef(np.tile(fine[:, None], (1, base.n)))
    rise = fcl[4:] - fcl[:-4]
    for j in range(base.n):
        s, p, inf = sec_full[j], pol_full[j], base.info[j]
        kr = int(np.argmax(rise[:, j]))
        R["per_section"].append({
            "i": int(s["i"]), "r_mm": s["r"], "dr_mm": float(base.dr[j] * 1e3), "chord_mm": s["chord"],
            "pitch_deg": s["pitch_deg"], "thickness_mm": s["thickness"], "t_over_c": s["t_over_c"],
            "max_camber_frac": s["max_camber_frac"], "max_camber_at_x": s["max_camber_at_x"],
            "solidity": s["solidity"], "Re": p["Re"], "alpha_start": p["alpha_start"], "alpha_top": p["alpha_top"],
            "xfoil_points_attempted": len(p["points"]), "xfoil_points_converged": int(sum(q["conv"] for q in p["points"])),
            "polar_alpha_min_used": inf["a_min"], "polar_alpha_max_used": inf["a_max"],
            "grid_converged": inf["n_converged"], "grid_used": inf["n_used"], "grid_interpolated": inf["n_interp"],
            "at_200cfm": {"alpha_deg": float(rad["alpha"][k200, j]), "cl": float(rad["cl"][k200, j]),
                          "cd": float(rad["cd"][k200, j]), "dT_dr_N_per_m": float(rad["dT_dr"][k200, j])},
            "second_pass": p.get("refined"), "gaps_cut": inf["gaps_cut"],
            "steepest_lift_rise": {"from_alpha_deg": float(fine[kr]), "to_alpha_deg": float(fine[kr + 4]),
                                   "cl_from": float(fcl[kr, j]), "cl_to": float(fcl[kr + 4, j])},
            "polar": {"alpha_deg": GRID.tolist(), "cl": best_cl[:, j].round(4).tolist(),
                      "cd": best_cd[:, j].round(5).tolist(), "source": inf["grid"]},
            "xfoil_points_used": {"columns": ["alpha_deg", "cl", "cd", "march"], "rows": inf["used"]}})
    # the 0.5-degree angles that never converged in any march, and how many of them sit on the lift rise
    nfail = nrise = 0
    for p, ps in zip(pol_full, R["per_section"]):
        ok = set(round(q["alpha"] * 2) / 2 for q in p["points"]
                 if q["conv"] and abs(q["alpha"] * 2 - round(q["alpha"] * 2)) < 1e-9)
        sr = ps["steepest_lift_rise"]
        for a in GRID:
            if float(a) not in ok:
                nfail += 1
                nrise += sr["from_alpha_deg"] - 1.0 <= a <= sr["to_alpha_deg"] + 1.5
    R["xfoil_convergence"]["never_converged"] = {
        "grid_angles": nfail, "on_or_next_to_the_steepest_lift_rise": int(nrise),
        "definition": "0.5-degree angles without a converged point in any march; 'on or next to the rise' = from "
                      "1 degree below the start of the steepest one-degree rise of Cl to 1.5 degrees above its end"}
    json.dump(R, open(os.path.join(HERE, "results.json"), "w"), indent=1)

    figure(R, base, qs, T, cf, rc, fz)
    report_numbers(R)


# ---------------------------------------------------------------------------------------------------------------
def figure(R, base, qs, T, cf, rc, fz):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, INK2, GRIDC = "#191919", "#666666", "#e6e6e6"
    BLUE, ORANGE = "#257de0", "#f47230"
    plt.rcParams.update({"font.size": 12, "axes.edgecolor": INK2, "axes.labelcolor": INK, "text.color": INK,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
                         "axes.spines.right": False, "font.family": "DejaVu Sans"})
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.6, 9.4), dpi=150, facecolor="white")
    m = qs <= 500
    need = lambda kp, q: RHO * kp * (np.asarray(q, float) / CFM / A_ANN) ** 2 * A_ANN      # noqa: E731
    flow_at = lambda kp, t: CFM * A_ANN * math.sqrt(t / (RHO * kp * A_ANN))               # noqa: E731
    a1.axhline(0, color=INK2, lw=0.8)
    for (name, kp), ls in zip(CLOSURES, ("--", "-.", ":")):
        a1.plot(qs[m], need(kp, qs[m]), color=INK2, lw=1.5, ls=ls)
    a1.plot([], [], color=INK2, lw=1.5, ls="--", label="thrust the air needs at that flow (three closures)")
    a1.plot(qs[m], T[m], color=BLUE, lw=2.2, label="blade thrust, XFOIL strips, uniform inflow", zorder=4)
    for op in R["operating_points"]:
        a1.plot(op["cfm"], op["thrust_N"], "o", ms=8, mfc="white", mec=BLUE, mew=2, zorder=5)
    a1.plot([], [], "o", ms=8, mfc="white", mec=BLUE, mew=2, label="operating points, strip by strip with swirl")
    a1.plot(CFD_POINT[0], CFD_POINT[1], "D", ms=9, color=ORANGE, mec="white", mew=1.5, zorder=6,
            label="flow simulation (176 CFM, 0.467 N)")
    ymax = max(1.0, float(T[m].max()) * 1.22)
    a1.set_ylim(min(-0.25, float(T[m].min()) * 1.1), ymax)
    a1.set_xlim(0, 500)
    kw = dict(fontsize=10.5, color=INK2, linespacing=1.15)
    # free rotor: left of its curve near the top; propeller in a hole: right of its curve near the top;
    # duct-like: under the right-hand end of its curve
    a1.text(flow_at(2.0, 0.78 * ymax) - 9, 0.965 * ymax, "free rotor\nk_p = 2.00", ha="right", va="top", **kw)
    a1.text(min(flow_at(1.18, 0.965 * ymax) + 9, 400), 0.965 * ymax, "propeller in a hole\nk_p = 1.18",
            ha="left", va="top", **kw)
    a1.text(497, float(need(0.5, 415)) - 0.05, "duct-like\nk_p = 0.50", ha="right", va="top", **kw)
    for op in R["operating_points"]:
        xy, ha, va = {2.0: ((-9, 5), "right", "bottom"), 1.18: ((9, -3), "left", "top"),
                      0.5: ((0, -9), "center", "top")}[op["k_p"]]
        a1.annotate("%.0f CFM" % op["cfm"], (op["cfm"], op["thrust_N"]), xytext=xy, textcoords="offset points",
                    fontsize=10, color=INK, ha=ha, va=va)
    a1.set_xlabel("flow through one impeller (CFM)")
    a1.set_ylabel("thrust on the six blades (N)")
    a1.set_title("Blade thrust at 1250 rpm against flow", loc="left", fontsize=13, fontweight="bold")
    a1.grid(True, color=GRIDC, lw=0.8); a1.set_axisbelow(True)
    a1.legend(loc="lower left", fontsize=10, frameon=False)

    r = base.r * 1e3
    a2.axhline(0, color=INK2, lw=0.8)
    rev = R["with_cfd_inflow"]["reversed_flow_below_blades_from_r_mm"]
    if rev:
        a2.axvspan(rev, 105.4, color="#f0f0f0", zorder=0)
        a2.text(107.6, 0.975, "simulation: reversed\nflow below the blades", fontsize=9.5, color=INK2,
                va="top", ha="right", transform=a2.get_xaxis_transform())
    a2.plot(rc, fz, color=ORANGE, lw=2.2, label="flow simulation: pressure force on the blades (0.467 N)")
    a2.plot(r, cf["dT_dr"], color=BLUE, lw=2.2,
            label="XFOIL strips with the simulation's inflow (%.3f N)" % R["with_cfd_inflow"]["thrust_N"])
    a2.set_xlabel("radius (mm)")
    a2.set_ylabel("thrust per unit radius, six blades (N/m)")
    a2.set_title("Radial thrust loading with the simulation's inflow", loc="left", fontsize=13, fontweight="bold")
    a2.set_xlim(38, 108)
    a2.set_ylim(min(-1.0, float(cf["dT_dr"].min()) * 1.1), max(float(cf["dT_dr"].max()), float(fz.max())) * 1.42)
    a2.grid(True, color=GRIDC, lw=0.8); a2.set_axisbelow(True)
    a2.legend(loc="upper left", fontsize=10, frameon=False)
    fig.tight_layout(h_pad=2.0)
    fig.savefig(os.path.join(HERE, "fig_thrust.png"), dpi=150, facecolor="white")


def report_numbers(R):
    print("sections %d, Re %.0f..%.0f" % (R["meta"]["n_sections_per_blade"], R["xfoil_convergence"]["Re_min"],
                                          R["xfoil_convergence"]["Re_max"]))
    print({k: v for k, v in R["xfoil_convergence"].items()})
    print("static thrust %.3f N, zero-thrust flow %s CFM" % (R["static_thrust_N"], R["zero_thrust_flow_cfm"]))
    for q, v in R["thrust_at"].items():
        print("  %s CFM: T %.3f N, P %.2f W" % (q, v["thrust_N"], v["shaft_power_W"]))
    for op in R["operating_points"]:
        print("  k_p %.2f: Q %.1f CFM (%.1f..%.1f) T %.3f N P %.2f W | tip loss: %.1f CFM %.3f N | uniform: %s CFM | "
              "multi-root strips %d, no-root %d, low root %.1f CFM" % (
                  op["k_p"], op["cfm"], op["cfm_low"], op["cfm_high"], op["thrust_N"], op["shaft_power_W"],
                  op["with_prandtl_tip_loss"]["cfm"], op["with_prandtl_tip_loss"]["thrust_N"],
                  op["uniform_flow_intersection_cfm"], op["strips_with_several_roots"], op["strips_without_root"],
                  op["lowest_root_instead"]["cfm"]))
    c = R["with_cfd_inflow"]
    print("CFD inflow: T %.3f N (CFD %.3f), torque %.4f N m (CFD %.4f), reversed mean from r %s, below from r %s" % (
        c["thrust_N"], c["cfd_blade_thrust_N"], c["torque_Nm"], c["cfd_blade_torque_Nm"],
        c["reversed_mean_axial_flow_from_r_mm"], c["reversed_flow_below_blades_from_r_mm"]))
    for b in c["bands"]:
        print("   r %5.1f-%5.1f: XFOIL %.3f N, CFD %.3f N | torque %.4f vs %.4f" % (
            b["r_from_mm"], b["r_to_mm"], b["xfoil_thrust_N"], b["cfd_thrust_N"], b["xfoil_torque_Nm"],
            b["cfd_torque_Nm"]))
    for e in R["sensitivities"]:
        print("  %-52s T200 %+6.1f%% T0 %+6.1f%% Q0 %s | Qop %s | Tcfd %+6.1f%% (%.3f N)" % (
            e["short"][:52], e["thrust_200cfm_pct"], e["static_thrust_pct"],
            "%.0f" % e["zero_thrust_cfm"] if e["zero_thrust_cfm"] else "-",
            " ".join("%+5.1f%%" % e["operating_cfm_pct"][k] for k in e["operating_cfm_pct"]),
            e["cfd_inflow_thrust_pct"], e["cfd_inflow_thrust_N"]))


if __name__ == "__main__":
    main()
