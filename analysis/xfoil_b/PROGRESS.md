# PROGRESS (builder B, xfoil strip estimate) -- FINISHED 2026-12-04 03:3x UTC
- [x] 01_sections.py  : 260 cylinder cuts of fan.stl -> sections_b.json / sections_b.npz  (~30 s, deterministic)
- [x] 02_polars.py    : 654 XFOIL polars -> polars/*.json -> polars_b.json  (about 3 h of XFOIL time, 3 workers;
                        restartable: finished files are skipped, a second call only re-merges in 2 s;
                        python3 02_polars.py --merge-only merges whatever is in polars/)
- [x] 03_strip.py     : strip solver -> results.json  (~20 s)
- [x] 04_figure.py    : fig_thrust_xfoil_b.png
- [x] 05_report.py    : report.md (two pages; the Limits bullets are the template report_limits.md)
- [x] run_all.py      : runs 01 -> 05; checked: sections_b.json and results.json come out identical
Headline (results.json): static 1.26 N, 175 CFM 1.07 N, 200 CFM 1.02 N, 435 CFM -1.08 N, zero thrust at 316 CFM;
balanced points 245 CFM / 0.29 N (k_p 0.50), 215 CFM / 0.52 N (1.18), 185 CFM / 0.66 N (2.0);
with the CFD inflow 0.67 N and 0.0204 N m (simulation 0.467 N, 0.0200 N m).
Notes:
- /usr/bin/xfoil dies with SIGFPE after every operating point when graphics are off (division by
  zero in plot code, binary built with -ffpe-trap).  Fix: LD_PRELOAD nofpe.so (built by
  xfoil_driver.py from nofpe.c, makes _gfortran_set_fpe a no-op).  PPAR also works then.
- XFOIL can hang (endless loop) -> driver kills it after 15 s per point and restarts; because that is wall-clock,
  a from-scratch polar run on a loaded machine repeats within the scatter of the sensitivities, not digit for digit.
- RE cannot be changed while PACC accumulates -> two fixed-Re polars per section (lo: W=U, hi: W=sqrt(U^2+7^2)),
  interpolated in log Re by the strip solver.
- 160 panels + as-built semicircular nose converges ~97 %; 240 panels is 3x slower and converges worse
  (checked on 5 sections as case p240).
- 67 polars are from the first driver version (complete ones were kept); the rest from driver v2 (gap jumping).
- XFOIL has two converged solution branches above about 8 deg (Cl ~1.0 or ~1.3 at 10 deg); neighbouring sections
  land on different ones -> saw-tooth in dT/dr; bracketed by the "solution_branch_*_envelope" sensitivities.
- analysis/sections.json was opened only after sections_b.json was final (comparison in results.json).
- Not read / not used: model/, deliverables/build_cad.py, analysis/extract_sections.py, analysis/bemt/, analysis/cascade/,
  analysis/xfoil_a/.
