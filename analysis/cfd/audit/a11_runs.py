#!/usr/bin/env python3
"""Audit step: evaluate the two audit runs (omega doubled; box twice as wide and deep) against the stored coarse baseline."""
import numpy as np, glob, re, json
CFD = "/home/user/fan-impeller-cad/analysis/cfd"; CFM = 2118.88


def series(case, fo, col=1):
    rows = []
    for f in sorted(glob.glob(f"{case}/postProcessing/{fo}/*/*.dat")):
        for l in open(f):
            if l.startswith("#"):
                continue
            rows.append([float(x) for x in re.sub(r"[()]", " ", l).split()])
    a = np.array(rows)
    d = {}
    for r in a:                      # later files overwrite earlier ones for the same iteration
        d[r[0]] = r
    a = np.array([d[k] for k in sorted(d)])
    return a


def evaluate(case, omega, n=150, moment_file="moment", force_file="force"):
    qp = series(case, "QplenumPlus"); qm = series(case, "QplenumMinus")
    F = np.array([r for r in series(case, "forcesRotor") if True])
    # forces dir holds force.dat and moment.dat with the same layout; read separately
    def one(name):
        rows = {}
        for f in sorted(glob.glob(f"{case}/postProcessing/forcesRotor/*/{name}*.dat")):
            for l in open(f):
                if l.startswith("#"):
                    continue
                v = [float(x) for x in re.sub(r"[()]", " ", l).split()]
                rows[v[0]] = v
        return np.array([rows[k] for k in sorted(rows)])
    Fo, Mo = one("force"), one("moment")
    return dict(iterations=[float(qp[0, 0]), float(qp[-1, 0])],
                Q_upstream_boundary_m3s=float(-qp[-n:, 1].mean()), Q_upstream_band=[float(-qp[-n:, 1].max()), float(-qp[-n:, 1].min())],
                Q_downstream_boundary_m3s=float(qm[-n:, 1].mean()), cfm=float(-qp[-n:, 1].mean() * CFM),
                thrust_Fz_N=float(Fo[-n:, 3].mean()), torque_Mz_Nm=float(Mo[-n:, 3].mean()), shaft_power_W=float(abs(Mo[-n:, 3].mean()) * abs(omega)))


out = {}
out["baseline_ring_ccw_h102 (stored run, 1250 rpm)"] = evaluate(f"{CFD}/runs/ring_ccw_h102", 130.899694, 200)
out["audit_ring_ccw_h102_w2 (omega x 2 = 2500 rpm, restart, 400 it)"] = evaluate(f"{CFD}/audit/ring_ccw_h102_w2", 261.799388, 150)
out["audit_ring_ccw_big_h102 (box 2x wide, 2x deep, fresh, 700 it)"] = evaluate(f"{CFD}/audit/ring_ccw_big_h102", 130.899694, 200)
b, w, g = list(out.values())
out["ratios_w2_over_baseline"] = dict(Q=w["Q_upstream_boundary_m3s"] / b["Q_upstream_boundary_m3s"], thrust=w["thrust_Fz_N"] / b["thrust_Fz_N"],
                                      torque=w["torque_Mz_Nm"] / b["torque_Mz_Nm"], power=w["shaft_power_W"] / b["shaft_power_W"],
                                      expected="2 / 4 / 4 / 8")
out["ratios_big_over_baseline"] = dict(Q=g["Q_upstream_boundary_m3s"] / b["Q_upstream_boundary_m3s"], thrust=g["thrust_Fz_N"] / b["thrust_Fz_N"],
                                       torque=g["torque_Mz_Nm"] / b["torque_Mz_Nm"], power=g["shaft_power_W"] / b["shaft_power_W"])
print(json.dumps(out, indent=1))
json.dump(out, open(f"{CFD}/audit/a11_runs.json", "w"), indent=1)
