# PROGRESS (analysis/bemt) - BEMT estimate A

Session 2 (takeover after machine restart). Session 1 left bemt.py + results.json, no report, no PROGRESS.

## Done
- [s2] Read bemt.py and results.json of session 1 (ring_CCW 242 CFM, ring_CW 206, open_CCW 165, open_CW 112).
- [s2] Sign conventions re-derived by hand: CCW -> high-z edge leads, air to -Z, camber bulge (+Z) on suction side = favourable.
  CW -> low-z edge leads, air to +Z, camber against. Agrees with the code.

## Next
- Read geomcheck / benchmark notes (screw flow, typical flow coefficients).
- Audit: momentum balance of ring case (kp), polar model against REF_DATA, radial distributions, root selection.
- Missing in session-1 code: ring case with "open propeller in a hole" closure (requirement: BOTH closures); report.py / report.md.
- Write report.md with radial tables; final results.json.

## Decisions
- (none yet)

## Audit findings (s2, 01:25)
- bemt.py runs (10 s). Sign conventions, swirl equation, thrust equation, Prandtl F, Q = sum(F va dA): all re-derived, OK.
- Energy identity P_shaft = Q*(dp + swirl head) + profile loss holds algebraically for the equations used.
- Cascade lumped-vortex zero-lift angles agree with the independent ones of geomcheck (-13.0 vs -13.1 deg at r = 80 CCW).
- Section model (session 1): calibrated on 5 published plate polars (digitised by eye in session 1; I could not re-open
  the sources, so NOT re-verified by me). Kept as is; uncertainty handled by the sensitivity groups.
- WRONG / MISSING in session 1: the ring case used only the duct-like closure (jet does not contract, kp = 1/2) as baseline.
  That needs 50 % of the jet momentum as suction on the wall; a flat wall with a sharp-edged hole gives about 18-25 %.
  Required by the task: BOTH closures.

## Decisions (s2)
- Ring closure parameter sigma_d = jet area far downstream / stream area at the rotor; dp_rotor = rho va^2 / (2 sigma_d^2).
  A (duct-like) sigma_d = 1.  B (propeller in a hole) best 0.65, range 0.50 (free propeller) .. 0.84 (sealed disc recessed
  in a sharp ring = orifice analogy, Cc 0.61 of the bore).  Ring "best" = B with 0.65.  A is reported as the alternative.
- Swirl term generalised for a contracting jet: S = I/sigma_d - 0.5 vth^2 (1/sigma_d - 1); equals session-1 term at sigma_d=1.
- Open case unchanged (standard BEMT, kp = 2, no swirl-pressure term); general swirl term as a sensitivity.

## Next
- Edit bemt.py (case_def, _strip_eval, run_bemt, variations, main), write report.py, run, write report.md.

## Milestone (s2, ~01:50): bemt.py patched and re-run (65 s), results.json rewritten
- Keys: ring (closure B, sigma_d 0.65, best), ring_duct (closure A, sigma_d 1), open. Table res["ring_closures"].
- Numbers: ring CCW 196 CFM [160..237], ring CW 139 [97..180], ring_duct CCW 242, CW 206, open CCW 165, CW 112.
- Swirl terms: kept for closure A (S = I), dropped for sigma_d < 1 (so B with 0.5 == open). With the general swirl
  terms the CW direction loses its operating point for sigma_d <= 0.61 (high-swirl wake, BEMT invalid) -> flagged invalid.
- Session-1 files backed up in the scratchpad only (may vanish); git has the session-1 bemt.py/results.json.

## Next
- Inspect sensitivities / closure table; write report.py (tables from results.json + narrative) -> report.md.

## Milestone (s2, ~02:05): checks done
- Flat blades (camber 0): CCW == CW exactly in all three cases (symmetry check of the direction logic) -> OK.
- Energy / momentum residuals < 1e-6 in all runs. 120 strips give the same Q as 60 (to 0.2 %).
- eta_0 extremes 0.3 .. 1.0: ring CCW 184 .. 208 CFM (best 196); flat blades 180 CFM.
- Nozzle-like run (no contraction, no tip loss): 276 CFM CCW = flow number 0.67, inside the catalogue range 0.54-0.79.
- Decided: best ring = closure B (sigma_d 0.65); closure A (242 / 206 CFM) is the upper alternative; band includes closure.

## Next
- report.py -> report.md (in progress). Then final StructuredOutput.
- [s2 ~02:25] report.py written (first version); next: add 'extremes' to bemt.main, run, proof-read report.md.
- [s2 ~02:35] report.md generated for the first time (bemt.py -> results.json -> report.py). Next: proof-read, fix numbers quoted as fixed text.
- [s2 ~02:45] report.md proof-read pass 1 done (text fixes in report.py). Remaining: final read of radial tables, PROGRESS, structured output.
