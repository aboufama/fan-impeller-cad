#!/usr/bin/env python3
"""Reproduce everything of the builder-B XFOIL strip estimate, in order.
   python3 run_all.py            (01 ~0.5 min, 02 ~40-70 min on 3 cores and restartable, 03-05 ~1 min)"""
import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
for s in ('01_sections.py', '02_polars.py', '03_strip.py', '04_figure.py', '05_report.py'):
    print('==>', s, flush=True)
    subprocess.run([sys.executable, os.path.join(here, s)], check=True, cwd=here)
