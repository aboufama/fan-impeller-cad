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
