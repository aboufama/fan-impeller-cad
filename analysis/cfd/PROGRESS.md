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
