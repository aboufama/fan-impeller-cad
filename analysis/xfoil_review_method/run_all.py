#!/usr/bin/env python3
"""Reproduce the method / aerodynamics review:  python3 run_all.py
(read-only on analysis/xfoil_a and analysis/xfoil_b; writes only in this directory; XFOIL in at most 3 processes)

  r01_cut.py           independent cylinder cuts of deliverables/fan.stl at 45, 60, 75, 90, 102 mm   -> review_cuts.json/.npz
  r02_overlay.py       builders' XFOIL profiles laid on the solid at their own pitch                  -> review_overlay.json/.png
  r04_xfoil_checks.py  orientation (inviscid), reproduction of stored polars, shape-only comparison   -> review_xfoil.json  (about 5 min)
  r08_orientation.py   thin-aerofoil zero-lift angle of the solid's mid-line, three orientations      -> review_xfoil.json (review block)
  r10_spot.py          Ncrit 9 and tripped polars re-run on one section each                         -> review_spot.json
  r06_strip.py         my own strip solver on both builders' data, and polar swaps                   -> review_strip.json  (about 2 min)
  r07_limits.py        limiting cases through the builders' own solver functions                     -> review_limits.json
  r09_attribution.py   gap rule, operating-point sources, tip-loss bookkeeping, tip stop, nose shape  -> review_attribution.json
  r11_cfd_inflow.py    CFD-inflow comparison for three choices of the inflow plane                    -> review_cfd_inflow.json
  r12_dims_counts.py   dimensional scaling, recount of convergence figures, post-stall model          -> review_dims_counts.json
  r13_friction.py      friction share of the XFOIL torque (the CFD curve is pressure only)            -> review_friction.json
(r03_xf.py is the XFOIL runner, r05_load.py imports the builders' modules without running their main().)
"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for s in ("r01_cut.py", "r02_overlay.py", "r04_xfoil_checks.py", "r08_orientation.py", "r10_spot.py", "r06_strip.py",
          "r07_limits.py", "r09_attribution.py", "r11_cfd_inflow.py", "r12_dims_counts.py", "r13_friction.py"):
    print("==== " + s, flush=True)
    subprocess.run([sys.executable, "-B", os.path.join(HERE, s)], check=True, cwd=HERE)
