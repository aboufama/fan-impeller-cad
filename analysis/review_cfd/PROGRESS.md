# PROGRESS (review_cfd)

- 00:58 started review. Nothing run yet. Reading analysis/cfd README, scripts, dictionaries.
- 01:02 serial reconstruction of the six baseline runs done -> recon/<run> (scripts/recon.sh, restartable; own copies of the meshes).
- 01:04 EXTRA CHECK chosen and queued (scripts/queue_rv.sh, log queue_rv.log, restartable, takes the CPU lock per job):
  MRF zone extended axially (z = -120...+85 mm instead of -38...+3 mm, r = 110 mm unchanged) on a new h0=0.0768 mesh
  (mesh_mrfz_h077), then runs/mrfz_ccw_h077 and runs/mrfz_cw_h077, 500 iterations each, fresh start like the baseline.
  Why: all six baseline runs share the frozen-rotor interface 3.6-5 mm from the blade edges, in a region with reversed flow and
  strong swirl; mesh refinement cannot reveal this error; stationary geometry is axisymmetric so a longer zone is legitimate.
  NOTE: analysis/cfd/scripts/make_case.py was changed by the other engineer at 01:03 (variants); scripts/make_case_rv.py is a
  copy of that version with only the MRF z-extent made a parameter.
- next: scripts/foamread.py + scripts/checks.py (own post-processing of recon/*), then report.md.
- 01:10 scripts/foamread.py + scripts/checks.py written; checks/<run>.json|txt exist for all six baseline runs. Findings so far:
  geometry OK (tip r 105.40 mm, blade area 99.8 % of STL, thickness 1.97/1.77/1.61 mm root/mid/tip, rotor surface closed),
  wall closed (0 cells in slab, zero flux outside the bore), MRF zone and wall velocity OK, reader reproduces rotor force/torque.
  CCW: free swirling jet, tip region r > 97 mm recirculates (0.02 m3/s back flow), momentum budget closes (M_jet 0.443 N =
  rotor 0.429 + baffle 0.013).  CW h102/h077: RADIAL WALL JET attached to the downstream wall face (jet axial momentum ~0,
  wall suction 0.16 N balances the rotor thrust); CW h060: free axial jet (M = 0.16 N), Q 0.074 unsteady -> two branches.
- mesh_mrfz_h077 meshed 01:09 (573k cells, zone z -120..+85). runs/mrfz_ccw_h077 waiting for the CPU lock / running.
- 01:14 runs/mrfz_ccw_h077 got the CPU lock and is running (500 iterations, ~1.2 s each). mrfz_cw_h077 follows in the same queue.
- 01:16 back-pressure runs of mesh_h077 reconstructed and checked too (checks/ring_*_bp*.txt). Residual / history review done.
  CW history: h102 and h077 pass through Q = 0.067-0.072 (free jet) for ~150 iterations, then flip to the wall-attached state
  (0.083-0.084); h060 stays in the free-jet state, fluctuating 0.071-0.078 around 0.074 for 750 iterations.
- next: when mrfz_ccw_h077 is done: scripts/post.py (queue does it), SRC=$PWD scripts/recon.sh mrfz_ccw_h077 mesh_mrfz_h077,
  scripts/checks.py recon/mrfz_ccw_h077; same for mrfz_cw_h077; then write report.md (avoid heavy serial jobs while solvers run).
- 01:24 mrfz_ccw_h077 at iteration ~410/500 (slowed by other people's serial jobs). Running means it 180-320: Q 0.0835-0.0839,
  Fz 0.445-0.463 N, P 2.92-2.96 W (baseline h077: 0.0831 / 0.429 / 2.78) -> the MRF interface position changes Q by < 1 %.
- report.md could NOT be written: the agent harness refuses report files from sub-agents. The full review goes into the
  structured final answer instead; scripts, checks/*.json|txt and the extra runs are in this directory.
- plan: let mrfz_cw_h077 run (cut to 400 iterations to stay near the 20 min solver budget), then recon + checks for both.
- 01:25 mrfz_ccw_h077 DONE (500 it): Q 0.08313 (baseline h077 0.08310), P 2.91 W (+4.6 %), thrust 0.450 N (+4.9 %); same flow
  pattern (tip recirculation, free jet M = 0.46 N). checks/mrfz_ccw_h077.txt
- 01:37 mrfz_cw_h077 DONE (cut to 400 it to stay near the solver budget): FREE JET (M = 0.13 N, wall force -0.007 N), Q 0.0771
  fluctuating 0.074-0.079, P 1.59 W, thrust 0.125 N. The baseline on the same mesh size attached to the wall (0.0840).
  checks/mrfz_cw_h077.txt.  QUEUE_RV_DONE; nothing of this review is running any more.
- 01:39 final numbers: ring/CCW 0.0825 m3/s (0.070-0.091), ring/CW 0.076 (0.065-0.088). result.json written.
  report.md not written (harness refuses report files from sub-agents); the review text is in the structured final answer.
- DONE. To rebuild the post-processing: scripts/recon.sh; SRC=$PWD scripts/recon.sh mrfz_ccw_h077 mesh_mrfz_h077 (and _cw_);
  python3 scripts/checks.py recon/<run> [--geom]; python3 scripts/blade_loading.py recon/<run>.
