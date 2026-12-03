#!/usr/bin/env python3
"""Reviewer's driver: imports analysis/bemt/bemt.py and analysis/cascade/cascade.py as modules (their main() is
NOT called, so nothing is written into their directories) and reruns / perturbs their models.
Output: theirs.json in this directory.   Run: python3 analysis/review_analytic/run_theirs.py  (about 1-2 min)"""
import os, sys, json, math, time
sys.dont_write_bytecode = True
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
AN = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(AN, "bemt")); sys.path.insert(0, os.path.join(AN, "cascade"))
import numpy as np
import bemt as A
import cascade as B

out = {"A": {}, "B": {}}
t0 = time.time()

def a_run(key, d, **kw):
    r, g, st = A.solve(key, d, **kw)
    rad = r["radial"]
    return dict(Q=r["Q"], cfm=r["cfm"], P=r["power"], T=r["thrust"], J=r["jet_momentum"], idle=r["strips_idle"],
                multi=r["strips_multi_root"], eres=r["energy_residual"], mres=r["momentum_residual"]), rad

print("=== A (bemt) baseline reproduction ===")
for key in ("ring", "ring_duct", "open"):
    for d in ("CCW", "CW"):
        r, _ = a_run(key, d)
        out["A"]["%s_%s" % (key, d)] = r
        print("A %-9s %-3s Q=%.4f cfm=%6.1f P=%.2f T=%.3f J=%.3f idle=%d multi=%d" % (key, d, r["Q"], r["cfm"], r["P"], r["T"], r["J"], r["idle"], r["multi"]))

print("=== A: swirl terms on, sigma_d scan (ring) ===")
for d in ("CCW", "CW"):
    for sd in (0.5, 0.577, 0.65, 0.84, 1.0):
        for sw in (False, True):
            r, _ = a_run("ring", d, case_kw=dict(sigma_d=sd, swirl_pressure=sw))
            out["A"]["ring_%s_sd%.3f_sw%d" % (d, sd, sw)] = r
            print("A ring %-3s sigma_d=%.3f (K_tot=%.2f) swirl=%d  cfm=%6.1f P=%.2f T=%.3f idle=%d multi=%d" % (
                d, sd, 1 / sd ** 2, sw, r["cfm"], r["P"], r["T"], r["idle"], r["multi"]))

print("=== A: open CW with swirl terms: which root / why no solution ===")
for root in ("high", "low"):
    r, rad = a_run("open", "CW", case_kw=dict(swirl_pressure=True), root=root)
    print("A open CW swirl on root=%s cfm=%.1f idle=%d" % (root, r["cfm"], r["idle"]))

print("=== A: against-camber model off / CW section variants (ring B) ===")
for lab, par in (("base", {}), ("no collapse (h_full huge)", dict(h_full=1e3)), ("collapse plateau 0.5/k_bluff 1", dict(c_inv=0.5, k_bluff=1.0, g2=0.6)),
                 ("eta_0=0.75", dict(eta_0=0.75)), ("no extra collapsed drag", dict(c_dinv=0.0))):
    for d in ("CCW", "CW"):
        r, _ = a_run("ring", d, par=par)
        out["A"]["ring_%s_%s" % (d, lab)] = r
        print("A ring %-3s %-32s cfm=%6.1f P=%.2f T=%.3f" % (d, lab, r["cfm"], r["P"], r["T"]))

print("=== A: tip loss off (ring B, open) ===")
for key in ("ring",):
    for d in ("CCW", "CW"):
        r, _ = a_run(key, d, case_kw=dict(tiploss=0.0))
        out["A"]["%s_%s_F1" % (key, d)] = r
        print("A %s %-3s F=1 cfm=%6.1f" % (key, d, r["cfm"]))
print("A time %.0f s" % (time.time() - t0))

print("=== B (cascade) baseline reproduction ===")
t0 = time.time()
geo = B.Geometry()
def b_run(d, K, **par):
    rot = B.Rotor(d, geo, **par)
    r = rot.operate(K_tot=K)
    return dict(Q=r["Q"], cfm=r["cfm"], P=r["shaft_power_W"], T=r["thrust_N"], nosol=r["n_no_solution"], capped=r["n_main_lift_capped"]), r
for d in ("CCW", "CW"):
    for K in (1.0, 1.5, 2.37, 3.0, 4.0):
        for sre in (True, False):
            r, full = b_run(d, K, swirl_equilibrium=sre)
            out["B"]["%s_K%.2f_sre%d" % (d, K, sre)] = r
            print("B %-3s K_tot=%.2f SRE=%d cfm=%6.1f P=%.2f T=%.3f nosol=%d capped=%d" % (d, K, sre, r["cfm"], r["P"], r["T"], r["nosol"], r["capped"]))
print("=== B: section-model variants at K_tot=3 ===")
for lab, par in (("base", {}), ("k_c=0.58", dict(k_c=0.58)), ("cl_max CW 0.5", dict(cl_max={"CCW": 1.1, "CW": 0.5})),
                 ("cl_max CW 0.35", dict(cl_max={"CCW": 1.1, "CW": 0.35})), ("k_le=0.5", dict(k_le=0.5)), ("F=1", dict(tip="none")),
                 ("drag x3", dict(drag_factor=3.0))):
    for d in ("CCW", "CW"):
        r, _ = b_run(d, 3.0, **par)
        out["B"]["K3_%s_%s" % (d, lab)] = r
        print("B %-3s %-18s cfm=%6.1f P=%.2f T=%.3f capped=%d" % (d, lab, r["cfm"], r["P"], r["T"], r["capped"]))
print("B time %.0f s" % (time.time() - t0))
json.dump(out, open(os.path.join(HERE, "theirs.json"), "w"), indent=1)
