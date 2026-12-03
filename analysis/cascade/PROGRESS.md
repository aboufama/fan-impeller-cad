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
