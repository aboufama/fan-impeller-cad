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
