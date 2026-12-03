#!/usr/bin/env python3
"""Reviewer: bring estimates A and B onto the same closure / tip treatment / swirl terms, step by step, to see what
the A-B gap is made of.  Imports their modules read-only.  Output: reconcile.json.  Run time about 15 s."""
import os, sys, json, math
sys.dont_write_bytecode = True
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
AN = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(AN, "bemt")); sys.path.insert(0, os.path.join(AN, "cascade")); sys.path.insert(0, HERE)
import numpy as np
import bemt as A
import cascade as B
import review_calc as R

out = {}
geoB = B.Geometry()


class RotorGlauert(B.Rotor):
    """Estimate B with the classical (Glauert) use of the tip factor in the axial balance: the blade row must supply
    K q_b on the ACTIVE share F of the annulus, i.e. dps = K * 0.5 rho (F v_b)^2 / F instead of K * 0.5 rho (F v_b)^2."""
    def solve_strip(self, st, dp_back=0.0, extra=0.0, K_tot=None):
        K = self.P["K_tot"] if K_tot is None else K_tot
        U_tip = self.omega * B.R_TIP
        def res(vb):
            s_ = self.state(st, vb)
            return s_["dps"] - dp_back + extra - K * 0.5 * B.RHO * s_["v"] ** 2 / np.maximum(s_["F"], 1e-6)
        grid = np.linspace(0.02, 1.2, 60) * U_tip
        r = res(grid)
        idx = np.where((r[:-1] > 0) & (r[1:] <= 0))[0]
        if len(idx) == 0:
            return None
        lo, hi = grid[idx[-1]], grid[idx[-1] + 1]
        f = lambda v: float(res(np.array([v]))[0])
        from scipy.optimize import brentq
        vb = brentq(f, lo, hi, xtol=1e-7)
        s_ = self.state(st, np.array([vb]))
        return {k: float(v[0]) for k, v in s_.items()}


def b(d, K, cls=B.Rotor, **par):
    r = cls(d, geoB, **par).operate(K_tot=K)
    return dict(cfm=r["cfm"], T=r["thrust_N"], P=r["shaft_power_W"], capped=r["n_main_lift_capped"], nosol=r["n_no_solution"])


def a(d, sd, sw, **par):
    r, _, _ = A.solve("ring", d, par=par, case_kw=dict(sigma_d=sd, swirl_pressure=sw))
    return dict(cfm=r["cfm"], T=r["thrust"], P=r["power"], idle=r["strips_idle"])


def mine(d, sd, tip, sw, par=None):
    r = R.Rotor(d, par=par).run(sd, tip, sw)
    return dict(cfm=r["cfm"], T=r["T"], P=r["P"], idle=r["idle"])


print("Reconciliation at one closure: K_tot = 3.0 (sigma_d = 0.577), ring, per impeller, CFM")
for d in ("CCW", "CW"):
    sd = 1 / math.sqrt(3.0)
    rows = [
        ("A as delivered (sigma_d 0.65, no swirl terms)", a(d, 0.65, False)),
        ("A at K_tot 3.0, no swirl terms", a(d, sd, False)),
        ("A at K_tot 3.0, swirl terms on", a(d, sd, True)),
        ("A at K_tot 3.0, swirl on, camber effectiveness 0.75", a(d, sd, True, eta_0=0.75)),
        ("reviewer, K_tot 3.0, Glauert tip, no swirl terms", mine(d, sd, "glauert", "none")),
        ("reviewer, K_tot 3.0, Glauert tip, full swirl terms", mine(d, sd, "glauert", "full")),
        ("reviewer, K_tot 3.0, Glauert tip, SRE swirl term", mine(d, sd, "glauert", "sre")),
        ("reviewer, K_tot 3.0, B-like tip (F^2), SRE", mine(d, sd, "devries", "sre")),
        ("reviewer, same, camber effectiveness 0.75", mine(d, sd, "devries", "sre", dict(kc={"CCW": 0.75, "CW": 0.75}))),
        ("B at K_tot 3.0, Glauert tip, no SRE", b(d, 3.0, RotorGlauert, swirl_equilibrium=False)),
        ("B at K_tot 3.0, Glauert tip, SRE", b(d, 3.0, RotorGlauert)),
        ("B at K_tot 3.0, Glauert tip, SRE, k_c 0.65", b(d, 3.0, RotorGlauert, k_c=0.65)),
        ("B at K_tot 3.0, own tip (F^2), no SRE", b(d, 3.0, swirl_equilibrium=False)),
        ("B as delivered (K_tot 3.0, F^2, SRE, k_c 0.75)", b(d, 3.0)),
    ]
    for lab, r in rows:
        out["%s|%s" % (d, lab)] = r
        print("  %-3s %-52s %6.1f CFM  T %.3f N  P %.2f W  %s" % (d, lab, r["cfm"], r["T"], r["P"], {k: v for k, v in r.items() if k in ("idle", "capped", "nosol") and v}))

print("\nBoth closures asked for, all three models, same settings where possible (CFM):")
for d in ("CCW", "CW"):
    for name, sd in (("duct-like, K_tot 1.0 (sigma_d 1)", 1.0), ("duct-like + sharp-inlet loss, K_tot 1.5", 1 / math.sqrt(1.5)),
                     ("propeller in wall, K_tot 3.0", 1 / math.sqrt(3.0)), ("momentum-consistent, K_tot 3.4", 1 / math.sqrt(3.4)),
                     ("open propeller in hole, K_tot 4.0 (sigma_d 0.5)", 0.5)):
        K = 1 / sd ** 2
        ra0, ra1 = a(d, sd, False), a(d, sd, True)
        rm0, rm1, rm2 = mine(d, sd, "glauert", "none"), mine(d, sd, "glauert", "full"), mine(d, sd, "glauert", "sre")
        rb0, rb1 = b(d, K, swirl_equilibrium=False), b(d, K)
        rbg = b(d, K, RotorGlauert)
        out["closures|%s|%s" % (d, name)] = dict(A_noswirl=ra0, A_swirl=ra1, rev_noswirl=rm0, rev_full=rm1, rev_sre=rm2, B_nosre=rb0, B_sre=rb1, B_sre_glauert=rbg)
        print("  %-3s %-46s A %5.0f / %5.0f%s | reviewer %5.0f / %5.0f%s / %5.0f | B %5.0f / %5.0f (Glauert tip %5.0f)" % (
            d, name, ra0["cfm"], ra1["cfm"], "*" if ra1["idle"] else " ", rm0["cfm"], rm1["cfm"], "*" if rm1["idle"] else " ", rm2["cfm"],
            rb0["cfm"], rb1["cfm"], rbg["cfm"]))
print("  (columns: no swirl terms / with swirl terms [reviewer: none / full / SRE]; * = strips without operating point)")
json.dump(out, open(os.path.join(HERE, "reconcile.json"), "w"), indent=1)
