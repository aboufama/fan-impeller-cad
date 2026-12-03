# PROGRESS (continuation session, started 00:58 UTC)

- 00:58 queue4.sh (started by the study lead 00:55) is alive: ring_cw_h077_bp2p5 running. Not touched.
- Plan: scripts/variants.py + options in make_geometry.py / make_case.py -> housing variants ringR, ring250, duct;
  closure check (laminar, kEpsilon) on ring_ccw_h077; scripts/queue5.sh (restartable, flock per job);
  scripts/diag.py (momentum diagnosis), scripts/grille.py (fan curve x system curve); collect / finalize / README.
- Nothing of mine is running yet.
- 01:05 scripts/variants.py, make_geometry.py --variant, make_case.py (--variant, --model, --diag, sub-command diag),
  scripts/diag.py written. Baseline dictionaries are unchanged (checked by diff against mesh_h077 / runs/ring_ccw_h077).
- 01:09 diag post-processing of ring_ccw_h077 / ring_cw_h077 done (runs/<run>/.diag_done, diagnosis.json).
  Finding: CCW = propeller in a hole (rotor carries 97 % of the axial force, jet contracts to half the ring area);
  CW = the discharge turns radially and runs along the wall, net axial force ~ 0 (rotor thrust is balanced by suction on the
  downstream wall face) -> this is why the CW rotor thrust is a third of the CCW one.
- 01:12 DECISION: three queues share the cores (queue4, the reviewer's queue_rv, mine), so the housing variants run on the
  COARSE mesh settings (h0 = 102.4 mm, names *_h102) instead of the medium ones; the baseline exists on that mesh. The closure
  check stays on the medium mesh. Duct: MRF radius 110 mm reaches the bore (108.4), bore declared nonRotatingPatches.
- RUNNING: scripts/queue5.sh (log queue5.log) -> mesh_ringR_h102, ringR_ccw_h102, ringR_cw_h102, ring_ccw_h077_lam, then
  scripts/queue5b.sh: duct, ring250 (CCW), diag of open / h102 runs, CW of duct / ring250, kEpsilon, laminar CW, diag h060.
  Restart after a reboot: `nohup scripts/queue5.sh >> queue5.log 2>&1 &` (and queue4.sh if QUEUE4_DONE is missing).
- NEXT: check convergence of each run, scripts/collect.py, scripts/finalize.py, README, results.json, clean time folders.
- 01:26 Pipeline ready and tested on the baseline: scripts/collect.py -> scripts/finalize.py -> scripts/readme_judgements.py
  (hand-written judgements) -> scripts/readme_notes.py -> scripts/readme_fill.py (README blocks). scripts/clean.py removes old
  time folders of finished runs. post.py averages limit cycles over whole cycles.
- 01:26 CPU is the bottleneck (three queues, about 12 min of CPU left for mine before 02:05). Changes: variant runs 300 (CCW) /
  400 (CW) iterations; closure check moved to the coarse mesh (ring_ccw_h102_lam; runs/ring_ccw_h077_lam is an empty placeholder
  with .done so that the already running queue5.sh skips it - delete it at the end). Order: ringR mesh, ringR CCW, ringR CW,
  laminar, diag of h102/h060 runs, duct mesh + CCW, ring250 mesh + CCW, diag of the open runs, then the rest (queue5b.sh).
- Finding (plane data): ring_cw_h060 (fine mesh, limit cycle, Q = 0.074) is a different flow state from ring_cw_h077/h102
  (steady, discharge attached to the wall, Q = 0.083-0.084).
- FINAL STEPS: python3 scripts/collect.py && python3 scripts/finalize.py && python3 scripts/readme_judgements.py &&
  python3 scripts/readme_notes.py && python3 scripts/readme_fill.py && python3 scripts/clean.py
- 01:52 ringR_ccw_h102 done: Q = 0.0892 m3/s (x 1.09 of ring_ccw_h102), 3.14 W, rotor thrust 0.49 N of 0.53 N total -> still a
  propeller in a hole. open_ccw_h077 (queue4) done: disc flow 0.066 (ahead) / 0.104 (behind), mean 0.085 m3/s, 0.56 N, 3.5 W.
- 01:53 The machine is slower than planned: another agent's serial job (cascade.py) and the reviewer's queue shared the cores.
  Waiting behind open_cw_h077 (queue4, until about 02:01). Then ringR_cw_h102, ring_ccw_h102_lam, diag jobs, duct mesh + CCW.
  queue5b.sh stops after the duct; ring250, CW of duct / ring250, kEpsilon and laminar CW are NOT run unless the file RUN_TAIL5
  exists. Cut-off for results: about 02:06. What is not finished then is reported as dropped.
- 02:08 CLOSED. All queues finished (QUEUE4_DONE 02:00, QUEUE5_DONE 02:05). 16 finished runs in results.json, 11 settled.
  Done in this continuation: ringR_ccw_h102 (settled), ringR_cw_h102 (NOT settled, band 28 %), ring_ccw_h102_lam (settled),
  momentum diagnosis (runs/<run>/diagnosis.json) for all 11 free-delivery runs, grille operating points, limit-cycle means,
  low / best / high, product estimate, README.md (no placeholder left), results.json, plot_data/fan_curve.csv,
  plot_data/housing_variants.csv. clean.py freed 1.9 GB; directory is 1.8 GB (last time step of every run kept).
  DROPPED for lack of machine time (three queues and a serial job of another agent shared 4 cores): mesh + runs of `duct`
  and `ring250` (both directions), kEpsilon restart, laminar CW restart, continuation of the unsettled points
  (ring_ccw_h077_bp5, ring_ccw_h077_bp10, ring_cw_h060, open_cw_h077, ringR_cw_h102). Variants and closure check ran on the
  coarse mesh instead of the medium mesh.
  TO CONTINUE: touch RUN_TAIL5; nohup scripts/queue5b.sh >> logs/queue5.log 2>&1 &   (takes the CPU lock per job, skips
  finished steps), then python3 scripts/collect.py && python3 scripts/finalize.py && python3 scripts/readme_hand.py &&
  python3 scripts/readme_judgements.py && python3 scripts/readme_notes.py && python3 scripts/readme_fill.py

## 3 December: README brought in line with 22 runs and with the independent review

- The study lead ran the tail of queue 5 (`touch RUN_TAIL5; scripts/queue5b.sh`, queue5.log 02:15-02:34) and `scripts/queue6.sh`
  (queue6.log): duct_ccw_h102 700 it, duct_cw_h102 800, ring250_ccw_h102 300, ring250_cw_h102 800, ring_ccw_h102_ke 500,
  ring_cw_h102_lam 200. collect.py was run by the lead: 22 runs, 15 inside the 'settled' criterion. The placeholder
  runs/ring_ccw_h077_lam is deleted. The DROPPED / TO CONTINUE lines above are history.
- No CFD in this step, post-processing only. scripts/finalize.py: (1) copies the numbers of analysis/review_cfd that README.md
  quotes into results.json (key independent_review); (2) new definition of the product estimate: best unchanged; low / high =
  lowest low / highest high of ring (this study's band and the reviewed band), ringR, ring250 behind a K = 2 / K = 0.5 grille;
  the duct only as favourable bound (its best value behind a K = 0.5 grille is the least the high end must reach). The old
  definition is kept under previous_definition. (3) tip-gap cell of the duct mesh is 1.6 mm (level 6), not 3.2 mm; the same
  line is corrected in scripts/collect.py, which was not run again.
- scripts/readme_hand.py and readme_hand.json are gone. All hand-written sentences are in scripts/readme_judgements.py with
  their numbers from results.json; the script stops if a qualitative statement no longer agrees with results.json.
- README.md: Result block gives the reviewed values of the sharp ring next to this study's own and recommends the reviewed
  ones; new paragraphs on the duct, the 250 mm opening, the three closure restarts and the review; Setup, Meshes, Files and
  How to rerun updated. scripts/check_readme.py compares the flow rates of the Result block with results.json and the review.
- AFTER ANY NEW RUN: python3 scripts/collect.py && python3 scripts/finalize.py && python3 scripts/readme_judgements.py &&
  python3 scripts/readme_notes.py && python3 scripts/readme_fill.py && python3 scripts/check_readme.py
- NOT UPDATED: agent_result.json (the answer of the first session, 16 runs).

## 3 December: verification pass over the refreshed README (no CFD, post-processing only)

- Checked: results.json against all 22 runs/*/summary.json and 17 diagnosis.json (no difference); the 'settled' flag of every
  run against band < 2 % and drift < 1 %; the six new runs against their histories; every cell of the tables against the
  correctly rounded values of the summaries; the reviewed values against analysis/review_cfd; the derived numbers (CFM, ratios,
  twin unit, 870 / twin, rpm for 435 CFM, grille percentages, product estimate).
- Repaired, numbers: values were rounded in finalize.py and rounded again when printed. finalize.py now stores the run values
  with enough decimals for a single rounding and takes the band of an estimate from the unrounded terms; readme_fill.py and
  readme_judgements.py print this study's estimates with the decimals of results.json (Q 4, W 2, N 3). Changed digits: bare
  rotor CCW 0.0849 -> 0.0850 m3/s; 10 Pa point 2.85 -> 2.84 W; total force ring_ccw_h077 0.443 -> 0.442 N; ring CCW high
  0.0905 -> 0.0906, ring CW low 0.0701 -> 0.0700 m3/s; grille K = 1 CCW 0.0745 -> 0.0746 m3/s; band of ring250_ccw_h102 0.5 ->
  0.4 %, of the reviewer's CW run 7.0 -> 6.9 %; old-definition CW low end 89 -> 88 CFM; in the Result table e.g. CW ring thrust
  "0.15" -> 0.155 N, duct CCW "0.35" -> 0.355 N. Best values, bands in CFM and the product estimate did not change.
- Repaired, statements: cut planes inside the ring are not "within 2 %" of the exact flux (1.4 % fine, 2.5 % medium, 5.9 %
  coarse); geometry is the largest budget term in 7 of 10 cases, not in every case; the free CW jet does not fluctuate in the
  duct; duct force shares (rotor 0.78, bore and lips 0.18, wall 0.04); "2 x 174 = 348" against 349 in the table; CW product
  estimate for the pair added next to the CCW one; CW rotor thrust range is that of the free-delivery runs; momentum balance
  closes within 6 %, not 5 %; shaft-power range includes the reviewed 1.7 W; bare-rotor runs are not tested for a limit
  cycle; Files table (which runs have no planeX0 file / no sampled fields; exit planes of the duct).
- run_all.sh did not reproduce two tabulated runs: ring_cw_h060 was continued to 1000 (queue2b.sh) and ring_ccw_h077_bp5 to 500
  before the 10 Pa point was started from it (queue4.sh). Both steps added; run time corrected to about 3 h.
- scripts/check_readme.py also checks: this study's rows of the Result table exactly as stored; the cut-plane sentence;
  the plot_data lists of the Files table; the iterations asked for in run_all.sh against results.json.
- LEFT AS IT IS (judgement calls, see the verdict of this pass): the best value of the CW product estimate starts from this
  study's CW mean (149 CFM), which mixes the two flow states, not from the reviewed free-jet value (141 CFM); the CW high end
  (189 CFM) is set by the band of the unsettled ringR_cw_h102 run; the grille factors of the sharp ring (for CW: of the
  wall-attached state) are applied to every housing; the product arithmetic uses the tabulated (rounded) values.
  agent_result.json is still the answer of the first session; results_raw.json still has 3.2 mm for the tip-gap cell of the
  duct mesh (collect.py was not run again; finalize.py overrides it).

## Closing pass (03:55-04:10 UTC)

- agent_result.json (the answer of the first session, 16 runs) removed: it contradicted the README and no script read it.
- run_all.sh stops when runs/ already holds solver logs (a repeat needs an empty runs/ directory); README "How to rerun" says so.
- collect.py re-run so that results_raw.json carries the corrected tip-gap cell of the duct mesh; then finalize.py and the readme chain.
