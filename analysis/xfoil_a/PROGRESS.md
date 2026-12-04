# PROGRESS (builder A, XFOIL strip estimate)

All four steps are done; `python3 run_all.py` runs them in order (34 s when the polars exist, about 1 to 3 h of
XFOIL on 3 worker processes from scratch, depending on what else the machine is doing).

- [x] 1 `sections.py`  -> `sections_a.json` (240 stations from the parametric blade surface; 2:1 elliptic LE,
      parabolic TE taper over 6 t to a 0.1 t base)
- [x] 2 `xfoil_run.py` -> `polars/<case>/sec_###.json`: base (240), n9, trip, re08, lecirc (24 each), every polar
      with the quarter-degree second pass ("refined" key).  Log: `polars/campaign.out`.  Restartable: polars that
      exist are skipped.
- [x] 3 `thrust.py`    -> `results.json`, `fig_thrust.png`
- [x] 4 `report.py`    -> `report.md` (renders to 2 pages at 10 pt on A4)

To stop a running campaign of this directory only: kill the `python3 -u xfoil_run.py ...` processes whose cwd is
this directory and their children (never a blanket pkill: other jobs run XFOIL too).

Notes
- XFOIL (Debian 6.99) dies with SIGFPE at the first operating point when plotting is off (PLOP / G F), with or
  without a display; it runs with plotting ON under a private Xvfb (xf.py starts one, aliases font 6x12).
  PPAR also crashes -> panel count via xfoil.def + PANE.  PACC stores a non-converged point if the same angle had
  converged just before -> convergence is taken from the screen output, values from the matching PACC row.
  XFOIL sometimes loops forever on a diverged point -> no prompt for 60 s means kill and restart (xf.CMD_SECONDS).
- Cambered sections: lift rises by 0.4 to 0.7 within one degree somewhere between 1 and 3 deg.  The 0.5-deg
  marches often fail inside this rise; the quarter-degree second pass follows it by continuation.
- Headline: static 1.31 N (80 % flat-plate model), 1.05 N at 175 CFM, 1.00 N at 200 CFM, zero thrust at 307 CFM,
  -1.11 N at 435 CFM; operating flow 241 / 210 / 181 CFM for k_p 0.50 / 1.18 / 2.0; with the simulation's inflow
  0.624 N and 0.0187 N m (simulation 0.467 N, 0.0200 N m) with a very different radial distribution.
