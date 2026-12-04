#!/usr/bin/env python3
"""What-if on builder A's XFOIL strip estimate: how much more blade pitch, or how much more speed, would the CAD
impeller need to move 435 CFM?

    python3 whatif.py        ->  whatif.json        (2 to 4 minutes, about 75 s of processor time; XFOIL is not run)

Reads ../xfoil_a/thrust.py (the solver, imported as it is), sections_a.json, polars/<case>/sec_###.json and
results.json.  Nothing in ../xfoil_a is changed.

Two things are changed against the build, nothing else:
  * pitch:  every section keeps its shape, chord and polar; its setting angle becomes pitch + offset(r), so
            angle of attack = pitch + offset - inflow angle.
            "uniform":    offset = D at every radius.
            "outer_only": offset = 0 inboard of 75 mm, rising linearly to D at the tip radius.
  * speed:  the blade speed omega r, and omega in power = omega x torque.
"""
import copy, json, math, os, sys, time

sys.dont_write_bytecode = True      # importing the build's solver must not leave a __pycache__ in its directory
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(os.path.dirname(HERE), "xfoil_a")
sys.path.insert(0, BUILD)
import thrust as B                  # noqa: E402   builder A's strip solver

# The build searches the inflow angle on 0.05 ... 79.95 deg.  With up to 40 deg more pitch the hub stands at
# 75 deg, so the same grid is continued to 89.95 deg (the first 1599 angles are identical; checked below).
PHI_BUILD = B.PHI.copy()
B.PHI = np.radians(np.arange(0.05, 90.0, 0.05))

TARGET = 435.0                      # CFM per impeller (870 CFM published for the pair)
R_SPLIT = 0.075                     # m: "outer_only" offset starts here
D_TABLE = np.arange(0.0, 40.01, 2.0)
D_FINE = np.arange(0.0, 40.01, 0.5)
QS = np.arange(0.0, 6000.1, 5.0)    # the build's 5-CFM grid, continued past 800 CFM
KPS = [kp for _, kp in B.CLOSURES]
BANDS = ((39.9, 55.0), (55.0, 70.0), (70.0, 85.0), (85.0, 95.0), (95.0, 105.4))
PAST_PEAK = 8.0                     # deg: see meta["past_lift_peak"]
MOTOR_W = 32.5                      # electrical input of one motor


def f(x, n=None):
    """float for JSON (optionally rounded)."""
    if x is None:
        return None
    x = float(x)
    return round(x, n) if n is not None else x


# ---------------------------------------------------------------------------------------------------------------
# the two modifications
# ---------------------------------------------------------------------------------------------------------------
def offset_of(model, D, mode, r_tip):
    if mode == "uniform":
        return np.full(model.n, float(D))
    return float(D) * np.clip((model.r - R_SPLIT) / (r_tip - R_SPLIT), 0.0, 1.0)


def modified(model, D=0.0, mode="uniform", r_tip=None, omega=B.OMEGA, weinig=False):
    """Copy of a build Model with the pitch offset and the rotation speed changed.  The polars are shared."""
    m = copy.copy(model)
    m.offset = offset_of(model, D, mode, r_tip)
    m.beta = model.beta + m.offset
    m.omega = omega
    m.U = omega * model.r
    if weinig:                      # the build's labelled cascade sensitivity, at the new stagger
        m.clfac = np.array([B.weinig_k(s, b) for s, b in zip(m.sigma, m.beta)])
    return m


def balanced(m, kp, **kw):
    """The build's operating point (every annulus balanced, swirl included) for a modified model."""
    o = B.operating(m, kp, **kw)
    o["shaft_power_W"] = m.omega * o["torque_Nm"]       # the build multiplies by its 1250-rpm constant
    return o


def zero_thrust(m):
    """Flow at which the blade thrust with uniform inflow and no swirl falls through zero (the build's rule)."""
    T, _ = B.prescribed(m, QS)
    return B.zero_crossing(QS, T)


# ---------------------------------------------------------------------------------------------------------------
# what the numbers rest on
# ---------------------------------------------------------------------------------------------------------------
def sources(m, alpha):
    """Where each strip's angle of attack sits in its assembled polar.
    xfoil      between two converged XFOIL points at most 0.5 deg apart (the spacing XFOIL was run at)
    interp     inside a gap of more than 0.5 and at most 2 deg that the build bridges with a straight line
    plate_in   flat-plate model although the angle is inside -12 ... +18 deg (XFOIL gave nothing usable there:
               no convergence, or the polar was cut at a gap longer than 2 deg)
    plate_out  flat-plate model, angle outside -12 ... +18 deg (never attempted with XFOIL)"""
    out = []
    for j in range(m.n):
        used = m.info[j]["used"]
        a = alpha[j]
        if not used or a < used[0][0] - 1e-9 or a > used[-1][0] + 1e-9:
            out.append("plate_out" if (a < B.GRID[0] or a > B.GRID[-1]) else "plate_in")
            continue
        au = m.au[j]
        k = min(max(int(np.searchsorted(au, a)), 1), len(au) - 1)
        out.append("xfoil" if au[k] - au[k - 1] <= 0.5 + 1e-9 else "interp")
    return np.array(out)


def build_labels(m, alpha):
    """The build's own label (results.json, per_section.polar.source) of the 0.5-degree angle nearest to each
    strip's angle of attack: xfoil / interp / flat plate."""
    out = []
    for j in range(m.n):
        k = int(round((round(alpha[j] * 2.0) / 2.0 - B.GRID[0]) * 2.0))
        grid = m.info[j]["grid"]
        if not grid or k < 0 or k >= len(B.GRID):
            out.append("flat plate")
        else:
            out.append("xfoil" if grid[k].startswith("xfoil") else "interp" if grid[k] == "interp" else "flat plate")
    return np.array(out)


def attach_points(model):
    model.au = [np.array([u[0] for u in inf["used"]]) for inf in model.info]


def shares(m, alpha, dT_dr):
    """Share of the strips and of the absolute thrust in each class (the build's flat_plate_share, four classes)."""
    src = sources(m, alpha)
    w = np.abs(dT_dr) * m.dr
    tot = max(float(w.sum()), 1e-12)
    out = {}
    for key in ("xfoil", "interp", "plate_in", "plate_out"):
        mk = src == key
        out[key] = {"share_of_strips": f(mk.mean(), 4), "share_of_abs_thrust": f((w * mk).sum() / tot, 4)}
    pk = alpha > PAST_PEAK
    out["past_lift_peak"] = {"share_of_strips": f(pk.mean(), 4), "share_of_abs_thrust": f((w * pk).sum() / tot, 4)}
    lab = build_labels(m, alpha)
    out["by_the_builds_label_of_the_nearest_half_degree_angle"] = {
        key: {"share_of_strips": f((lab == key).mean(), 4), "share_of_abs_thrust": f((w * (lab == key)).sum() / tot, 4)}
        for key in ("xfoil", "interp", "flat plate")}
    return out, src


def describe(m, o, kp, full=False):
    """Everything reported about one balanced point."""
    rr = o["radial"]
    al = rr["alpha"]
    r_mm = m.r * 1e3
    sh, src = shares(m, al, rr["dT_dr"])
    va, vt, W = rr["va"], rr["vt"], rr["W"]
    # both balance equations, checked directly on the result
    qd = 0.5 * m.sigma * W ** 2
    cl2, cd2 = m.coef(m.beta - np.degrees(rr["phi"]))       # polar read again at pitch + offset - inflow angle
    cn = cl2 * np.cos(rr["phi"]) - cd2 * np.sin(rr["phi"])
    ct = cl2 * np.sin(rr["phi"]) + cd2 * np.cos(rr["phi"])
    has = rr["nroots"] > 0
    res_ax = np.abs(qd * cn - kp * va ** 2)[has] / np.maximum(kp * va ** 2, 1e-9)[has]
    res_sw = np.abs(qd * ct - 2 * va * vt)[has] / np.maximum(np.abs(2 * va * vt), 1e-9)[has]
    dA = 2 * math.pi * m.r * m.dr
    t_blade, t_air = (B.RHO * qd * cn * dA)[has].sum(), (B.RHO * kp * va ** 2 * dA)[has].sum()
    m_blade, m_air = (B.RHO * qd * ct * dA * m.r)[has].sum(), (B.RHO * 2 * va * vt * dA * m.r)[has].sum()
    assert np.allclose(al[has], (m.beta - np.degrees(rr["phi"]))[has], atol=1e-9)
    at = lambda arr, r0: float(np.interp(r0, r_mm, arr))                    # noqa: E731
    d = {"k_p": kp, "cfm": f(o["cfm"], 2), "Q_m3s": f(o["Q_m3s"], 5), "blade_thrust_N": f(o["thrust_N"], 4),
         "torque_Nm": f(o["torque_Nm"], 5), "shaft_power_W": f(o["shaft_power_W"], 3),
         "shaft_power_share_of_motor_input": f(o["shaft_power_W"] / MOTOR_W, 3),
         "strips_without_root": o["strips_without_root"], "strips_with_several_roots": o["strips_with_several_roots"],
         "alpha_min_deg": f(al.min(), 2), "alpha_max_deg": f(al.max(), 2),
         "alpha_at_r_mm": {"%g" % r0: f(at(al, r0), 2) for r0 in (42, 55, 65, 75, 85, 95, 103)},
         "rests_on": sh}
    if full:
        Re = W * m.c / B.NU
        bands = []
        for lo, hi in BANDS:
            mk = (r_mm >= lo) & (r_mm < hi)
            w = np.abs(rr["dT_dr"]) * m.dr
            bands.append({"r_from_mm": lo, "r_to_mm": hi, "alpha_min_deg": f(al[mk].min(), 2),
                          "alpha_max_deg": f(al[mk].max(), 2), "cl_mean": f(rr["cl"][mk].mean(), 3),
                          "cd_mean": f(rr["cd"][mk].mean(), 3), "v_axial_mean": f(va[mk].mean(), 2),
                          "thrust_N": f((rr["dT_dr"] * m.dr)[mk].sum(), 4),
                          "strips": int(mk.sum()),
                          "strips_by_source": {k: int((src[mk] == k).sum())
                                               for k in ("xfoil", "interp", "plate_in", "plate_out")}})
        d.update({
            "thrust_from_momentum_N": f(o["thrust_from_momentum_N"], 4),
            "balance_check": {
                "what": "both balance equations evaluated again with the polar read at pitch + offset - inflow "
                        "angle.  The few strips with a large residual have a kink of the polar inside the solver's "
                        "0.05-degree step of inflow angle; their inflow angle is right to within that step.",
                "blade_thrust_over_thrust_the_air_needs_minus_1": f(t_blade / t_air - 1.0),
                "blade_torque_over_swirl_torque_minus_1": f(m_blade / m_air - 1.0),
                "median_strip_residual_axial": f(np.median(res_ax)), "median_strip_residual_swirl": f(np.median(res_sw)),
                "largest_strip_residual_axial": f(res_ax.max()), "largest_strip_residual_swirl": f(res_sw.max()),
                "strips_with_residual_above_1pct": int(((res_ax > 0.01) | (res_sw > 0.01)).sum())},
            "pitch_deg_at_r_mm": {"%g" % r0: f(at(m.beta, r0), 1) for r0 in (42, 55, 65, 75, 85, 95, 103)},
            "deepest_section_axial_depth_mm": f((m.c * 1e3 * np.sin(np.radians(m.beta))).max(), 1),
            "reynolds_at_this_point_over_polar_reynolds": {"min": f((Re / m.Re).min(), 2),
                                                           "median": f(np.median(Re / m.Re), 2),
                                                           "max": f((Re / m.Re).max(), 2)},
            "bands": bands,
            "radial": {"r_mm": r_mm.round(2).tolist(), "pitch_deg": m.beta.round(2).tolist(),
                       "alpha_deg": al.round(2).tolist(), "cl": rr["cl"].round(3).tolist(),
                       "cd": rr["cd"].round(4).tolist(), "v_axial": va.round(2).tolist(),
                       "v_swirl_at_blade": vt.round(2).tolist(), "dT_dr_N_per_m": rr["dT_dr"].round(3).tolist(),
                       "source": src.tolist()}})
    return d


# ---------------------------------------------------------------------------------------------------------------
def second_opinion(model, D, mode, r_tip, kp, omega=B.OMEGA):
    """The same balanced point solved again without the build's operating(): own loop over the strips, inflow
    angle searched in 0.01-degree steps, polar table read directly.  Returns flow (CFM), thrust (N), power (W)."""
    beta = model.beta + offset_of(model, D, mode, r_tip)
    phi = np.radians(np.arange(0.01, 89.995, 0.01))
    Q = T = M = 0.0
    for j in range(model.n):
        rj, cj, sig = model.r[j], model.c[j], B.NB * model.c[j] / (2 * math.pi * model.r[j])
        read = lambda a: (np.interp(a, B.AL, model.cl[j]), np.interp(a, B.AL, model.cd[j]))      # noqa: E731
        cl, cd = read(beta[j] - np.degrees(phi))
        g = 0.5 * sig * (cl * np.cos(phi) - cd * np.sin(phi)) - kp * np.sin(phi) ** 2
        k = np.where((g[:-1] > 0) & (g[1:] <= 0))[0][-1]
        ph = phi[k] + (phi[k + 1] - phi[k]) * g[k] / (g[k] - g[k + 1])
        cl, cd = read(beta[j] - math.degrees(ph))
        cn, ct = cl * math.cos(ph) - cd * math.sin(ph), cl * math.sin(ph) + cd * math.cos(ph)
        W = 2 * omega * rj * math.sin(ph) / (0.5 * sig * ct + 2 * math.sin(ph) * math.cos(ph))
        Q += W * math.sin(ph) * 2 * math.pi * rj * model.dr[j]
        T += B.NB * 0.5 * B.RHO * W * W * cj * cn * model.dr[j]
        M += B.NB * 0.5 * B.RHO * W * W * cj * ct * rj * model.dr[j]
    return Q * B.CFM, T, omega * M


def crossings(D, Q, target=TARGET):
    """(index k of the first interval where Q rises through the target, index of the last where it falls)."""
    up = [k for k in range(len(D) - 1) if Q[k] < target <= Q[k + 1]]
    dn = [k for k in range(len(D) - 1) if Q[k] >= target > Q[k + 1]]
    return (up[0] if up else None), (dn[-1] if dn else None)


def lin_cross(D, Q, k, target=TARGET):
    return float(D[k] + (D[k + 1] - D[k]) * (target - Q[k]) / (Q[k + 1] - Q[k]))


def pitch_study(base, mode, r_tip, log):
    """Table in 2-degree steps, 0.5-degree scan, and the offset for 435 CFM per closure."""
    out = {"offset_rule": "D at every radius" if mode == "uniform" else
           "0 inboard of 75 mm, then linear to D at the tip radius %.2f mm (the outermost strip, at %.2f mm, "
           "gets %.3f D)" % (r_tip * 1e3, base.r[-1] * 1e3, (base.r[-1] - R_SPLIT) / (r_tip - R_SPLIT)),
           "table": [], "answers": []}
    for D in D_TABLE:
        m = modified(base, D, mode, r_tip)
        q0 = zero_thrust(m)
        _, _, rad = B.prescribed(m, [q0], radial=True)
        sh0, _ = shares(m, rad["alpha"][0], rad["dT_dr"][0])
        row = {"D_deg": f(D), "pitch_deg_at_42_75_95_103_mm": [f(np.interp(r0, m.r * 1e3, m.beta), 1)
                                                               for r0 in (42, 75, 95, 103)],
               "zero_thrust_flow_cfm_uniform_inflow": f(q0, 1),
               "zero_thrust_point_rests_on": sh0, "balanced": []}
        for kp in KPS:
            d = describe(m, balanced(m, kp), kp)
            d["cfm_with_smallest_root"] = f(balanced(m, kp, pick="low")["cfm"], 2)
            row["balanced"].append(d)
        out["table"].append(row)
        log("  %s D %4.1f: zero thrust %6.1f CFM | balanced %s CFM" % (
            mode, D, q0, " / ".join("%.1f" % b["cfm"] for b in row["balanced"])))
    for kp in KPS:
        Qf = np.array([balanced(modified(base, D, mode, r_tip), kp)["cfm"] for D in D_FINE])
        Qt = np.array([row["balanced"][KPS.index(kp)]["cfm"] for row in out["table"]])
        kmax = int(np.argmax(Qf))
        ans = {"k_p": kp, "target_cfm": TARGET, "max_balanced_flow_cfm": f(Qf[kmax], 1),
               "D_at_max_deg": f(D_FINE[kmax]), "flow_at_D40_cfm": f(Qf[-1], 1),
               "scan_0.5deg": {"D_deg": D_FINE.tolist(), "cfm": Qf.round(2).tolist()}}
        up, dn = crossings(D_FINE, Qf)
        ans["reached"] = up is not None
        if up is None:
            ans["D_for_target_deg"] = None
            ans["note"] = ("never reached for offsets up to 40 deg: the balanced flow peaks at %.0f CFM at D = %g deg"
                           % (Qf[kmax], D_FINE[kmax]))
        else:
            lo, hi = D_FINE[up], D_FINE[up + 1]             # bisection with the solver inside the bracket
            for _ in range(12):
                mid = 0.5 * (lo + hi)
                if balanced(modified(base, mid, mode, r_tip), kp)["cfm"] < TARGET:
                    lo = mid
                else:
                    hi = mid
            Dx = 0.5 * (lo + hi)
            m = modified(base, Dx, mode, r_tip)
            o = balanced(m, kp)
            ut, _ = crossings(D_TABLE, Qt)
            ans["D_for_target_deg"] = f(Dx, 2)
            ans["D_for_target_deg_by_linear_interpolation_of_the_2deg_table"] = (
                f(lin_cross(D_TABLE, Qt, ut), 2) if ut is not None else None)
            ans["flow_stays_at_or_above_target_up_to_D_deg"] = (f(lin_cross(D_FINE, Qf, dn), 1)
                                                                if dn is not None else None)
            ans["margin_of_the_peak_over_the_target_pct"] = f(100.0 * (Qf[kmax] / TARGET - 1.0), 1)
            ans["at_target"] = describe(m, o, kp, full=True)
            ans["at_target"]["cfm_with_smallest_root"] = f(balanced(m, kp, pick="low")["cfm"], 2)
            ans["note"] = ("reached at D = %.1f deg; the balanced flow peaks only %.1f %% higher (%.0f CFM at "
                           "D = %g deg) and falls again beyond" % (Dx, 100.0 * (Qf[kmax] / TARGET - 1.0),
                                                                  Qf[kmax], D_FINE[kmax]))
        # the point of highest flow, described the same way
        m = modified(base, D_FINE[kmax], mode, r_tip)
        ans["at_max_flow"] = describe(m, balanced(m, kp), kp, full=True)
        out["answers"].append(ans)
        log("  %s k_p %.2f: %s" % (mode, kp, ans["note"]))
    return out


def sensitivity(variants, modes, r_tip, log):
    """One change at a time, as in the build: highest balanced flow over D = 0 ... 40 deg and the first D at which
    435 CFM is reached (linear interpolation in 2-degree steps)."""
    rows = []
    for label, model, opkw, mkw, ref in variants:
        row = {"change": label, "against": ref, "by_mode": {}}
        for mode in modes:
            row["by_mode"][mode] = []
            for kp in KPS:
                Q = np.array([balanced(modified(model, D, mode, r_tip, **mkw), kp, **opkw)["cfm"]
                              for D in D_TABLE])
                up, _ = crossings(D_TABLE, Q)
                row["by_mode"][mode].append({
                    "k_p": kp, "flow_at_D0_cfm": f(Q[0], 1), "max_balanced_flow_cfm": f(Q.max(), 1),
                    "D_at_max_deg": f(D_TABLE[int(np.argmax(Q))]),
                    "D_for_435_deg": f(lin_cross(D_TABLE, Q, up), 1) if up is not None else None})
        rows.append(row)
        log("  %-44s max flow, uniform offset: %s CFM" % (
            label[:44], " / ".join("%.0f" % e["max_balanced_flow_cfm"] for e in row["by_mode"]["uniform"])))
    return rows


# ---------------------------------------------------------------------------------------------------------------
def main():
    t0 = time.time()
    log = lambda s: print("[%5.1f s] %s" % (time.time() - t0, s), flush=True)          # noqa: E731
    S = json.load(open(os.path.join(BUILD, "sections_a.json")))
    stored = json.load(open(os.path.join(BUILD, "results.json")))
    secs = S["sections"]
    r_tip = S["r_tip"] * 1e-3

    def load(case, idx):
        return [json.load(open(os.path.join(BUILD, "polars", case, "sec_%03d.json" % i))) for i in idx]

    pols = load("base", range(len(secs)))
    base = B.Model(secs, pols)
    attach_points(base)
    R = {"meta": {
        "what": "what-if on builder A's XFOIL strip estimate (analysis/xfoil_a): pitch offset or rotation speed "
                "needed for a balanced flow of 435 CFM per impeller.  XFOIL was not run again.",
        "build_files_read": ["xfoil_a/thrust.py (imported, unchanged)", "xfoil_a/sections_a.json",
                             "xfoil_a/polars/base/sec_###.json (240)",
                             "xfoil_a/polars/{n9,trip,re08,lecirc}/sec_###.json (24 each)", "xfoil_a/results.json"],
        "rpm_build": B.RPM, "omega_build": B.OMEGA, "rho": B.RHO, "nu": B.NU, "cfm_per_m3s": B.CFM,
        "annulus_area_m2": B.A_ANN, "r_tip_mm": S["r_tip"], "target_cfm_per_impeller": TARGET,
        "motor_electrical_input_W": MOTOR_W,
        "balanced_point": "every annulus: 0.5 sigma W^2 C_t = 2 v_a v_t and 0.5 sigma W^2 C_n = k_p v_a^2, largest "
                          "root of the inflow angle (the build's choice), no tip loss",
        "changes_against_the_build": [
            "pitch of every section + offset(r); shape, chord, polar unchanged; alpha = pitch + offset - phi",
            "omega in the blade speed omega r and in power = omega x torque",
            "inflow-angle search grid continued from 79.95 to 89.95 deg in the same 0.05-deg steps",
            "uniform-flow grid continued from 800 to 6000 CFM in the same 5-CFM steps"],
        "reynolds_treatment_of_the_build": "one fixed Reynolds number per section, W c / nu with W = sqrt((omega r)^2 "
                                           "+ 3.2^2) m/s at 1250 rpm (12,800 to 47,400); the polars do not change "
                                           "with flow, pitch or speed",
        "rests_on_classes": sources.__doc__,
        "past_lift_peak": "angle of attack above %.0f deg.  In the build's polars the lift peaks at 6 to 7.5 deg "
                          "outboard of 56 mm and levels off from about 5 deg inboard; above 8 deg the median drag "
                          "coefficient is 0.13 or more.  XFOIL still converges there but describes separated flow, "
                          "where it is least reliable." % PAST_PEAK,
        "share_definition": "share_of_strips = strips in the class / 240; share_of_abs_thrust = their part of the "
                            "sum of |thrust per strip| (the build's flat_plate_share definition)"}}

    # ---- verification: D = 0, 1250 rpm must give the build's stored numbers ------------------------------------
    assert np.array_equal(B.PHI[:len(PHI_BUILD)], PHI_BUILD)
    m0 = modified(base, 0.0, "uniform", r_tip)
    ver = {"tolerance_pct": 0.5, "rows": []}

    def check(name, mine, ref):
        dev = 100.0 * (mine / ref - 1.0)
        ver["rows"].append({"quantity": name, "stored_in_results_json": ref, "recomputed_here": mine,
                            "difference_pct": dev})
        return abs(dev)

    worst = check("zero-thrust flow, uniform inflow (CFM)", zero_thrust(m0), stored["zero_thrust_flow_cfm"])
    base_pts = {}
    for op in stored["operating_points"]:
        o = balanced(m0, op["k_p"])
        base_pts[op["k_p"]] = o
        for key, nm in (("cfm", "balanced flow (CFM)"), ("thrust_N", "blade thrust (N)"),
                        ("shaft_power_W", "shaft power (W)")):
            worst = max(worst, check("k_p %.2f %s" % (op["k_p"], nm), o[key], op[key]))
    # the outer-only rule with D = 0 and the same model through the offset path must give the same again
    worst = max(worst, check("k_p 1.18 balanced flow, outer-only rule with D = 0 (CFM)",
                             balanced(modified(base, 0.0, "outer_only", r_tip), 1.18)["cfm"],
                             stored["operating_points"][1]["cfm"]))
    ver["largest_difference_pct"] = worst
    ver["passed"] = bool(worst < 0.5)
    R["verification"] = ver
    log("verification: largest difference %.2e %% -> %s" % (worst, "passed" if ver["passed"] else "FAILED"))
    if not ver["passed"]:
        raise SystemExit("the modified solver does not reproduce the build")

    # ---- 1. pitch ------------------------------------------------------------------------------------------------
    R["pitch"] = {"uniform": pitch_study(base, "uniform", r_tip, log),
                  "outer_only": pitch_study(base, "outer_only", r_tip, log)}
    R["pitch"]["as_built_deepest_section_axial_depth_mm"] = f(
        (base.c * 1e3 * np.sin(np.radians(base.beta))).max(), 1)        # chord x sin(pitch), largest along the blade

    # ---- how firm the pitch answers are: the build's one-at-a-time changes ------------------------------------
    def model(**kw):
        mm = B.Model(secs, pols, **kw)
        attach_points(mm)
        return mm

    cd15 = model(); cd15.cdfac = 1.5
    tenth = stored["tenth_sections"]
    sec10 = [secs[i] for i in tenth]

    def model10(case):
        mm = B.Model(sec10, load(case, tenth), dr_factor=10.0)
        attach_points(mm)
        return mm

    b10 = model10("base")
    A, T10 = "baseline, all 240 sections", "baseline on the same 24 sections"
    variants = [
        ("baseline, all 240 sections", base, {}, {}, None),
        ("smallest root where a strip has several", base, {"pick": "low"}, {}, A),
        ("Prandtl tip loss", base, {"tiploss": True, "r_tip": r_tip}, {}, A),
        ("drag x 1.5", cd15, {}, {}, A),
        ("Weinig cascade factor on lift (at the new pitch)", base, {}, {"weinig": True}, A),
        ("no 0.25-degree second pass", model(use_refine=False), {}, {}, A),
        ("gaps interpolated only up to 1 degree", model(gap_max=1.0), {}, {}, A),
        ("all gaps interpolated", model(gap_max=99.0), {}, {}, A),
        ("flat-plate offset fading over 3 degrees", model(blend=3.0), {}, {}, A),
        ("flat-plate offset fading over 12 degrees", model(blend=12.0), {}, {}, A),
        ("stalled-side solution preferred", model(prefer_top=True), {}, {}, A),
        ("baseline on every tenth section (24)", b10, {}, {}, None),
        ("Ncrit 9 (24)", model10("n9"), {}, {}, T10),
        ("fully turbulent (24)", model10("trip"), {}, {}, T10),
        ("Re x 0.8 (24)", model10("re08"), {}, {}, T10),
        ("semicircular leading edge (24)", model10("lecirc"), {}, {}, T10)]
    sens = sensitivity(variants, ("uniform", "outer_only"), r_tip, log)
    R["pitch_sensitivities"] = {
        "what": "one change at a time, the same list as the build's report; D in 2-degree steps from 0 to 40",
        "rows": sens, "envelope": {}}
    for mode in ("uniform", "outer_only"):
        env = []
        for ik, kp in enumerate(KPS):
            ref = {None: None}
            vals, reached, missed = [], [], []
            for row in sens:
                e = row["by_mode"][mode][ik]
                if row["against"] is None:                  # a baseline: remember it, scale the 24-section rows
                    ref[row["change"]] = e["max_balanced_flow_cfm"]
                    continue
                key = A if row["against"] == A else "baseline on every tenth section (24)"
                rel = e["max_balanced_flow_cfm"] / ref[key]
                vals.append(rel)
                (reached if e["D_for_435_deg"] is not None else missed).append(
                    "%s (peak %+.1f %%)" % (row["change"], 100.0 * (rel - 1.0)))
            b = sens[0]["by_mode"][mode][ik]["max_balanced_flow_cfm"]
            env.append({"k_p": kp, "max_balanced_flow_cfm_baseline": b,
                        "lowest_cfm": f(b * min(vals + [1.0]), 0), "highest_cfm": f(b * max(vals + [1.0]), 0),
                        "changes_tested": len(vals),
                        "changes_under_which_435_is_reached": reached,
                        "changes_under_which_435_is_not_reached": missed})
        R["pitch_sensitivities"]["envelope"][mode] = env

    # ---- 2. speed --------------------------------------------------------------------------------------------------
    # Reynolds trend from the one other Reynolds number in the build: Re x 0.8 on every tenth section
    r08, trip = model10("re08"), model10("trip")
    b10m, r08m, tripm = (modified(x, 0.0, "uniform", r_tip) for x in (b10, r08, trip))
    sp = {"reynolds_treatment": R["meta"]["reynolds_treatment_of_the_build"],
          "consequence": "with fixed polars both balance equations scale with the blade speed: the angles of attack "
                         "stay the same, flow is proportional to rpm, thrust to rpm^2, shaft power to rpm^3.  The "
                         "solver was run at the new omega and returns exactly that.",
          "reynolds_correction": "the build has one other Reynolds number: Re x 0.8 on every tenth section.  From "
                                 "it, flow at fixed rpm ~ Re^n and power ~ Re^m; extended as a power law to the "
                                 "higher Reynolds number of the faster fan.  This stretches a 20 % step down to a "
                                 "factor 1.8 to 2.4 up, so it is an indication, not a computed result.",
          "answers": []}
    for kp in KPS:
        o0 = base_pts[kp]
        s = TARGET / o0["cfm"]
        ms = modified(base, 0.0, "uniform", r_tip, omega=B.OMEGA * s)
        o = balanced(ms, kp)
        d = describe(ms, o, kp, full=True)
        del d["radial"]
        ob, o8, ot = balanced(b10m, kp), balanced(r08m, kp), balanced(tripm, kp)
        n = math.log(ob["cfm"] / o8["cfm"]) / math.log(1.25)
        mexp = math.log(ob["shaft_power_W"] / o8["shaft_power_W"]) / math.log(1.25)
        s2 = s ** (1.0 / (1.0 + n))
        sp["answers"].append({
            "k_p": kp, "flow_at_1250rpm_cfm": f(o0["cfm"], 2), "shaft_power_at_1250rpm_W": f(o0["shaft_power_W"], 3),
            "speed_ratio": f(s, 4), "rpm_for_435_cfm": f(B.RPM * s, 0),
            "solver_at_that_rpm": d,
            "check_flow_proportional_to_rpm_cfm": f(o0["cfm"] * s, 2),
            "check_power_proportional_to_rpm_cubed_W": f(o0["shaft_power_W"] * s ** 3, 3),
            "shaft_power_W": f(o["shaft_power_W"], 2), "blade_thrust_N": f(o["thrust_N"], 3),
            "shaft_power_share_of_motor_input": f(o["shaft_power_W"] / MOTOR_W, 2),
            "reynolds_trend": {
                "balanced_flow_24_sections_cfm": {"baseline": f(ob["cfm"], 1), "Re x 0.8": f(o8["cfm"], 1),
                                                  "fully turbulent": f(ot["cfm"], 1)},
                "shaft_power_24_sections_W": {"baseline": f(ob["shaft_power_W"], 3),
                                              "Re x 0.8": f(o8["shaft_power_W"], 3),
                                              "fully turbulent": f(ot["shaft_power_W"], 3)},
                "flow_exponent_n": f(n, 3), "power_exponent_m": f(mexp, 3),
                "rpm_for_435_cfm_with_trend": f(B.RPM * s2, 0),
                "shaft_power_W_with_trend": f(o0["shaft_power_W"] * s2 ** (3.0 + mexp), 1)}})
        log("  speed k_p %.2f: %.0f rpm, %.1f W shaft (%.0f %% of the motor's 32.5 W input); with the Reynolds "
            "trend %.0f rpm, %.1f W" % (kp, B.RPM * s, o["shaft_power_W"], 100 * o["shaft_power_W"] / MOTOR_W,
                                        B.RPM * s2, o0["shaft_power_W"] * s2 ** (3.0 + mexp)))
    R["speed"] = sp

    # ---- the answers in one place ----------------------------------------------------------------------------
    def brief(t):
        ro = t["rests_on"]
        return {"cfm": t["cfm"], "blade_thrust_N": t["blade_thrust_N"], "shaft_power_W": t["shaft_power_W"],
                "alpha_min_deg": t["alpha_min_deg"], "alpha_max_deg": t["alpha_max_deg"],
                "alpha_range_by_band_deg": {"%g-%g mm" % (b["r_from_mm"], b["r_to_mm"]):
                                            [b["alpha_min_deg"], b["alpha_max_deg"]] for b in t["bands"]},
                "share_of_abs_thrust": {"converged_xfoil": ro["xfoil"]["share_of_abs_thrust"],
                                        "interpolated_gap": ro["interp"]["share_of_abs_thrust"],
                                        "flat_plate_inside_-12..18deg": ro["plate_in"]["share_of_abs_thrust"],
                                        "flat_plate_beyond_xfoil_range": ro["plate_out"]["share_of_abs_thrust"],
                                        "above_8deg_past_the_lift_peak": ro["past_lift_peak"]["share_of_abs_thrust"]},
                "share_of_strips_above_8deg": ro["past_lift_peak"]["share_of_strips"],
                "share_of_abs_thrust_by_the_builds_label_of_the_nearest_half_degree_angle": {
                    k: v["share_of_abs_thrust"]
                    for k, v in ro["by_the_builds_label_of_the_nearest_half_degree_angle"].items()}}

    ans = {"pitch_uniform": [], "pitch_outer_only": [], "speed": []}
    for mode in ("uniform", "outer_only"):
        for a in R["pitch"][mode]["answers"]:
            e = {"k_p": a["k_p"], "reached_435_cfm": a["reached"], "offset_deg_for_435_cfm": a["D_for_target_deg"],
                 "max_balanced_flow_cfm": a["max_balanced_flow_cfm"], "offset_deg_at_max_flow": a["D_at_max_deg"],
                 "note": a["note"], "at_435_cfm": brief(a["at_target"]) if a["reached"] else None,
                 "at_max_flow": brief(a["at_max_flow"])}
            ans["pitch_" + mode].append(e)
    for a in sp["answers"]:
        ans["speed"].append({"k_p": a["k_p"], "rpm_for_435_cfm": a["rpm_for_435_cfm"],
                             "shaft_power_W": a["shaft_power_W"], "blade_thrust_N": a["blade_thrust_N"],
                             "shaft_power_share_of_motor_input": a["shaft_power_share_of_motor_input"],
                             "rpm_with_reynolds_trend": a["reynolds_trend"]["rpm_for_435_cfm_with_trend"],
                             "shaft_power_W_with_reynolds_trend": a["reynolds_trend"]["shaft_power_W_with_trend"],
                             "at_435_cfm": brief(a["solver_at_that_rpm"])})
    # ---- every answer solved a second time, independently of the build's operating() ---------------------------
    pts = [("as built, 1250 rpm", 0.0, "uniform", kp, 1.0) for kp in KPS]
    for mode in ("uniform", "outer_only"):
        for a in R["pitch"][mode]["answers"]:
            if a["reached"]:
                pts.append(("%s offset for 435 CFM" % mode, a["D_for_target_deg"], mode, a["k_p"], 1.0))
            pts.append(("%s offset of highest flow" % mode, a["D_at_max_deg"], mode, a["k_p"], 1.0))
    pts += [("speed for 435 CFM", 0.0, "uniform", a["k_p"], a["speed_ratio"]) for a in sp["answers"]]
    rows, worst = [], 0.0
    for name, D, mode, kp, sr in pts:
        o = balanced(modified(base, D, mode, r_tip, omega=B.OMEGA * sr), kp)
        q2, t2, p2 = second_opinion(base, D, mode, r_tip, kp, omega=B.OMEGA * sr)
        dev = [100.0 * (x / y - 1.0) for x, y in ((q2, o["cfm"]), (t2, o["thrust_N"]), (p2, o["shaft_power_W"]))]
        worst = max(worst, max(abs(x) for x in dev))
        rows.append({"point": name, "D_deg": D, "k_p": kp, "rpm": f(B.RPM * sr, 0), "cfm": f(o["cfm"], 2),
                     "cfm_second_solve": f(q2, 2), "difference_pct_flow_thrust_power": [f(x, 3) for x in dev]})
    R["verification"]["second_solve"] = {"what": second_opinion.__doc__, "largest_difference_pct": f(worst, 3),
                                         "rows": rows}
    log("second, independent solve of %d points: largest difference %.3f %%" % (len(rows), worst))

    R = {"meta": R["meta"], "verification": R["verification"], "answers": ans, "pitch": R["pitch"],
         "pitch_sensitivities": R["pitch_sensitivities"], "speed": R["speed"]}
    R["meta"]["seconds"] = round(time.time() - t0, 1)
    json.dump(R, open(os.path.join(HERE, "whatif.json"), "w"), indent=1)
    log("whatif.json written")
    print_tables(R)


def print_tables(R):
    print("\nUniform offset D: zero-thrust flow (uniform inflow) and balanced flow / blade thrust / shaft power")
    print("| D (deg) | zero-thrust flow (CFM) | k_p 0.50: CFM / N / W | k_p 1.18: CFM / N / W | k_p 2.00: CFM / N / W |")
    print("|---|---|---|---|---|")
    for mode in ("uniform", "outer_only"):
        if mode == "outer_only":
            print("\nOuter blade only (0 at 75 mm to D at the tip)")
        for row in R["pitch"][mode]["table"]:
            print("| %g | %.0f | %s |" % (row["D_deg"], row["zero_thrust_flow_cfm_uniform_inflow"], " | ".join(
                "%.0f / %.2f / %.1f" % (b["cfm"], b["blade_thrust_N"], b["shaft_power_W"]) for b in row["balanced"])))
    for mode in ("uniform", "outer_only"):
        for a in R["pitch"][mode]["answers"]:
            print(mode, "k_p", a["k_p"], "->", a["note"])
            for key in ("at_target", "at_max_flow"):
                if key in a:
                    t = a[key]
                    print("   %s: %.1f CFM, %.3f N, %.2f W, alpha %.1f..%.1f deg, share of |thrust| %s" % (
                        key, t["cfm"], t["blade_thrust_N"], t["shaft_power_W"], t["alpha_min_deg"],
                        t["alpha_max_deg"], {k: v["share_of_abs_thrust"] for k, v in t["rests_on"].items()
                                             if "share_of_abs_thrust" in v}))
    for a in R["answers"]["speed"]:
        print("speed k_p", a["k_p"], {k: v for k, v in a.items() if k != "k_p"})
    for mode in ("uniform", "outer_only"):
        for e in R["pitch_sensitivities"]["envelope"][mode]:
            print("one-at-a-time changes,", mode, e)


if __name__ == "__main__":
    main()
