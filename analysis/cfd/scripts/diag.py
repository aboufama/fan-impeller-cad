#!/usr/bin/env python3
"""Momentum diagnosis of a free-delivery run -> <run>/diagnosis.json

  diag.py runs/ring_ccw_h077 [runs/... ...]

Needs the output of the function objects of `make_case.py run --diag` (new runs) or of
`simpleFoam -postProcess -dict system/diagDict -latestTime` (old runs, see scripts/queue5.sh): forces on the blades,
the hub, the ring (patch baffleRing = opening + lips) and the wall, and planes 0.1 m and 0.3 m outside the opening.

All forces are given IN THE FLOW DIRECTION as the force of the body ON THE AIR (positive = the body pushes the air
downstream), so they can be compared with the momentum flux of the jet.
  duct limit     : jet leaves at the opening area A_ring; rotor carries half of the total force; Q = sqrt(F_tot A_ring / rho)
  propeller limit: free slipstream that contracts to half the disc area; the rotor carries all of the force;
                   Q through the disc = sqrt(F_rotor A_disc / (2 rho))
"""
import glob, json, math, os, re, sys
import numpy as np
from scipy.interpolate import griddata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from variants import VARIANTS, R_TIP, R_HUB
RHO = 1.20


def force_series(run, name):
    rows = {}
    for f in sorted(glob.glob(os.path.join(run, "postProcessing", name, "*", "force*.dat")), key=os.path.getmtime):
        for line in open(f):
            if line.startswith("#") or not line.strip():
                continue
            v = re.sub(r"[()]", " ", line).split()
            try:
                rows[int(float(v[0]))] = [float(x) for x in v[1:10]]
            except ValueError:
                pass
    return rows


def fz(run, name, n):
    """mean z-force of the fluid on the patches over the last n recorded iterations: total, pressure, viscous"""
    r = force_series(run, name)
    if not r:
        return None
    a = np.array([r[i] for i in sorted(r)][-n:])
    return {"total": float(a[:, 2].mean()), "pressure": float(a[:, 5].mean()), "viscous": float(a[:, 8].mean()),
            "samples": int(len(a))}


def jet(run, tag, s, sub="jetPlanes", rmax=0.50):
    d = [x for x in glob.glob(os.path.join(run, "postProcessing", sub, "*")) if os.path.isdir(x)]
    if not d:
        return None
    d = max(d, key=lambda x: float(os.path.basename(x)))
    if not os.path.exists(os.path.join(d, f"U_{tag}.raw")):
        return None
    U = np.loadtxt(os.path.join(d, f"U_{tag}.raw"), comments="#"); P = np.loadtxt(os.path.join(d, f"p_{tag}.raw"), comments="#")
    dr = 0.0025 if rmax > 0.3 else 0.001
    r = np.arange(dr / 2, rmax, dr); th = np.deg2rad(np.arange(1.0, 360, 2.0))
    R, T = np.meshgrid(r, th, indexing="ij")
    X, Y = R * np.cos(T), R * np.sin(T)
    g = lambda A, c: np.nan_to_num(griddata(A[:, :2], A[:, c], (X, Y), method="linear"))
    u = s * g(U, 5); p = RHO * g(P, 3)
    ut = -g(U, 3) * np.sin(T) + g(U, 4) * np.cos(T)
    dA = (R * dr * np.deg2rad(2.0))
    up = np.clip(u, 0, None)
    J = RHO * float((u * u * dA).sum()); Jf = RHO * float((up * up * dA).sum())
    Pint = float((p * dA).sum()); Qf = float((up * dA).sum()); Qnet = float((u * dA).sum())
    jr = RHO * (up * up * dA).sum(axis=1); cj = np.cumsum(jr) / max(jr.sum(), 1e-30)
    um = u.mean(axis=1)
    ur = g(U, 3) * np.cos(T) + g(U, 4) * np.sin(T)
    Aeq = RHO * Qf ** 2 / Jf if Jf > 0 else float("nan")
    return {"z_m": float(U[0, 2]), "integrated_within_radius_m": rmax,
            "momentum_flux_N": J, "pressure_integral_N": Pint, "impulse_N": J + Pint,
            "Q_forward_m3s": Qf, "Q_net_within_radius_m3s": Qnet, "radial_momentum_flux_N": RHO * float((np.abs(u) * np.abs(ur) * dA).sum()),
            "top_hat_equivalent_diameter_mm": 2e3 * math.sqrt(Aeq / math.pi) if Jf > 0 else None,
            "top_hat_equivalent_velocity_ms": Jf / (RHO * Qf) if Qf > 0 else None,
            "radius_of_50pct_momentum_mm": 1e3 * float(np.interp(0.5, cj, r)),
            "radius_of_90pct_momentum_mm": 1e3 * float(np.interp(0.9, cj, r)),
            "peak_azimuthal_mean_velocity_ms": float(um.max()), "radius_of_peak_mm": 1e3 * float(r[um.argmax()]),
            "swirl_angular_momentum_flux_Nm": RHO * float((u * ut * R * dA).sum())}


def diagnose(run):
    run = run.rstrip("/")
    name = os.path.basename(run)
    S = json.load(open(os.path.join(run, "summary.json")))
    variant = name.split("_")[0]
    is_open = variant == "open"
    v = VARIANTS["ring" if is_open else variant]
    s = -1.0 if S["air_moves_toward"] == "-Z" else 1.0
    n = S["averaged_over_last_iterations"]
    Q = S["Q_m3s"]
    parts = {}
    for key, fo in (("rotor", "forcesRotor"), ("blades", "forcesBlades"), ("hub", "forcesHub"), ("ring", "forcesRing"),
                    ("wall", "forcesWall")):
        f = fz(run, fo, n)
        if f:                                       # force of the body on the air, in the flow direction
            parts[key] = {k: (-s * f[k] if k != "samples" else f[k]) for k in f}
    Frot = parts["rotor"]["total"]
    Ftot = Frot + sum(parts[k]["total"] for k in ("ring", "wall") if k in parts)
    A_ring = math.pi * v["R"] ** 2; A_disc = math.pi * R_TIP ** 2; A_hub = math.pi * R_HUB ** 2
    side = "Minus" if s < 0 else "Plus"
    jets = {d: jet(run, f"jet{side}{d}", s) for d in ("01", "03")}
    jex = jet(run, f"planeZexit{side}", s, sub="planes", rmax=0.199)       # 1 mm outside the downstream end of the opening
    out = {"run": name, "variant": variant, "direction": S["direction"], "air_moves_toward": S["air_moves_toward"],
           "Q_m3s": Q, "force_on_air_in_flow_direction_N": parts,
           "F_rotor_N": Frot, "F_total_N": Ftot, "F_rotor_over_F_total": Frot / Ftot if Ftot else None,
           "A_ring_m2": None if is_open else A_ring, "A_disc_m2": A_disc, "A_hub_m2": A_hub,
           "mean_axial_velocity_in_opening_ms": None if is_open else Q / A_ring,
           "mean_axial_velocity_in_opening_minus_hub_ms": None if is_open else Q / (A_ring - A_hub),
           "mean_axial_velocity_bladed_annulus_ms": Q / (A_disc - A_hub),
           "Q_duct_limit_m3s": None if is_open else math.sqrt(max(Ftot, 0) * A_ring / RHO),
           "Q_duct_limit_net_area_m3s": None if is_open else math.sqrt(max(Ftot, 0) * (A_ring - A_hub) / RHO),
           "Q_propeller_limit_m3s": math.sqrt(max(Frot, 0) * A_disc / (2 * RHO)),
           "Q_propeller_limit_net_area_m3s": math.sqrt(max(Frot, 0) * (A_disc - A_hub) / (2 * RHO)),
           "jet_exit_plane": jex, "jet_0p1m": jets["01"], "jet_0p3m": jets["03"]}
    A_ref = A_disc if is_open else A_ring
    if jex and jex["top_hat_equivalent_diameter_mm"]:
        out["jet_area_at_exit_over_opening_area"] = (math.pi * (jex["top_hat_equivalent_diameter_mm"] / 2e3) ** 2) / A_ref
    axial = None
    if jets["01"]:
        j = jets["01"]
        out["impulse_0p1m_over_F_total"] = j["impulse_N"] / Ftot if Ftot else None
        out["impulse_0p3m_over_F_total"] = jets["03"]["impulse_N"] / Ftot if Ftot else None
        out["Q_forward_0p1m_over_Q"] = j["Q_forward_m3s"] / Q
        # an axial jet entrains: its forward flow 0.1 m downstream exceeds Q.  A radial (wall) jet has none left there
        axial = j["Q_forward_m3s"] > 0.7 * Q
        out["discharge"] = "axial jet" if axial else "radial jet along the wall (no axial jet 0.1 m downstream)"
    if not is_open:
        qd, qp = out["Q_duct_limit_m3s"], out["Q_propeller_limit_m3s"]
        out["Q_over_duct_limit"] = Q / qd if qd else None
        out["Q_over_propeller_limit"] = Q / qp if qp else None
        r = out["F_rotor_over_F_total"]
        out["behaves_as"] = ("duct" if r < 0.62 else "propeller in a hole" if r > 0.85 else "between duct and propeller")
        if axial is False:
            out["behaves_as"] = "radial discharge along the wall (net axial force about zero)"
        if Ftot < 0.3 * abs(Frot):                  # no meaningful force split when the net axial force vanishes
            out["F_rotor_over_F_total"] = None; out["Q_over_duct_limit"] = None; out["Q_duct_limit_m3s"] = None
            out["Q_duct_limit_net_area_m3s"] = None
    json.dump(out, open(os.path.join(run, "diagnosis.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    nn = lambda x: float("nan") if x is None else x
    print(f"{'run':22s} {'Q':>6s} {'Frot':>6s} {'Fring':>6s} {'Fwall':>6s} {'Ftot':>6s} {'Fr/Ft':>5s} {'Jex':>6s} {'Iex':>6s} {'Dex':>5s} {'J.1':>6s} {'I.1':>6s} {'I.3':>6s} "
          f"{'D.1':>5s} {'D.3':>5s} {'Qduct':>6s} {'Qprop':>6s}")
    for run in sys.argv[1:]:
        try:
            o = diagnose(run)
        except Exception as e:
            print(f"{os.path.basename(run.rstrip('/')):22s} failed: {e!r}"); continue
        p = o["force_on_air_in_flow_direction_N"]; g = lambda k: p.get(k, {}).get("total", float("nan"))
        j1, j3, je = o["jet_0p1m"] or {}, o["jet_0p3m"] or {}, o["jet_exit_plane"] or {}
        print(f"{o['run']:22s} {o['Q_m3s']:6.4f} {g('rotor'):6.3f} {g('ring'):6.3f} {g('wall'):6.3f} {o['F_total_N']:6.3f} "
              f"{nn(o['F_rotor_over_F_total']):5.2f} {nn(je.get('momentum_flux_N')):6.3f} {nn(je.get('impulse_N')):6.3f} {nn(je.get('top_hat_equivalent_diameter_mm')):5.0f} "
              f"{nn(j1.get('momentum_flux_N')):6.3f} {nn(j1.get('impulse_N')):6.3f} "
              f"{nn(j3.get('impulse_N')):6.3f} {nn(j1.get('top_hat_equivalent_diameter_mm')):5.0f} "
              f"{nn(j3.get('top_hat_equivalent_diameter_mm')):5.0f} {nn(o['Q_duct_limit_m3s']):6.4f} {o['Q_propeller_limit_m3s']:6.4f}  {o.get('behaves_as','')}")
