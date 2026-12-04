#!/usr/bin/env python3
"""Reproduce everything in this directory:  python3 run_all.py

    sections.py    cylindrical sections of the parametric blade surface      -> sections_a.json      (~1 min)
    xfoil_run.py   XFOIL polars, 3 worker processes, restartable             -> polars/<case>/*.json (1 - 2 h)
    thrust.py      strip integration, operating points, CFD-inflow comparison -> results.json, fig_thrust.png
    report.py      report.md from results.json
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
for script in ("sections.py", "xfoil_run.py", "thrust.py", "report.py"):
    print("==== " + script, flush=True)
    subprocess.run([sys.executable, os.path.join(HERE, script)], check=True, cwd=HERE)
