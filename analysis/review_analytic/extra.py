#!/usr/bin/env python3
"""Reviewer: a few extra perturbations of the own model (CW lift level, rotational stall delay proxy, swirl credit).
Output extra.json.  About 5 s."""
import os, sys, json, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import review_calc as R
out = {}
geo = R.Geo()
for d in ("CW", "CCW"):
    for lab, par in (("base", {}), ("CW lift cap 0.35 (A-like plateau)", dict(clmax_cw=0.35)), ("CW lift cap 0.80 (B-like, stall delay)", dict(clmax_cw=0.80)),
                     ("CW suction loss halved, no bubble drag", dict(ks={"CCW": 0.5, "CW": 0.5}, cd_extra={"CCW": 0.0, "CW": 0.0})),
                     ("CCW all edge suction lost (B-like)", dict(ks={"CCW": 1.0, "CW": 1.0}))):
        ro = R.Rotor(d, geo, par)
        for name, sd in (("K3.0", 1 / math.sqrt(3.0)), ("K4.0", 0.5), ("K1.0", 1.0)):
            for sw in ("none", "sre", "full"):
                r = ro.run(sd, "glauert", sw)
                out["%s|%s|%s|%s" % (d, lab, name, sw)] = dict(cfm=r["cfm"], T=r["T"], P=r["P"], idle=r["idle"])
        print("%-3s %-42s K3: none %5.0f sre %5.0f full %5.0f%s | K4: none %5.0f sre %5.0f | K1: full %5.0f" % (
            d, lab, out["%s|%s|K3.0|none" % (d, lab)]["cfm"], out["%s|%s|K3.0|sre" % (d, lab)]["cfm"], out["%s|%s|K3.0|full" % (d, lab)]["cfm"],
            "*" if out["%s|%s|K3.0|full" % (d, lab)]["idle"] else " ",
            out["%s|%s|K4.0|none" % (d, lab)]["cfm"], out["%s|%s|K4.0|sre" % (d, lab)]["cfm"], out["%s|%s|K1.0|full" % (d, lab)]["cfm"]))
# nozzle-like reference for the catalogue comparison: K_tot 1, no tip loss
for d in ("CCW", "CW"):
    r = R.Rotor(d, geo).run(1.0, "none", "full")
    out["nozzle|%s" % d] = dict(cfm=r["cfm"], T=r["T"], P=r["P"], FN=r["Q"] / (R.RPM / 60 * (2 * geo.r_tip) ** 3))
    print("nozzle-like (K_tot 1, F = 1) %s: %.0f CFM, Q/(nD^3) = %.2f" % (d, r["cfm"], out["nozzle|%s" % d]["FN"]))
# wall suction needed by each closure against what a flat wall can give (CCW, own model, full swirl terms)
ro = R.Rotor("CCW", geo)
for sd in (1.0, 0.816, 0.65, 0.577, 0.541, 0.5):
    r = ro.run(sd, "glauert", "full")
    need = R.RHO * r["mom2"] * (1 / sd - 1 / (2 * sd ** 2))
    cw_lo, cw_hi = 1 / (8 * math.pi * R.R_RING ** 2), 0.2978 / (math.pi * R.R_RING ** 2)
    # the same strip equations also describe a PARALLEL jet with an inlet loss of (K_tot - 1) heads (B's duct-like
    # closure); that flow needs  J - T = rho sum(v^2 dA) (1 - K_tot / 2)  as forward suction
    need_par = R.RHO * r["mom2"] * (1 - 0.5 / sd ** 2) if sd > 0.75 else None
    out["wallneed|%.3f" % sd] = dict(K=1 / sd ** 2, cfm=r["cfm"], T=r["T"], need_N=need, need_parallel_with_inlet_loss_N=need_par,
                                     avail_lo_N=cw_lo * R.RHO * r["Q"] ** 2, avail_hi_N=cw_hi * R.RHO * r["Q"] ** 2)
    print("sigma_d %.3f K %.2f: Q %.0f CFM, blade thrust %.3f N, wall suction NEEDED %.3f N, flat wall can give %.3f-%.3f N" % (
        sd, 1 / sd ** 2, r["cfm"], r["T"], need, cw_lo * R.RHO * r["Q"] ** 2, cw_hi * R.RHO * r["Q"] ** 2))
json.dump(out, open(os.path.join(HERE, "extra.json"), "w"), indent=1)
