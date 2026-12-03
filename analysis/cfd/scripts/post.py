#!/usr/bin/env python3
"""Convergence history (CSV) and summary (JSON) of one run directory.

  post.py runs/ring_ccw_h077 [--avg 200]

Writes <run>/history.csv and <run>/summary.json and prints the summary.
A run whose flow rate is not settled (band over 2 % or drift over 1 %) is tested for a limit cycle (autocorrelation of
the flow rate over the last 600 iterations); if there is one, every mean is taken over whole cycles ("limit_cycle").
Sign conventions in the outputs:
  Q_minus  = sum(phi) on patch plenumMinus [m3/s]: > 0 means the air LEAVES the domain on the -Z side, i.e. the
             air moves toward -Z through the ring.  Q_plus = the same for plenumPlus.  Q_minus + Q_plus = mass defect.
  Q_ringTop / Q_ringBottom = integral of U.n (n = +Z) over the cut planes z = +4.1 mm / -39.1 mm inside the ring.
  F, M = force / moment of the fluid ON the rotor (pressure + viscous), rho = 1.2.  shaft power = -Mz * omega_z.
"""
import argparse, glob, json, math, os, re, sys
import numpy as np

RHO = 1.20
CFM = 2118.88


def read_dat(run, name, fname):
    """merge postProcessing/<name>/<t>/<fname>*.dat (restarts); later files override earlier iterations"""
    files = sorted(glob.glob(os.path.join(run, "postProcessing", name, "*", fname + "*.dat")), key=os.path.getmtime)
    rows = {}
    for f in files:
        for line in open(f):
            if line.startswith("#") or not line.strip():
                continue
            v = re.sub(r"[()]", " ", line).split()
            try:
                rows[int(float(v[0]))] = [float(x) if x not in ("N/A",) else float("nan") for x in v[1:]]
            except ValueError:
                continue
    return rows


def cycle_stats(q):
    """period of a limit cycle in the series q (autocorrelation); None if there is no clear cycle"""
    x = q - q.mean()
    if len(x) < 60 or x.std() == 0:
        return None
    ac = np.correlate(x, x, "full")[len(x) - 1:]
    ac = ac / ac[0]
    neg = np.where(ac < 0)[0]
    if len(neg) == 0 or neg[0] >= len(x) // 2:
        return None
    k = int(neg[0] + np.argmax(ac[neg[0]:len(x) // 2]))
    if ac[k] < 0.3 or k < 4:
        return None
    return {"period_iterations": k, "cycles_averaged": int(len(q) // k), "autocorrelation_at_period": float(ac[k]),
            "window_iterations": int(len(q))}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--avg", type=int, default=200)
    a = ap.parse_args()
    run = a.run.rstrip("/")
    mrf = open(os.path.join(run, "constant", "MRFProperties")).read()
    omega = float(re.search(r"omega\s+([-0-9.eE+]+)", mrf).group(1))
    qm = read_dat(run, "QplenumMinus", "surfaceFieldValue"); qp = read_dat(run, "QplenumPlus", "surfaceFieldValue")
    qt = read_dat(run, "QringTop", "surfaceFieldValue"); qb = read_dat(run, "QringBottom", "surfaceFieldValue")
    fo = read_dat(run, "forcesRotor", "force"); mo = read_dat(run, "forcesRotor", "moment")
    si, head = {}, None                       # solverInfo has text columns: parse by header
    for f in sorted(glob.glob(os.path.join(run, "postProcessing", "solverInfo", "*", "solverInfo*.dat")), key=os.path.getmtime):
        for line in open(f):
            if line.startswith("# Time"):
                head = line[1:].split()
            elif not line.startswith("#") and line.strip() and head:
                v = line.split()
                try:
                    si[int(float(v[0]))] = {h: float(v[k]) for k, h in enumerate(head) if h.endswith("_initial") and k < len(v)}
                except ValueError:
                    pass
    its = sorted(set(qm) & set(fo) & set(mo))
    hdr = ["iter", "Q_minus_m3s", "Q_plus_m3s", "Q_ringTop_m3s", "Q_ringBottom_m3s", "Fx_N", "Fy_N", "Fz_N",
           "Fz_pressure_N", "Fz_viscous_N", "Mz_Nm", "Mz_pressure_Nm", "Mz_viscous_Nm", "shaft_power_W"]
    H = []
    for i in its:
        f, m = fo[i], mo[i]
        zt = qt.get(i, [float("nan")]); zb = qb.get(i, [float("nan")])
        # sampled plane gives the vector integral of U.n dA -> last component for normal +Z (or a scalar)
        H.append([i, qm[i][0], qp[i][0], zt[-1], zb[-1], f[0], f[1], f[2], f[5], f[8], m[2], m[5], m[8], -m[2] * omega])
    H = np.array(H)
    discs = {}                                  # "open" case: flux (normal +Z) through discs at the rotor plane
    for nm in ("TipTop", "TipBottom", "RingTop", "RingBottom"):
        d = read_dat(run, "Qdisc" + nm, "surfaceFieldValue")
        if d:
            discs[nm] = d
            hdr.append(f"Q_disc{nm}_m3s")
            H = np.c_[H, [d.get(int(i), [float("nan")])[-1] for i in H[:, 0]]]
    with open(os.path.join(run, "history.csv"), "w") as fh:
        fh.write(",".join(hdr) + "\n")
        for r in H:
            fh.write(f"{int(r[0])}," + ",".join(f"{x:.8g}" for x in r[1:]) + "\n")
    if si:                                                    # residual history as a second CSV
        keys = [h for h in head if h.endswith("_initial")]
        with open(os.path.join(run, "residuals.csv"), "w") as fh:
            fh.write("iter," + ",".join(keys) + "\n")
            for i in sorted(si):
                fh.write(f"{i}," + ",".join(f"{si[i].get(k, float('nan')):.6g}" for k in keys) + "\n")
    n = min(a.avg, len(H) // 2)
    cyc = None
    for attempt in (0, 1):      # second pass only for a run that ends in a limit cycle: average over whole cycles
        last, h1, h2 = H[-n:], H[-n:-n // 2], H[-n // 2:]
        col = {h: k for k, h in enumerate(hdr)}
        mean = lambda c, blk=last: float(np.nanmean(blk[:, col[c]]))
        Qm, Qp = mean("Q_minus_m3s"), mean("Q_plus_m3s")
        toward_minus = (Qm - Qp) > 0                     # air leaves on the -Z side and enters on the +Z side
        # The flux through the UPSTREAM (inflow) plenum boundary is the quiet, reliable monitor of the flow through the
        # ring: the downstream boundary flux carries the iteration-to-iteration continuity noise of the jet / entrainment
        # region (its mean agrees, see mass balance).
        cu, cd = (2, 1) if toward_minus else (1, 2)      # columns of the upstream / downstream patch flux
        qu = -last[:, cu]                                # > 0
        Q = float(qu.mean())
        band = (float(qu.min()), float(qu.max()))
        drift = 100.0 * (float((-h2[:, cu]).mean()) - float((-h1[:, cu]).mean())) / Q
        variation = 100.0 * (band[1] - band[0]) / Q
        qd = last[:, cd]
        sgn = -1.0 if toward_minus else 1.0              # ring planes have n = +Z
        out = {
            "run": os.path.basename(run), "omega_z_rad_s": omega, "direction": "CCW" if omega > 0 else "CW",
            "iterations": int(H[-1, 0]), "averaged_over_last_iterations": int(n),
            "Q_m3s": Q, "cfm": Q * CFM, "air_moves_toward": "-Z" if toward_minus else "+Z",
            "Q_definition": "volume flux entering through the upstream plenum boundary = flux through the ring",
            "Q_band_m3s": list(band),
            "Q_variation_last_iters_percent": variation,
            "Q_drift_between_halves_percent": drift,
            "Q_downstream_boundary_mean_m3s": float(qd.mean()),
            "Q_downstream_boundary_band_m3s": [float(qd.min()), float(qd.max())],
            "Q_ringTop_plane_m3s": sgn * mean("Q_ringTop_m3s"), "Q_ringBottom_plane_m3s": sgn * mean("Q_ringBottom_m3s"),
            "mass_balance_defect_m3s": float(np.mean(last[:, 1] + last[:, 2])),
            "mass_balance_defect_percent": 100.0 * float(np.mean(last[:, 1] + last[:, 2])) / Q,
            "torque_Mz_on_rotor_Nm": mean("Mz_Nm"), "torque_pressure_Nm": mean("Mz_pressure_Nm"),
            "torque_viscous_Nm": mean("Mz_viscous_Nm"), "torque_Nm": abs(mean("Mz_Nm")),
            "shaft_power_W": mean("shaft_power_W"),
            "shaft_power_band_W": [float(last[:, col["shaft_power_W"]].min()), float(last[:, col["shaft_power_W"]].max())],
            "thrust_Fz_on_rotor_N": mean("Fz_N"), "thrust_N": abs(mean("Fz_N")),
            "thrust_pressure_N": mean("Fz_pressure_N"), "thrust_viscous_N": mean("Fz_viscous_N"),
        }
        if discs:                                   # open rotor: the boundary fluxes are not the rotor flow
            dm = {nm: mean(f"Q_disc{nm}_m3s") for nm in discs}
            sg = -1.0 if (dm["TipTop"] + dm["TipBottom"]) < 0 else 1.0
            out["air_moves_toward"] = "-Z" if sg < 0 else "+Z"
            qt_ = sg * (last[:, col["Q_discTipTop_m3s"]] + last[:, col["Q_discTipBottom_m3s"]]) / 2.0
            qt_ = qt_[~np.isnan(qt_)]
            hq = len(qt_) // 2
            Q = float(qt_.mean())
            out.update({
                "Q_m3s": Q, "cfm": Q * CFM,
                "Q_definition": "open rotor: flux through the disc r <= 105.4 mm (tip radius), mean of the planes z = +4.1 mm "
                                "and z = -39.1 mm (sampled cell values on a 2 mm disc mesh, every 5th iteration)",
                "Q_band_m3s": [float(qt_.min()), float(qt_.max())],
                "Q_variation_last_iters_percent": 100.0 * float(qt_.max() - qt_.min()) / Q,
                "Q_drift_between_halves_percent": 100.0 * float(qt_[hq:].mean() - qt_[:hq].mean()) / Q,
                "Q_disc_tip_radius_upstream_plane_m3s": sg * (dm["TipTop"] if sg < 0 else dm["TipBottom"]),
                "Q_disc_tip_radius_downstream_plane_m3s": sg * (dm["TipBottom"] if sg < 0 else dm["TipTop"]),
                "Q_disc_ring_radius_upstream_plane_m3s": sg * (dm["RingTop"] if sg < 0 else dm["RingBottom"]),
                "Q_disc_ring_radius_downstream_plane_m3s": sg * (dm["RingBottom"] if sg < 0 else dm["RingTop"]),
            })
            for k in ("Q_downstream_boundary_mean_m3s", "Q_downstream_boundary_band_m3s", "Q_ringTop_plane_m3s",
                      "Q_ringBottom_plane_m3s"):
                out.pop(k, None)
            drift, variation = out["Q_drift_between_halves_percent"], out["Q_variation_last_iters_percent"]
        out["converged"] = bool(abs(drift) < 1.0 and variation < 2.0)
        if attempt == 0 and not out["converged"] and not discs:
            cyc = cycle_stats(-H[-min(600, len(H) - 100):, cu])
            if cyc:
                n = cyc["cycles_averaged"] * cyc["period_iterations"]
                continue
        break
    out["limit_cycle"] = cyc
    if cyc:
        out["Q_note"] = (f"the run ends in a limit cycle of about {cyc['period_iterations']} iterations: all means are over the "
                         f"last {cyc['cycles_averaged']} whole cycles, the band is the range within them")
    # y+ (last write)
    yp = {}
    for f in sorted(glob.glob(os.path.join(run, "postProcessing", "yPlus", "*", "yPlus*.dat")), key=os.path.getmtime):
        for line in open(f):
            if line.startswith("#") or not line.strip():
                continue
            v = line.split()
            yp[v[1]] = {"iter": int(float(v[0])), "min": float(v[2]), "max": float(v[3]), "average": float(v[4])}
    out["yPlus"] = yp
    if si:
        out["residuals_initial_last_iter"] = si[max(si)]
    # back pressure from the p file
    try:
        ptxt = open(os.path.join(run, "0.orig", "p")).read()
        p0 = {m.group(1): float(m.group(2)) for m in re.finditer(r"(plenum\w+) \{ type totalPressure; p0 uniform ([-0-9.eE+]+)", ptxt)}
        out["p0_plenumMinus_Pa"] = p0.get("plenumMinus", 0.0) * RHO; out["p0_plenumPlus_Pa"] = p0.get("plenumPlus", 0.0) * RHO
        down = "plenumMinus" if toward_minus else "plenumPlus"; up = "plenumPlus" if toward_minus else "plenumMinus"
        out["back_pressure_Pa"] = (p0.get(down, 0.0) - p0.get(up, 0.0)) * RHO
    except Exception as e:
        out["back_pressure_Pa"] = None
    m = re.findall(r"ExecutionTime = ([0-9.]+) s", open(os.path.join(run, "log.simpleFoam")).read())
    out["wallclock_note"] = f"last ExecutionTime in log {m[-1]} s" if m else ""
    json.dump(out, open(os.path.join(run, "summary.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


main()
