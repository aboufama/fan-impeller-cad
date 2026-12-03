# analysis/cascade — progress log (analytical estimate B: cascade theory)

Read this first if a session was cut off. Newest entries at the bottom.

## Plan
1. cascade.py: periodic lumped-vortex cascade solver (cot kernel, 1/4-3/4 rule) + validation
   (isolated flat plate, Weinig flat-plate cascade via exact conformal map, circular arc).
2. Geometry: 12 strips from analysis/sections.json (PCHIP in r), both directions (CCW: high edge leads; CW: low edge leads).
3. Force model: circulation (k_v), viscous decambering (k_c), lost leading-edge suction, Lieblein profile drag with Re factor.
4. Closure per strip: rotor static rise = K_tot * 0.5 rho v^2 (+ back pressure); K_tot = 1.5 duct-like, ~2.7-3 propeller-in-hole with wall, 4 open.
   Prandtl tip factor for free tip / wide gap.
5. Cases ring / open, CCW / CW; fan curves for ring; sensitivities; results.json; report.md.

## Log
- [start] directory created, context files read (sections.json, geomcheck report, specs, benchmarks). Nothing computed yet.
- [solver validated] cascade.py part 1+2 done: Cascade class (periodic lumped vortex), weinig_flat_plate (exact conformal-map
  solution, my own derivation: images at +-1/R, NO ln t term), validate(). Results: isolated plate CL = 2 pi sin(a) to 0.08 %,
  edge suction to 0.2 %, flat-plate cascade K equals exact map to 4 decimals for sigma 0.4-1.5, plate angles 15-90 deg, and the
  closed forms (2s/pi c) tanh / tan at 90 / 0 deg. Next: geometry strips + force model + closure (part 3-5 of the file).
- [model working] cascade.py parts 3-4 done (Geometry: 12 strips; Rotor: force model + strip closure + radial-equilibrium option).
  Cross-check: inviscid no-load flow CCW 0.2035 m3/s (431 CFM), CW 0.1192 (253 CFM) = geometry audit's 430 / 254 CFM.
  Decisions so far (reasons go in report.md):
  * forces: G = k_v * G_inviscid (k_v 0.9), camber * k_c (0.75, viscous decambering), all leading-edge suction lost (k_le 1),
    profile drag D = rho W2^2 theta, theta/c = 0.0035(1+3.5DF+37DF^4) * (2e5/Re)^0.5, DF from lift-only turning,
    lift cap CL <= 1.1 (CCW) / 0.8 (CW) with suction scaled alike; exit swirl limited to 1.3 U (deep-stall guard).
  * closure: rotor static rise = K_tot * 0.5 rho (F v_b)^2 + dp_back - swirl pressure deficit; Prandtl F (blades see v/F).
    K_tot: 1.5 duct-like, 2.0 best for ring, 2.7 wall-orifice, 4.0 open propeller.
  * baseline uses simple radial equilibrium of the exit jet (swirl_equilibrium=True): +4 % (CCW ring) to +10 % (CW ring) vs strip-wise.
  First numbers (K_tot 2, SRE): CCW 241 CFM, 3.5 W, 0.50 N; CW 182 CFM, 3.0 W, 0.23 N. Open (K_tot 4, SRE): CCW 205, CW 159 CFM.
  IMPORTANT for inline tests: run with OMP_NUM_THREADS=1 (CFD is using all cores; threaded BLAS made a test crawl).
  Next: main() driver -> results.json, figures, sensitivities, fan curves; then report.md.
- [study runs end to end] `python3 analysis/cascade/cascade.py` (about 95 s under CFD load) writes results.json, run.log is my copy
  of its stdout, and 5 figures fig_*.png. Baseline: K_tot 2.0 for ring, 4.0 for open, radial equilibrium on, Prandtl tip factor.
  Numbers: ring CCW 241 CFM (214-275), ring CW 182 (157-200), open CCW 205 (175-225), open CW 159 (118-170).
  Closures ring CCW/CW: duct-like 254/191, wall-orifice 226/173, open-propeller-in-hole 205/159, fully ducted bound 297/207,
  hard upper bound (inviscid, K_tot 1) 338/217. Fan curve stall onset 15 Pa (CCW), 13 Pa (CW).
  Next: look at the figures, then write report.md, then final consistency check of report numbers against results.json.
- [figures checked] fig_cascade / fig_radial / fig_fancurve / fig_closure / fig_sensitivity look right (labels fixed).
  `python3 cascade.py --figures-only` redraws from results.json; `--validate-only` runs the solver checks only.
  Next: report.md (tables from results.json), then StructuredOutput.
- [DECISION CHANGED: ring closure] After a momentum check I no longer take K_tot = 2.0 as best for the ring. Reasoning:
  core streamlines reach the rotor without loss, the jet ends at ambient pressure, so K_tot = 1/Cc^2 and the contraction Cc
  is fixed by the axial momentum balance  rho Q Vj = T_rotor + F_wall,  i.e.  1/Cc = 1 + sqrt(1 - 2 f),  f = F_wall/(rho A v^2).
  f = 0 open propeller (K 4), f = 0.5 bellmouth (K 1). Suction on the upstream wall face for a uniform sink over the bladed
  annulus with the wall starting at the ring radius: f = 0.167 (numerical integral, now in cascade.py) -> K 3.28;
  Kirchhoff sharp-edged hole filled by the disc: f = 0.297 -> K 2.69. The duct-like closure (K 1.5) needs the contracted stream
  to re-expand and mix inside the ring (0.07-0.12 D of ring behind the blade tips): not available, so it is an upper bound only.
  New best for ring: K_tot = 3.0; band uses K_tot 2.0 ... 3.6. Open stays 4.0 (3.2 ... 4.8).
  results.json / figures / run.log from before this entry used K_tot 2.0 (ring CCW 241 CFM, CW 182) and are being regenerated.
- [final run with K_tot 3.0 for ring DONE] results.json / run.log / fig_*.png regenerated (105 s).
  ring CCW 220 CFM (194-253), 3.9 W, 0.61 N; ring CW 169 (135-189), 3.4 W, 0.28 N; open CCW 205 (175-225), 4.2 W, 0.67 N;
  open CW 159 (118-170), 3.6 W, 0.30 N.  Next: check figures, write report.md from results.json, then StructuredOutput.
- [figures final] fan-curve figure now shows the lift-capped branch; sensitivity axis widened. cascade.py also reports system-curve
  crossings beyond stall onset (flagged). results.json is from the final full run (exit 0). Only report.md + StructuredOutput left.
- [report written] report.md generated from results.json of the final run (tables) plus hand-written text.
  Added to cascade.py in the last run: axial force balance per case (rotor thrust + wall suction) and the thrust-rating side note
  (ring CCW: 0.71 N per impeller -> 305 CFM by sqrt(A F/rho), 432 CFM by the 1999 formula, 863 CFM for the pair vs published 870).
  FINAL NUMBERS (per impeller, 1250 rpm): ring CCW 0.104 m3/s = 220 CFM (194-253), 3.9 W, 0.61 N, air -Z;
  ring CW 0.080 = 169 CFM (135-189), 3.4 W, 0.28 N, air +Z; open CCW 0.097 = 205 CFM (175-225), 4.2 W, 0.67 N;
  open CW 0.075 = 159 CFM (118-170), 3.6 W, 0.30 N. Ring closures CCW/CW: duct-like 254/191, open propeller in hole 205/159.
  STATUS: all deliverables done (cascade.py, results.json, report.md, figures, run.log). Nothing left but the final answer.
