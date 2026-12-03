#!/usr/bin/env python3
"""Radial distribution of the pressure force / torque on the blade patch (per 10 mm of radius, all six blades).
   blade_loading.py recon/<run> ...   -> printed table and checks/<run>_blade_loading.json"""
import sys, os, re, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from foamread import Mesh
RHO = 1.2
for case in sys.argv[1:]:
    run = os.path.basename(case.rstrip("/"))
    T = sorted((float(t), t) for t in os.listdir(case) if re.fullmatch(r"[0-9.]+", t) and float(t) > 0)[-1][1]
    m = Mesh(case); p, _ = m.vol_scalar(T, "p")
    omega = float(re.search(r"omega\s+([-0-9.eE+]+)", open(f"{case}/constant/MRFProperties").read()).group(1))
    s, n = m.patches["rotorBlades"]
    Sf, cf = m.Sf[s:s + n], m.Cf[s:s + n]; f = RHO * p[m.owner[s:s + n]][:, None] * Sf
    r = np.hypot(cf[:, 0], cf[:, 1]); mz = cf[:, 0] * f[:, 1] - cf[:, 1] * f[:, 0]
    edges = np.array([0.0398, 0.050, 0.060, 0.070, 0.080, 0.090, 0.100, 0.1055])
    fz = np.histogram(r, edges, weights=f[:, 2])[0]; tq = np.histogram(r, edges, weights=mz)[0]
    print(f"== {run}: blade pressure force by radius (N, + = toward +Z) and shaft power (W)")
    for i in range(len(fz)):
        print(f"   r {edges[i]*1e3:5.1f}-{edges[i+1]*1e3:5.1f} mm  Fz {fz[i]:+.4f}  power {-tq[i]*omega:+.3f}")
    print(f"   total Fz {fz.sum():+.4f}  power {-tq.sum()*omega:+.3f}")
    json.dump({"r_edges_mm": (edges * 1e3).tolist(), "Fz_N": fz.tolist(), "power_W": (-tq * omega).tolist()},
              open(f"checks/{run}_blade_loading.json", "w"), indent=1)
