# CFD of the fan impeller (OpenFOAM v1912) — `analysis/cfd/`

Steady RANS of ONE impeller (`deliverables/fan.stl`) at 1250 rpm. All flows are per impeller.
Numbers: `results.json`. Convergence histories: `histories/*.csv`. Sampled fields for plotting: `plot_data/*.csv`.
Independent review of the baseline runs: `analysis/review_cfd/` (its corrections are taken over below).

## Result

<!-- RESULT-BEGIN -->
All numbers are for ONE impeller at 1250 rpm, rho = 1.20 kg/m3, free delivery unless a back pressure is given.

| case | rotation | best estimate |
|---|---|---|
| ring (sharp 9 in opening in a wall), **independent review: the value to quote** | CCW | **0.0825 m3/s = 175 CFM** (low 0.070 / high 0.091 m3/s, 148 ... 193 CFM), air toward -Z, shaft power 2.8 W, axial thrust on the rotor 0.43 N |
| ring (sharp 9 in opening in a wall), **independent review: the value to quote** | CW | **0.076 m3/s = 161 CFM** (low 0.065 / high 0.088 m3/s, 138 ... 186 CFM), air toward +Z, shaft power 1.7 W, axial thrust on the rotor 0.14 N |
| ring (sharp 9 in opening in a wall), this study: mean of the three meshes | CCW | 0.0823 m3/s = 174 CFM (low 0.0741 / high 0.0906 m3/s, 157 ... 192 CFM), air toward -Z, shaft power 2.77 W, axial thrust on the rotor 0.426 N |
| ring (sharp 9 in opening in a wall), this study: mean of the three meshes | CW | 0.0803 m3/s = 170 CFM (low 0.0700 / high 0.0906 m3/s, 148 ... 192 CFM), air toward +Z, shaft power 1.88 W, axial thrust on the rotor 0.155 N |
| open (bare rotor; flow through the disc r <= 105.4 mm) | CCW | **0.0850 m3/s = 180 CFM** (low 0.0640 / high 0.1059 m3/s, 136 ... 224 CFM), air toward -Z, shaft power 3.47 W, axial thrust on the rotor 0.558 N |
| open (bare rotor; flow through the disc r <= 105.4 mm) | CW | **0.0682 m3/s = 144 CFM** (low 0.0573 / high 0.0791 m3/s, 121 ... 168 CFM), air toward +Z, shaft power 1.86 W, axial thrust on the rotor 0.140 N |
| ringR (9 in opening, lips rounded r = 15 mm), coarse mesh | CCW | **0.0892 m3/s = 189 CFM** (low 0.0803 / high 0.0982 m3/s, 170 ... 208 CFM), air toward -Z, shaft power 3.14 W, axial thrust on the rotor 0.492 N |
| ringR (9 in opening, lips rounded r = 15 mm), coarse mesh | CW | **0.0810 m3/s = 172 CFM** (low 0.0671 / high 0.0950 m3/s, 142 ... 201 CFM), air toward +Z, shaft power 1.83 W, axial thrust on the rotor 0.130 N |
| ring250 (sharp 250 mm opening), coarse mesh | CCW | **0.0828 m3/s = 175 CFM** (low 0.0745 / high 0.0911 m3/s, 158 ... 193 CFM), air toward -Z, shaft power 3.13 W, axial thrust on the rotor 0.500 N |
| ring250 (sharp 250 mm opening), coarse mesh | CW | **0.0637 m3/s = 135 CFM** (low 0.0567 / high 0.0707 m3/s, 120 ... 150 CFM), air toward +Z, shaft power 1.82 W, axial thrust on the rotor 0.141 N |
| duct (216.8 mm bore, 3 mm tip gap, 85 mm long, rounded lips), coarse mesh | CCW | **0.0987 m3/s = 209 CFM** (low 0.0888 / high 0.1087 m3/s, 188 ... 230 CFM), air toward -Z, shaft power 2.63 W, axial thrust on the rotor 0.355 N |
| duct (216.8 mm bore, 3 mm tip gap, 85 mm long, rounded lips), coarse mesh | CW | **0.0894 m3/s = 190 CFM** (low 0.0805 / high 0.0984 m3/s, 171 ... 209 CFM), air toward +Z, shaft power 2.04 W, axial thrust on the rotor 0.162 N |

The first two rows are the values of the independent review (`analysis/review_cfd/result.json`); all other rows are this study's own estimates with their error budget (`results.json`). The housing variants and the bare rotor were not reviewed.

**Sharp 9 in ring, free delivery, no grilles.** This study (mean of the three meshes): CCW 0.0823 m3/s = 174 CFM (157 ... 192) toward -Z, shaft power 2.77 W, rotor thrust 0.426 N; CW 0.0803 m3/s = 170 CFM (148 ... 192) toward +Z, 1.88 W, 0.155 N. Independent review (`analysis/review_cfd/result.json`, verdict "sound with corrections"): CCW 0.0825 m3/s = 175 CFM (148 ... 193), 2.8 W, 0.43 N; CW 0.076 m3/s = 161 CFM (138 ... 186), 1.7 W, 0.14 N. **The reviewed values are the ones to quote.** Both sets rest on the same six baseline runs (the review adds two runs of its own); they differ in how the runs are read:

1. *The CW mean mixes two flow states.* On the coarse and the medium mesh the swirling CW discharge attaches to the downstream face of the wall and leaves as a radial wall jet (0.0830 / 0.0840 m3/s, steady, net axial force on the air about zero); on the fine mesh it is a free swirling jet (0.0740 m3/s, fluctuating), and so it is in the reviewer's run with a longer MRF zone (0.0771 m3/s). This study's CW value is the mean of the three meshes; the reviewed value is that of the free jet, and its high end covers the attached state, which needs a large clean flat wall.
2. *The mesh scatter is not the accuracy.* The three meshes agree within 1.5 % for CCW, but they share the wall treatment (wall functions, no prism layers, y+ 7 ... 11 on the blades), so the reviewer widens the CCW band from +-10 % to -15 / +10 %, with the flow judged more likely 5-10 % too high than too low.
3. *Check with a longer MRF zone* (reviewer; zone extended from z = -38 ... +3 mm to -120 ... +85 mm): CCW flow unchanged (0.0831 against 0.0831 m3/s), shaft power +4.6 %, rotor thrust +4.9 %; CW stays a free jet at 0.0771 m3/s (400 iterations).

Either way the two directions move a similar volume (CW 8 % less by the reviewed values, inside the bands). CCW does it with a fast axial jet, CW with a slower swirling discharge at 0.3 of the rotor thrust and 0.6 of the shaft power.

**Bare rotor in free air:** CCW 0.0850 m3/s = 180 CFM (136 ... 224) through the rotor disc, thrust 0.558 N, 3.47 W; CW 0.0682 m3/s = 144 CFM (121 ... 168), thrust 0.140 N, 1.86 W. The disc flow depends on where the disc is put (CCW: 0.066 m3/s ahead of the rotor, 0.104 m3/s behind it; the number given is the mean), and the CW run is not settled (500 iterations, band 11 %, drift -2.3 %).

**Housing sensitivity** (coarse mesh, one run per variant and direction; Q relative to the sharp ring on the same mesh): ringR CCW: x 1.09; ringR CW: x 0.98; ring250 CCW: x 1.01; ring250 CW: x 0.77; duct CCW: x 1.20; duct CW: x 1.08.

- *Lips.* Rounding both lips (r = 15 mm) changes the CCW flow by +9 % and the CW flow by -2 % (the CW run wanders by 28 %, so that is zero within its scatter). The sharp inlet edge costs about a tenth of the CCW flow.
- *Opening diameter.* Opening the sharp bore from 228.6 to 250 mm (tip gap 19.6 instead of 8.9 mm) changes the CCW flow by +1 %: nothing is gained, the rotor only works harder (3.13 W and 0.50 N instead of 2.80 W and 0.43 N), and the extra work goes into recirculation around the blade tips (backflow through the exit plane 0.025 against 0.021 m3/s). For CW it gives 0.0637 m3/s = 135 CFM (x 0.77), the lowest flow of any housing computed here. That run is a free swirling jet, while the baseline on the same mesh is in the wall-attached state, so part of the 23 % is the change of flow state (against the free jet of the sharp ring on the fine mesh, 0.0740 m3/s: x 0.86).
- *Tip gap and length: the duct.* A close-fitting duct with rounded lips (216.8 mm bore, 3 mm tip gap, 85 mm long, lips r = 15 mm) is the best housing computed: CCW x 1.20 on the same mesh, 0.0987 m3/s = 209 CFM, with 6 % less shaft power (2.63 against 2.80 W) and 17 % less rotor thrust (0.355 against 0.430 N). The rotor carries 0.78 of the axial force on the air, the bore with its lips 0.18 and the wall 0.04 (rotor share of the sharp ring on the same mesh: 0.96; of an ideal duct: 0.5), and the jet fills 60 % of the opening instead of 50 %. By these measures the configuration is "between duct and propeller": the housing takes a real share of the load, but it is not an ideal duct. CW: x 1.08 (0.0894 m3/s = 190 CFM, settled, a free axial jet, rotor share 0.69). The CCW run fluctuates (band 2.7 %, no trend) and the 3 mm gap is about two cells wide, so x 1.20 is the size of the gain, not a second decimal. **Even this best housing gives 2 x 209 = 418 CFM for the pair, without grilles.**
- *Theory.* If the sharp ring's axial force went into a jet that fills the opening, the flow would be sqrt(F A_ring / rho) = 0.123 m3/s (x 1.5). The computed duct reaches x 1.20, which is 0.84 of its own duct limit (0.118 m3/s).

**Closure:** kEpsilon restart (CCW): Q +1.1 %, shaft power +1.8 %; laminar restart (CCW): Q +1.4 %, shaft power +0.4 %; laminar restart (CW): Q +2.4 %, shaft power -0.8 %. The flow rate changes by at most 2.4 % between k-omega SST, k-epsilon and no turbulence model: thin blades with sharp edges fix the separation lines, and the forces are pressure forces. The laminar CW restart stays in the wall-attached state it was started from. This is a sensitivity on one mesh, not a validation: the three restarts share the coarse mesh and its near-wall resolution, and the reviewer finds an eddy-viscosity ratio of about 1 in the rotor zone, so the closure has little to act on. The error budget keeps 3 % for the closure; the reviewer's -15 / +10 % for the near-wall treatment is the more cautious number.

**Grilles** (lumped loss K on the net opening area, from the fan curve of the sharp ring): K = 0.5 / 1 / 2 leave 94 % / 90 % / 83 % of the free-delivery flow for CCW and 94 % / 89 % / 78 % for CW. Grilles with K around 1 cost about a tenth of the flow; they do not change the comparison with the published figure. K = 0.5 and K = 1 lie at or next to the settled 2.5 Pa points (operating pressures 1.4 and 2.6 Pa). The K = 2 values lean on the 5 Pa points: the CCW one is not settled (it wanders between 0.058 and 0.077 m3/s), and the CW curve is that of the wall-attached state (reviewer's note), so K = 2 is an indication.

**Product estimate** (one impeller in the product housing with a grille on each side; `product_estimate_per_impeller_1250rpm` in `results.json`): CCW: 0.0771 m3/s = 163 CFM (123 ... 197), twin unit 327 CFM (245 ... 394); CW: 0.0703 m3/s = 149 CFM (93 ... 189), twin unit 298 CFM (187 ... 378).

- *Best* = this study's sharp-ring estimate x mean of sharp and rounded lips (x 1.044 CCW, x 0.988 CW) x grille loss K = 1 (x 0.90 / x 0.89). The same formula started from the reviewed sharp-ring values gives 164 / 141 CFM (CCW / CW).
- *Low / high* = the lowest low end and the highest high end of the housings the product may have (`ring`, `ringR`, `ring250`, each with its own error band; for the sharp ring also the reviewed band), behind a grille of K = 2 and K = 0.5. CCW: low = the sharp ring at the low end of the reviewed band (0.0700 m3/s) x 0.826 = 0.0578 m3/s; high = the duct at its best value (0.0987 m3/s) x 0.943 = 0.0931 m3/s (the three candidates alone reach 0.0926 m3/s). CW: low = the 250 mm opening at the low end of its band (0.0567 m3/s) x 0.777 = 0.0441 m3/s; high = the rounded ring at the top of its band (0.0950 m3/s) x 0.938 = 0.0891 m3/s (the duct at its best value behind the same grille: 0.0839 m3/s). The grille factors are those of the sharp ring's fan curve (for CW the curve of the wall-attached state) and are applied to every housing.
- *The duct* enters only as the favourable bound: its best value behind a K = 0.5 grille is the least the high end must reach, and it is not part of the best value, because a 3 mm gap around a flexible moulded impeller is not a credible low-cost housing (see below).
- The band is the stack of the extremes, not a confidence interval. Every housing that was run lies inside it at its best value behind a K = 1 grille (CCW: ring 0.0738, ringR 0.0800, ring250 0.0743, duct 0.0885 m3/s; CW: ring 0.0711, ringR 0.0718, ring250 0.0564, duct 0.0792 m3/s).
- *Changed definition.* Before the `ring250` and `duct` runs existed, low / high were the band of the sharp ring x the extreme housing ratio x the grille factor. With `ring250` that gives a CW low end of 88 CFM, below what the runs support: the ring250 CW ratio (0.77) is taken against the wall-attached baseline, and the band of the sharp ring already contains the spread between the two CW states, so the change of state was counted twice. The CW low end is now the ring250 run itself with its own band and a K = 2 grille (93 CFM). Old / new ends in CFM: CCW low 130 / 123, high 197 / 197; CW low 88 / 93, high 180 / 189. The CCW low end is lower because the reviewed band of the sharp ring is now one of the candidates (this study alone: 130 CFM); the CW high end is higher because the rounded ring enters with its own band, which is wide because that run is not settled. The best values did not change.

**Against the published 870 CFM** (taken as the twin unit on high): two impellers in sharp rings give 2 x 175 = 350 CFM without grilles (reviewed value; this study's own mean gives 349 CFM), about 316 CFM with a grille loss of K = 1. The best housing computed here, the close-fitting duct with rounded lips, gives 209 CFM per impeller and 2 x 209 = 418 CFM for the pair without grilles; the product estimate for the pair is 327 CFM (245 ... 394) for CCW and 298 CFM (187 ... 378) for CW. 870 CFM is 2.5 x the sharp-ring value and 2.1 x the duct value. It is as large as twice the inviscid zero-lift bound of the bladed annulus for CCW (2 x 0.203 m3/s = 860 CFM), the flow at which the blades would do no work, so it cannot be a delivered flow of this impeller at 1250 rpm in any housing. At a fixed geometry the flow scales with speed: 435 CFM per impeller would need about 3100 rpm in the sharp ring and about 2600 rpm in the duct. The thrust measured on a sibling model (0.33 ... 0.64 N per fan, research notes) brackets the computed axial force of 0.44 N per impeller (sharp ring; duct 0.45 N); the 754 CFM box test of the same sibling does not fit the computation.

**Closest to the product:** the sharp 9 in ring (`ring`) with a grille loss of about K = 1, with the rounded ring (`ringR`) as the favourable side for the lips; this is the best value of the product estimate above. Reasons: (1) the fan is sold as '9 inch' with an 8.3 in blade, so a bore of about 228.6 mm (tip gap about 9 mm) is the natural reading, while 250 mm is the visible grille opening and not necessarily the bore; the `ring250` run shows that for CCW the choice hardly matters (x 1.01), while for CW the wider opening is the unfavourable side (x 0.77) and sets the low end; (2) a moulded housing has edge radii of a few millimetres, between the sharp edge and the 15 mm of `ringR`; (3) a 3 mm tip gap over 85 mm (`duct`) is not credible for a low-cost moulded housing around a flexible one-piece impeller: `duct` is the favourable bound for a good housing (x 1.20 for CCW) and enters the product estimate only through its high end; (4) the product has a grille on each side, and the fan curve shows that such losses cost flow directly.
<!-- RESULT-END -->

## Setup

| | |
|---|---|
| Solver | `simpleFoam` (steady, incompressible), OpenFOAM v1912 (Ubuntu package), 4 MPI ranks |
| Air | rho = 1.20 kg/m3, nu = 1.5e-5 m2/s |
| Turbulence | k-omega SST. Walls: `nutUSpaldingWallFunction`, `omegaWallFunction`, `kqRWallFunction` (valid for any y+). No prism layers |
| Rotation | MRF (frozen rotor), 130.90 rad/s about Z. Zone `rotorZone` = cylinder r = 110 mm, z = -38 ... +3 mm, snapped to the mesh as a face zone. CCW = +omega, CW = -omega, same mesh |
| Rotor | `fan.stl` scaled to metres, split by radius into the wall patches `rotorBlades` and `rotorHub` (forces are summed over `rotor.*`). The cup is closed by a disc in the rim plane (z = -27.04 mm) and the D-bore by a disc on the boss top (patch `rotorCap`), so the inside of the hub is not meshed. No motor, no grilles |
| Case "ring" | Wall slab 45 mm thick (z = -40 ... +5 mm) with a sharp-edged opening of diameter 228.6 mm; patches `baffleRing` (opening and lips out to r = 135 mm) and `baffleWall`. The wall cuts the domain into two plenums |
| Case "open" | The same without the wall |
| Housing variants | `scripts/variants.py`. "ringR": the 228.6 mm opening, 45 mm long, both lips rounded with r = 15 mm. "ring250": sharp-edged 250 mm opening, 45 mm long (tip gap 19.6 mm). "duct": 216.8 mm bore (tip gap 3 mm), 85 mm long (z = +25 ... -60 mm), both lips rounded with r = 15 mm; here the MRF cylinder (r = 110 mm) reaches the bore, which is declared a non-rotating patch. All three were meshed with the COARSE settings (cell counts in the mesh table) and run in both directions at free delivery with the momentum diagnosis recorded during the run; iterations in the run table |
| Closure check | Three restarts of the converged k-omega SST fields of the coarse-mesh baseline: `ring_ccw_h102` with `simulationType laminar` (`ring_ccw_h102_lam`) and with standard k-epsilon and wall functions (`ring_ccw_h102_ke`, epsilon = 0.09 k omega as start), `ring_cw_h102` with `simulationType laminar` (`ring_cw_h102_lam`). Iterations in the closure table |
| Domain | Box. Half-width 0.63-0.67 m in x and y, 0.64-0.69 m of plenum depth on each side of the wall (depends on the background cell size) |
| Open boundaries | All outer faces of each plenum are one patch (`plenumPlus` for z > wall, `plenumMinus` for z < wall): p `totalPressure` (p0 = 0; back pressure = p0 > 0 on the downstream patch), U `pressureInletOutletVelocity`, k / omega `inletOutlet` (k = 1e-3 m2/s2, omega = 10 1/s on inflow). Either side can be the inlet |
| Numerics | Convection of U: `linearUpwind` (second order); k, omega: `upwind`. Gradients: Gauss linear, cell-limited for U. Laplacian: `limited corrected 0.33`. SIMPLEC, relaxation U 0.8 / p 0.9 / k, omega 0.7. A fresh start runs 60 first-order SIMPLE iterations first (`fvSchemes.start`, `fvSolution.start`). For `ring_ccw_h077` these 60 iterations were not kept (no field was written before iteration 100), so its 500 iterations are all second order, started from rest; the result is not affected (audit, `audit/README.md`) |
| Safety net | `fvOptions` `limitVelocity` 40 m/s. It only matters in the first iterations: the saved fields reach 16.6 m/s for CCW and 22.4 m/s for CW on `mesh_h077` (at the hooked leading edge; values of the independent review), so the limiter is inactive in them |

Flow rate: the wall separates the two plenums, so the flux through the opening equals the net flux through either
plenum boundary. `Q` is the flux through the UPSTREAM plenum boundary (`sum(phi)` on the patch, every iteration).
The downstream boundary gives the same mean (the difference is the "mass balance" column) but is noisier from
iteration to iteration. Two cut planes inside the ring (z = +4.1 mm and z = -39.1 mm, `areaNormalIntegrate` of U) are
recorded as a cross-check; they interpolate cell values and differ from the exact flux by up to 1.4 % on the fine mesh,
2.5 % on the medium mesh (4.4 % at the unsettled 10 Pa point) and 5.9 % on the coarse meshes (`runs_full` in `results.json`).
Shaft power = |Mz of the fluid on `rotor.*`| x 130.90 rad/s. Thrust = Fz of the fluid on the rotor (+ = toward +Z).

Momentum diagnosis (`scripts/diag.py`, `runs/<run>/diagnosis.json`): forces on the blades, the hub (with the cap), the patch
`baffleRing` (bore and lips out to r = 135 mm; 145 mm for ring250) and `baffleWall` (the rest of the wall), and the axial velocity
and pressure on planes 1 mm, 0.1 m and 0.3 m outside the downstream end of the opening. In the tables the forces are those of the
bodies ON THE AIR in the flow direction. J = integral of rho u^2 (u = axial velocity), I = J + integral of the gauge pressure
(the axial impulse, which a free jet conserves), both over r < 0.5 m (r < 0.2 m on the exit plane). D = diameter of the top-hat
jet that carries the same forward flow and momentum flux. For the runs made before the diagnosis existed, the forces and planes
were evaluated on the last saved time step (`simpleFoam -postProcess -dict system/diagDict`), for the new runs they are recorded
during the run and the forces are averaged like Q.

## Meshes

blockMesh (uniform cubes, two blocks that meet inside the wall) + snappyHexMesh, 7 refinement levels, no layers.
The three meshes differ only in the background cell size, so the refinement is uniform (ratio 1.33 and 1.28).
Blade surfaces are at level 7 everywhere (the blade is so thin that the curvature criterion always fires),
the tip gap and the lips of the opening at level 5, the rest of the rotor zone at level 4-6.
The housing variants use the same settings with the coarse background cell (102.4 mm, `mesh_<variant>_h102`): the level 5 region
follows the opening (and covers the rounded lips), and the 3 mm tip gap of the duct is refined to level 6 (1.6 mm).
All three variants (`ringR`, `ring250`, `duct`) and the closure restarts are on these coarse settings, not on the medium ones as
first planned (CPU time). The baseline ring agrees between the coarse and the medium mesh within 1.3 % in both directions, so
each variant is compared with the baseline run on the same mesh size (`ring_ccw_h102`, `ring_cw_h102`). For CW that baseline is
in the wall-attached state while the variants are free jets; see "Housing variants" under the tables.

## Results

<!-- TABLES-BEGIN -->
| run | case | mesh (cells) | rot. | back pr. Pa | Q m3/s | CFM | air to | shaft W | thrust on rotor N | iters | Q band % | conv. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `duct_ccw_h102` | duct | duct_h102 (362 k) | CCW | 0.0 | 0.0987 | 209 | -Z | 2.63 | +0.355 | 700 | 2.69 | no |
| `duct_cw_h102` | duct | duct_h102 (362 k) | CW | 0.0 | 0.0894 | 190 | +Z | 2.04 | -0.162 | 800 | 0.91 | yes |
| `open_ccw_h077` | open | open_h077 (543 k) | CCW | 0.0 | 0.0850 | 180 | -Z | 3.47 | +0.558 | 500 | 0.01 | yes |
| `open_cw_h077` | open | open_h077 (543 k) | CW | 0.0 | 0.0682 | 144 | +Z | 1.86 | -0.140 | 500 | 10.53 | no |
| `ring250_ccw_h102` | ring250 | ring250_h102 (327 k) | CCW | 0.0 | 0.0828 | 175 | -Z | 3.13 | +0.500 | 300 | 0.45 | yes |
| `ring250_cw_h102` | ring250 | ring250_h102 (327 k) | CW | 0.0 | 0.0637 | 135 | +Z | 1.82 | -0.141 | 800 | 8.96 | no |
| `ringR_ccw_h102` | ringR | ringR_h102 (322 k) | CCW | 0.0 | 0.0892 | 189 | -Z | 3.14 | +0.492 | 300 | 0.14 | yes |
| `ringR_cw_h102` | ringR | ringR_h102 (322 k) | CW | 0.0 | 0.0810 | 172 | +Z | 1.83 | -0.130 | 350 | 28.06 | no |
| `ring_ccw_h060` | ring | h060 (863 k) | CCW | 0.0 | 0.0819 | 174 | -Z | 2.72 | +0.420 | 500 | 1.72 | yes |
| `ring_ccw_h077` | ring | h077 (546 k) | CCW | 0.0 | 0.0831 | 176 | -Z | 2.78 | +0.429 | 500 | 0.45 | yes |
| `ring_ccw_h077_bp10` | ring | h077 (546 k) | CCW | 10.0 | 0.0406 | 86 | -Z | 2.84 | +0.611 | 250 | 9.05 | no |
| `ring_ccw_h077_bp2p5` | ring | h077 (546 k) | CCW | 2.5 | 0.0748 | 158 | -Z | 2.81 | +0.465 | 250 | 1.46 | yes |
| `ring_ccw_h077_bp5` | ring | h077 (546 k) | CCW | 5.0 | 0.0666 | 141 | -Z | 2.68 | +0.458 | 500 | 28.83 | no |
| `ring_ccw_h102` | ring | h102 (314 k) | CCW | 0.0 | 0.0820 | 174 | -Z | 2.80 | +0.430 | 500 | 0.14 | yes |
| `ring_ccw_h102_ke` | ring | h102 (314 k) | CCW | 0.0 | 0.0829 | 176 | -Z | 2.85 | +0.434 | 500 | 0.37 | yes |
| `ring_ccw_h102_lam` | ring | h102 (314 k) | CCW | 0.0 | 0.0832 | 176 | -Z | 2.81 | +0.444 | 150 | 0.20 | yes |
| `ring_cw_h060` | ring | h060 (863 k) | CW | 0.0 | 0.0740 | 157 | +Z | 1.77 | -0.157 | 1000 | 10.43 | no |
| `ring_cw_h077` | ring | h077 (546 k) | CW | 0.0 | 0.0840 | 178 | +Z | 1.92 | -0.153 | 800 | 0.05 | yes |
| `ring_cw_h077_bp2p5` | ring | h077 (546 k) | CW | 2.5 | 0.0748 | 159 | +Z | 2.02 | -0.208 | 250 | 0.86 | yes |
| `ring_cw_h077_bp5` | ring | h077 (546 k) | CW | 5.0 | 0.0581 | 123 | +Z | 2.31 | -0.304 | 250 | 1.11 | yes |
| `ring_cw_h102` | ring | h102 (314 k) | CW | 0.0 | 0.0830 | 176 | +Z | 1.93 | -0.156 | 500 | 1.69 | yes |
| `ring_cw_h102_lam` | ring | h102 (314 k) | CW | 0.0 | 0.0850 | 180 | +Z | 1.92 | -0.156 | 200 | 1.44 | yes |

| mesh | background cell mm | cells | blade-surface cell mm | tip-gap cell mm | max non-orth. deg | max skewness | max aspect | checkMesh |
|---|---|---|---|---|---|---|---|---|
| `mesh_duct_h102` | 102.4 | 362042 | 0.80 | 1.60 | 64.9 | 2.39 | 5.6 | Mesh OK |
| `mesh_h060` | 60.0 | 863303 | 0.47 | 1.88 | 65.0 | 2.99 | 5.1 | Mesh OK |
| `mesh_h077` | 76.8 | 545716 | 0.60 | 2.40 | 65.0 | 2.59 | 5.0 | Mesh OK |
| `mesh_h102` | 102.4 | 313647 | 0.80 | 3.20 | 65.0 | 2.39 | 5.6 | Mesh OK |
| `mesh_open_h077` | 76.8 | 542867 | 0.60 | 2.40 | 65.0 | 2.39 | 5.0 | Mesh OK |
| `mesh_ring250_h102` | 102.4 | 327284 | 0.80 | 3.20 | 65.0 | 2.39 | 5.6 | Mesh OK |
| `mesh_ringR_h102` | 102.4 | 322074 | 0.80 | 3.20 | 65.0 | 2.39 | 5.6 | Mesh OK |

Housing variants, free delivery, k-omega SST ("Q / ring" = relative to the sharp 9 in ring on the same mesh size):

| variant | opening mm | length mm | lips | tip gap mm | rot. | Q m3/s | CFM | Q / ring | shaft W | rotor thrust N | total thrust N | rotor share | behaves as | settled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ring (`ring_ccw_h077`) | 228.6 | 45 | sharp | 8.9 | CCW | 0.0831 | 176 | 1.00 | 2.78 | 0.429 | 0.442 | 0.97 | propeller in a hole | yes |
| ring (`ring_cw_h077`) | 228.6 | 45 | sharp | 8.9 | CW | 0.0840 | 178 | 1.00 | 1.92 | 0.153 | -0.007 | - | radial discharge along the wall (net axial force about zero) | yes |
| ringR (`ringR_ccw_h102`) | 228.6 | 45 | r = 15 mm | 8.9 | CCW | 0.0892 | 189 | 1.09 | 3.14 | 0.492 | 0.533 | 0.92 | propeller in a hole | yes |
| ringR (`ringR_cw_h102`) | 228.6 | 45 | r = 15 mm | 8.9 | CW | 0.0810 | 172 | 0.98 | 1.83 | 0.130 | 0.147 | 0.88 | propeller in a hole | no |
| ring250 (`ring250_ccw_h102`) | 250.0 | 45 | sharp | 19.6 | CCW | 0.0828 | 175 | 1.01 | 3.13 | 0.500 | 0.504 | 0.99 | propeller in a hole | yes |
| ring250 (`ring250_cw_h102`) | 250.0 | 45 | sharp | 19.6 | CW | 0.0637 | 135 | 0.77 | 1.82 | 0.141 | 0.131 | 1.08 | propeller in a hole | no |
| duct (`duct_ccw_h102`) | 216.8 | 85 | r = 15 mm | 3.0 | CCW | 0.0987 | 209 | 1.20 | 2.63 | 0.355 | 0.453 | 0.78 | between duct and propeller | no |
| duct (`duct_cw_h102`) | 216.8 | 85 | r = 15 mm | 3.0 | CW | 0.0894 | 190 | 1.08 | 2.04 | 0.162 | 0.236 | 0.69 | between duct and propeller | yes |
| open (`open_ccw_h077`) | - | - | - | - | CCW | 0.0850 | 180 | 1.02 | 3.47 | 0.558 | 0.558 | 1.00 | - | yes |
| open (`open_cw_h077`) | - | - | - | - | CW | 0.0682 | 144 | 0.81 | 1.86 | 0.140 | 0.140 | 1.00 | - | no |

Closure check (restart of the converged k-omega SST field):

| run | closure | rot. | Q m3/s | change of Q % | shaft W | change % | rotor thrust N | change % | iters | Q band % | settled |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `ring_ccw_h102_ke` | kEpsilon | CCW | 0.0829 | +1.1 | 2.85 | +1.8 | 0.434 | +1.0 | 500 | 0.37 | yes |
| `ring_ccw_h102_lam` | laminar | CCW | 0.0832 | +1.4 | 2.81 | +0.4 | 0.444 | +3.2 | 150 | 0.20 | yes |
| `ring_cw_h102_lam` | laminar | CW | 0.0850 | +2.4 | 1.92 | -0.8 | 0.156 | -0.4 | 200 | 1.44 | yes |

Momentum diagnosis (forces of the bodies ON THE AIR in the flow direction; J = axial momentum flux, I = J + pressure integral; exit = plane 1 mm outside the downstream end of the opening; D = diameter of the top-hat jet with the same forward flow and momentum flux; for the open rotor the reference area is the rotor disc):

| run | Q m3/s | U mean in opening m/s | F rotor N (p / visc.) | F ring N | F wall N | F total N | rotor share | J exit N | I exit N | D exit mm | jet area / opening | I 0.1 m N | I 0.3 m N | D 0.1 m mm | D 0.3 m mm | Q duct limit | Q propeller limit | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `ring_ccw_h060` | 0.0819 | 2.00 | 0.420 (0.425 / -0.006) | 0.009 | 0.004 | 0.433 | 0.97 | 0.663 | 0.424 | 159 | 0.48 | 0.410 | 0.419 | 213 | 349 | 0.1216 | 0.0781 | propeller in a hole |
| `ring_ccw_h077` | 0.0831 | 2.02 | 0.429 (0.434 / -0.005) | 0.010 | 0.004 | 0.442 | 0.97 | 0.664 | 0.429 | 160 | 0.49 | 0.426 | 0.419 | 206 | 343 | 0.1230 | 0.0790 | propeller in a hole |
| `ring_ccw_h102` | 0.0820 | 2.00 | 0.430 (0.435 / -0.005) | 0.010 | 0.006 | 0.445 | 0.96 | 0.661 | 0.422 | 161 | 0.50 | 0.417 | 0.400 | 199 | 336 | 0.1234 | 0.0791 | propeller in a hole |
| `ring_ccw_h102_ke` | 0.0829 | 2.02 | 0.434 (0.440 / -0.006) | 0.010 | 0.008 | 0.452 | 0.96 | 0.674 | 0.428 | 163 | 0.51 | 0.429 | 0.432 | 202 | 349 | 0.1243 | 0.0795 | propeller in a hole |
| `ring_ccw_h102_lam` | 0.0832 | 2.03 | 0.444 (0.448 / -0.004) | 0.011 | 0.010 | 0.465 | 0.95 | 0.662 | 0.440 | 161 | 0.50 | 0.432 | 0.396 | 195 | 320 | 0.1261 | 0.0803 | propeller in a hole |
| `ring_cw_h060` | 0.0740 | 1.80 | 0.157 (0.163 / -0.007) | 0.006 | -0.014 | 0.149 | 1.05 | 0.324 | 0.179 | 170 | 0.55 | 0.152 | 0.130 | 349 | 642 | 0.0714 | 0.0477 | propeller in a hole |
| `ring_cw_h077` | 0.0840 | 2.05 | 0.153 (0.159 / -0.006) | -0.043 | -0.118 | -0.007 | - | 0.353 | -0.025 | 179 | 0.61 | -0.004 | 0.002 | 136 | - | - | 0.0472 | radial discharge along the wall (net axial force about zero) |
| `ring_cw_h102` | 0.0830 | 2.02 | 0.156 (0.161 / -0.005) | -0.032 | -0.125 | -0.001 | - | 0.344 | -0.015 | 178 | 0.60 | -0.017 | 0.003 | 209 | - | - | 0.0477 | radial discharge along the wall (net axial force about zero) |
| `ring_cw_h102_lam` | 0.0850 | 2.07 | 0.156 (0.160 / -0.005) | -0.044 | -0.119 | -0.007 | - | 0.351 | -0.030 | 179 | 0.61 | -0.009 | 0.002 | 148 | - | - | 0.0476 | radial discharge along the wall (net axial force about zero) |
| `ringR_ccw_h102` | 0.0892 | 2.17 | 0.492 (0.497 / -0.005) | 0.022 | 0.019 | 0.533 | 0.92 | 0.696 | 0.509 | 163 | 0.51 | 0.506 | 0.480 | 184 | 274 | 0.1350 | 0.0846 | propeller in a hole |
| `ringR_cw_h102` | 0.0810 | 1.97 | 0.130 (0.135 / -0.005) | 0.021 | -0.003 | 0.147 | 0.88 | 0.363 | 0.151 | 179 | 0.62 | 0.107 | 0.085 | 439 | 701 | 0.0709 | 0.0434 | propeller in a hole |
| `ring250_ccw_h102` | 0.0828 | 1.69 | 0.500 (0.505 / -0.005) | 0.006 | -0.001 | 0.504 | 0.99 | 0.702 | 0.488 | 163 | 0.42 | 0.464 | 0.438 | 219 | 409 | 0.1436 | 0.0853 | propeller in a hole |
| `ring250_cw_h102` | 0.0637 | 1.30 | 0.141 (0.146 / -0.005) | -0.001 | -0.010 | 0.131 | 1.08 | 0.338 | 0.124 | 169 | 0.46 | 0.093 | 0.102 | 334 | 581 | 0.0732 | 0.0453 | propeller in a hole |
| `duct_ccw_h102` | 0.0987 | 2.67 | 0.355 (0.361 / -0.006) | 0.081 | 0.017 | 0.453 | 0.78 | 0.640 | 0.449 | 168 | 0.60 | 0.430 | 0.430 | 251 | 395 | 0.1181 | 0.0719 | between duct and propeller |
| `duct_cw_h102` | 0.0894 | 2.42 | 0.162 (0.167 / -0.005) | 0.055 | 0.019 | 0.236 | 0.69 | 0.356 | 0.228 | 189 | 0.76 | 0.210 | 0.210 | 297 | 466 | 0.0851 | 0.0485 | between duct and propeller |
| `open_ccw_h077` | 0.0850 | - | 0.558 (0.563 / -0.005) | - | - | 0.558 | 1.00 | 0.693 | 0.540 | 161 | 0.58 | 0.533 | 0.526 | 196 | 282 | - | 0.0901 | - |
| `open_cw_h077` | 0.0682 | - | 0.140 (0.145 / -0.006) | - | - | 0.140 | 1.00 | 0.361 | 0.119 | 181 | 0.74 | 0.115 | 0.119 | 262 | 405 | - | 0.0451 | - |

Grille effect: fan curve of the sharp ring (mesh_h077) against dp = K rho/2 (Q/A)^2, A = 0.03602 m2:

| rot. | K | operating dp Pa | Q m3/s | CFM | Q / free delivery | beyond the last CFD point |
|---|---|---|---|---|---|---|
| CCW | 0.5 | 1.42 | 0.0784 | 166 | 0.94 | no |
| CCW | 1.0 | 2.57 | 0.0746 | 158 | 0.90 | no |
| CCW | 2.0 | 4.36 | 0.0687 | 146 | 0.83 | no |
| CW | 0.5 | 1.43 | 0.0787 | 167 | 0.94 | no |
| CW | 1.0 | 2.56 | 0.0744 | 158 | 0.89 | no |
| CW | 2.0 | 3.94 | 0.0652 | 138 | 0.78 | no |

Low / best / high per impeller, free delivery, 1250 rpm: this study's own estimates (error budget in results.json). For the sharp ring the reviewed values in the Result section are the ones to quote:

| case | rot. | air to | Q low | Q best | Q high (m3/s) | CFM low | CFM best | CFM high | band % | shaft W | rotor thrust N | twin unit CFM | 870 / twin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ring | CCW | -Z | 0.0741 | 0.0823 | 0.0906 | 157 | 174 | 192 | 10 | 2.77 | 0.426 | 349 | 2.49 |
| ring | CW | +Z | 0.0700 | 0.0803 | 0.0906 | 148 | 170 | 192 | 13 | 1.88 | 0.155 | 340 | 2.56 |
| ringR | CCW | -Z | 0.0803 | 0.0892 | 0.0982 | 170 | 189 | 208 | 10 | 3.14 | 0.492 | 378 | 2.30 |
| ringR | CW | +Z | 0.0671 | 0.0810 | 0.0950 | 142 | 172 | 201 | 17 | 1.83 | 0.130 | 343 | 2.53 |
| ring250 | CCW | -Z | 0.0745 | 0.0828 | 0.0911 | 158 | 175 | 193 | 10 | 3.13 | 0.500 | 351 | 2.48 |
| ring250 | CW | +Z | 0.0567 | 0.0637 | 0.0707 | 120 | 135 | 150 | 11 | 1.82 | 0.141 | 270 | 3.22 |
| duct | CCW | -Z | 0.0888 | 0.0987 | 0.1087 | 188 | 209 | 230 | 10 | 2.63 | 0.355 | 418 | 2.08 |
| duct | CW | +Z | 0.0805 | 0.0894 | 0.0984 | 171 | 190 | 209 | 10 | 2.04 | 0.162 | 379 | 2.30 |
| open | CCW | -Z | 0.0640 | 0.0850 | 0.1059 | 136 | 180 | 224 | 25 | 3.47 | 0.558 | 360 | 2.42 |
| open | CW | +Z | 0.0573 | 0.0682 | 0.0791 | 121 | 144 | 168 | 16 | 1.86 | 0.140 | 289 | 3.01 |

Product estimate per impeller, with grilles (best: sharp ring x mean of sharp and rounded lips x grille K = 1; low / high: lowest low / highest high of ring, ringR, ring250 x grille K = 2 / K = 0.5, the duct at its best value as the favourable bound; see `product_estimate_per_impeller_1250rpm` in results.json):

| rot. | air to | Q low | Q best | Q high (m3/s) | CFM low | CFM best | CFM high | low set by | high set by | twin unit CFM low / best / high | 870 / twin best |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CCW | -Z | 0.0578 | 0.0771 | 0.0931 | 123 | 163 | 197 | ring (reviewed band) | duct (best value) | 245 / 327 / 394 | 2.7 |
| CW | +Z | 0.0441 | 0.0703 | 0.0891 | 93 | 149 | 189 | ring250 | ringR | 187 / 298 / 378 | 2.9 |
<!-- TABLES-END -->

"Q band %" = (max - min) / mean of Q over the averaging window: the last 200 iterations, or the second half of the run if that
is shorter; 250 for `ring_ccw_h077_bp5`, 50 for `ring_ccw_h077_bp10`, five whole cycles (590 iterations) for `ring_cw_h060`
(`averaged_over_last_iterations` under `runs_full` in `results.json`). "conv." and "settled" = band under 2 % and
drift under 1 % between the two halves of that window. A "no" does not by itself mean that the value is unusable: some runs
fluctuate about a steady mean (see Convergence below). The residuals fall far only in the steady wall-attached CW solutions and
stall elsewhere (numbers under "What limits the accuracy", item 5): the judgement rests on the integral quantities.
A run with a wall that is not settled is tested for a limit cycle (autocorrelation of Q over the last 600 iterations,
`scripts/post.py`); if there is one, all means are taken over whole cycles and the band is the range within them
(`limit_cycle` in `results.json`). The two bare-rotor runs are not tested.

<!-- DETAILS-BEGIN -->
**Mesh sensitivity (sharp ring, 0.31 / 0.55 / 0.86 million cells).** CCW: Q = 0.0820 / 0.0831 / 0.0819 m3/s (spread 1.5 %), shaft power 2.80 / 2.78 / 2.72 W. CW: Q = 0.0830 / 0.0840 / 0.0740 m3/s (spread 12.5 %), shaft power 1.93 / 1.92 / 1.77 W. The CCW result does not depend on the mesh size. The CW result looks as if it did, but what changes is the flow state: the coarse and the medium mesh converge to a steady solution in which the discharge turns outward and runs along the wall; the fine mesh gives a free swirling jet that fluctuates about a steady mean, with 12 % less flow (see the momentum diagnosis). The reviewer's run with a longer MRF zone on a mesh of the medium size also gives the free jet (0.0771 m3/s). The spread is therefore a change of state, not a discretisation error. This study's CW best estimate is the mean of the three meshes with the spread in its band; the reviewed CW value (0.076 m3/s) is that of the free jet, with the attached state inside its high end. For both directions the three meshes share the wall treatment, so their agreement says nothing about the near-wall error.

**Convergence.** 15 of 22 runs meet the 'settled' criterion (band of Q over the averaging window under 2 %, drift under 1 %). Outside it: `duct_ccw_h102` (700 iterations): band 2.7 %, drift +0.4 %, no regular cycle; `open_cw_h077` (500 iterations): band 10.5 %, drift -2.3 %, not tested for a cycle (bare rotor); `ring250_cw_h102` (800 iterations): band 9.0 %, drift +1.1 %, no regular cycle; `ringR_cw_h102` (350 iterations): band 28.1 %, drift -0.7 %, no regular cycle; `ring_ccw_h077_bp10` (250 iterations): band 9.1 %, drift +0.7 %, no regular cycle; `ring_ccw_h077_bp5` (500 iterations): band 28.8 %, drift +15.1 %, no regular cycle; `ring_cw_h060` (1000 iterations): band 10.4 %, drift +0.3 %, limit cycle of about 118 iterations, mean over 5 whole cycles. A run outside the criterion is not necessarily unconverged. Three kinds:

- *Stationary but fluctuating* (the mean is usable, more iterations would not settle it): `ring_cw_h060` (the free CW jet on the fine mesh: 50-iteration means of Q 0.0713 ... 0.0771 m3/s from iteration 300 to 1000, means over 200 iterations 0.0740 / 0.0741 / 0.0738 m3/s, cycle of about 118 iterations; the reviewer finds 0.0716 ... 0.0776 m3/s from iteration 260 on with no trend and corrects the earlier wording 'not settled'); `duct_ccw_h102` (band 2.7 %, drift +0.4 %: 50-iteration means 0.0985 ... 0.0990 m3/s from iteration 450 to 700, after a rise from 0.0965 m3/s over iterations 301-350); `ring250_cw_h102` (band 9.0 %: 50-iteration means 0.0612 ... 0.0678 m3/s from iteration 200 to 800, means over 200 iterations 0.0628 / 0.0638 / 0.0637 m3/s; the drift of +1.1 % is the difference between the two halves of a window in which Q swings by several per cent).
- *Too short to tell*: `ringR_cw_h102` (350 iterations; Q between 0.067 and 0.089 m3/s in the averaging window) and `open_cw_h077` (500 iterations, drift -2.3 %). They were not continued.
- *No steady solution*: the CCW points at 5 and 10 Pa lie in the stalled part of the fan curve, where a steady frozen-rotor solution does not exist: at 5 Pa the flow wanders between 0.058 and 0.077 m3/s, and at 10 Pa it fell from 0.065 to 0.041 m3/s during the 250 iterations (the value given is the mean of the last 50). They are indications only; the reviewer advises against fitting a fan curve through them.

**Momentum diagnosis** (forces of the bodies on the air in the flow direction; full table above, everything in `results.json`).

- `ring_ccw_h077`: rotor +0.429 N (blades +0.463, hub -0.034), ring +0.010 N, wall +0.004 N, total +0.442 N; exit plane: J = 0.664 N, I = 0.429 N, forward flow 0.1030 m3/s, D = 160 mm; 0.1 m: I = 0.426 N, D = 206 mm, forward flow 0.1209 m3/s; 0.3 m: I = 0.419 N, D = 343 mm. axial jet
- `ring_cw_h077`: rotor +0.153 N (blades +0.147, hub +0.007), ring -0.043 N, wall -0.118 N, total -0.007 N; exit plane: J = 0.353 N, I = -0.025 N, forward flow 0.0861 m3/s, D = 179 mm; 0.1 m: I = -0.004 N, D = 136 mm, forward flow 0.0045 m3/s; 0.3 m: I = 0.002 N, D = n/a mm. radial jet along the wall (no axial jet 0.1 m downstream)
- `ring_ccw_h102`: rotor +0.430 N (blades +0.464, hub -0.034), ring +0.010 N, wall +0.006 N, total +0.445 N; exit plane: J = 0.661 N, I = 0.422 N, forward flow 0.1033 m3/s, D = 161 mm; 0.1 m: I = 0.417 N, D = 199 mm, forward flow 0.1149 m3/s; 0.3 m: I = 0.400 N, D = 336 mm. axial jet
- `ring_cw_h102`: rotor +0.156 N (blades +0.149, hub +0.007), ring -0.032 N, wall -0.125 N, total -0.001 N; exit plane: J = 0.344 N, I = -0.015 N, forward flow 0.0843 m3/s, D = 178 mm; 0.1 m: I = -0.017 N, D = 209 mm, forward flow 0.0162 m3/s; 0.3 m: I = 0.003 N, D = n/a mm. radial jet along the wall (no axial jet 0.1 m downstream)
- `ring_ccw_h060`: rotor +0.420 N (blades +0.452, hub -0.031), ring +0.009 N, wall +0.004 N, total +0.433 N; exit plane: J = 0.663 N, I = 0.424 N, forward flow 0.1020 m3/s, D = 159 mm; 0.1 m: I = 0.410 N, D = 213 mm, forward flow 0.1211 m3/s; 0.3 m: I = 0.419 N, D = 349 mm. axial jet
- `ring_cw_h060`: rotor +0.157 N (blades +0.160, hub +0.001), ring +0.006 N, wall -0.014 N, total +0.149 N; exit plane: J = 0.324 N, I = 0.179 N, forward flow 0.0780 m3/s, D = 170 mm; 0.1 m: I = 0.152 N, D = 349 mm, forward flow 0.1434 m3/s; 0.3 m: I = 0.130 N, D = 642 mm. axial jet
- `duct_ccw_h102`: rotor +0.355 N (blades +0.369, hub -0.014), ring +0.081 N, wall +0.017 N, total +0.453 N; exit plane: J = 0.640 N, I = 0.449 N, forward flow 0.1080 m3/s, D = 168 mm; 0.1 m: I = 0.430 N, D = 251 mm, forward flow 0.1433 m3/s; 0.3 m: I = 0.430 N, D = 395 mm. axial jet
- `duct_cw_h102`: rotor +0.162 N (blades +0.166, hub -0.004), ring +0.055 N, wall +0.019 N, total +0.236 N; exit plane: J = 0.356 N, I = 0.228 N, forward flow 0.0912 m3/s, D = 189 mm; 0.1 m: I = 0.210 N, D = 297 mm, forward flow 0.1381 m3/s; 0.3 m: I = 0.210 N, D = 466 mm. axial jet
- `open_ccw_h077`: rotor +0.558 N (blades +0.600, hub -0.043), ring n/a N, wall n/a N, total +0.558 N; exit plane: J = 0.693 N, I = 0.540 N, forward flow 0.1080 m3/s, D = 161 mm; 0.1 m: I = 0.533 N, D = 196 mm, forward flow 0.1293 m3/s; 0.3 m: I = 0.526 N, D = 282 mm. axial jet
- `open_cw_h077`: rotor +0.140 N (blades +0.157, hub -0.021), ring n/a N, wall n/a N, total +0.140 N; exit plane: J = 0.361 N, I = 0.119 N, forward flow 0.0872 m3/s, D = 181 mm; 0.1 m: I = 0.115 N, D = 262 mm, forward flow 0.1025 m3/s; 0.3 m: I = 0.119 N, D = 405 mm. axial jet
- `ring250_ccw_h102`: rotor +0.500 N (blades +0.538, hub -0.038), ring +0.006 N, wall -0.001 N, total +0.504 N; exit plane: J = 0.702 N, I = 0.488 N, forward flow 0.1079 m3/s, D = 163 mm; 0.1 m: I = 0.464 N, D = 219 mm, forward flow 0.1371 m3/s; 0.3 m: I = 0.438 N, D = 409 mm. axial jet
- `ring250_cw_h102`: rotor +0.141 N (blades +0.147, hub -0.006), ring -0.001 N, wall -0.010 N, total +0.131 N; exit plane: J = 0.338 N, I = 0.124 N, forward flow 0.0780 m3/s, D = 169 mm; 0.1 m: I = 0.093 N, D = 334 mm, forward flow 0.1249 m3/s; 0.3 m: I = 0.102 N, D = 581 mm. axial jet
- `ringR_ccw_h102`: rotor +0.492 N (blades +0.529, hub -0.037), ring +0.022 N, wall +0.019 N, total +0.533 N; exit plane: J = 0.696 N, I = 0.509 N, forward flow 0.1085 m3/s, D = 163 mm; 0.1 m: I = 0.506 N, D = 184 mm, forward flow 0.1181 m3/s; 0.3 m: I = 0.480 N, D = 274 mm. axial jet
- `ringR_cw_h102`: rotor +0.130 N (blades +0.134, hub -0.004), ring +0.021 N, wall -0.003 N, total +0.147 N; exit plane: J = 0.363 N, I = 0.151 N, forward flow 0.0870 m3/s, D = 179 mm; 0.1 m: I = 0.107 N, D = 439 mm, forward flow 0.1631 m3/s; 0.3 m: I = 0.085 N, D = 701 mm. axial jet
- `ring_ccw_h102_ke`: rotor +0.434 N (blades +0.472, hub -0.038), ring +0.010 N, wall +0.008 N, total +0.452 N; exit plane: J = 0.674 N, I = 0.428 N, forward flow 0.1050 m3/s, D = 163 mm; 0.1 m: I = 0.429 N, D = 202 mm, forward flow 0.1190 m3/s; 0.3 m: I = 0.432 N, D = 349 mm. axial jet
- `ring_ccw_h102_lam`: rotor +0.444 N (blades +0.478, hub -0.034), ring +0.011 N, wall +0.010 N, total +0.465 N; exit plane: J = 0.662 N, I = 0.440 N, forward flow 0.1036 m3/s, D = 161 mm; 0.1 m: I = 0.432 N, D = 195 mm, forward flow 0.1140 m3/s; 0.3 m: I = 0.396 N, D = 320 mm. axial jet
- `ring_cw_h102_lam`: rotor +0.156 N (blades +0.149, hub +0.007), ring -0.044 N, wall -0.119 N, total -0.007 N; exit plane: J = 0.351 N, I = -0.030 N, forward flow 0.0856 m3/s, D = 179 mm; 0.1 m: I = -0.009 N, D = 148 mm, forward flow 0.0043 m3/s; 0.3 m: I = 0.002 N, D = n/a mm. radial jet along the wall (no axial jet 0.1 m downstream)

Sharp ring, CCW: an open propeller in a hole. The rotor carries 97 % of the axial force on the air, ring and wall the rest. At the exit plane the jet fills 49 % of the opening area (a free propeller slipstream contracts to 50 % of the disc); the jet carries 0.103 m3/s forward, and 0.020 m3/s of that are drawn back into the opening along the bore wall, outside the blade tips. The axial impulse is conserved downstream (0.43 / 0.43 / 0.42 N at 1 mm / 0.1 m / 0.3 m against 0.44 N of total force), which closes the balance within 6 %. Q = 1.05 x the propeller limit sqrt(F_rotor A_disc / (2 rho)) = 0.079 m3/s and 0.68 x the duct limit sqrt(F_total A_ring / rho) = 0.123 m3/s. The short sharp ring with its 8.9 mm gap carries no load: it is a hole, not a duct. The k-epsilon and the laminar restart give the same picture (rotor share 96 % and 95 %).

Sharp ring, CW, coarse and medium mesh, and the laminar CW restart: the discharge clings to the wall, the net axial force on the air is zero, no jet is left 0.1 m downstream. Sharp ring CW on the fine mesh and all three CW variants: a free swirling jet (net axial force on the air 0.15 N on the fine mesh, 0.15 N rounded ring, 0.13 N 250 mm opening, 0.24 N duct).

Rounded ring and 250 mm opening, CCW: still a propeller in a hole (rotor 92 % and 99 % of the force, jet on 51 % and 42 % of the opening area). Duct, CCW: the housing carries a real share for the first time: rotor 78 %, bore and lips 18 %, wall 4 % of 0.453 N; the jet fills 60 % of the opening, the impulse is conserved (0.45 / 0.43 / 0.43 N) and Q = 0.84 x the duct limit. Duct, CW: rotor 69 %, jet on 76 % of the opening, Q = 1.05 x the duct limit. Q above that 'limit' shows what it is worth for a swirling jet: the pressure in the exit plane is below ambient (I = 0.23 N against J = 0.36 N), so less force is needed for the same flow than in a uniform jet at ambient pressure. No variant behaves as an ideal duct (jet at the opening area, rotor carrying half of the force); the duct variant comes closest. Open rotor: the propeller limit sqrt(T A_disc / (2 rho)) is 0.090 m3/s for CCW, between the disc flows ahead of and behind the rotor.

**Why the CW rotor thrust is only a third of the CCW one at the same flow.** Thrust follows the axial momentum the rotor has to give the air, not the volume flow. CCW: the blades work with their camber (zero-lift flow bound 0.203 m3/s), the air leaves as a fast annular jet between r = 45 and 93 mm (peak 6.2 m/s, momentum flux 0.66 N at the exit plane) and keeps going straight; its axial impulse of 0.43 N comes from the rotor alone. CW: the blades work against their camber (bound 0.120 m3/s); the same volume leaves slower through a wider annulus (r = 53 ... 100 mm, peak 4.3 m/s, momentum flux 0.35 N, hardly any backflow along the bore), and on the coarse and medium mesh this swirling discharge does not form an axial jet at all: it turns outward and runs along the downstream face of the wall. 0.1 m downstream the forward flow is 0.005 m3/s and the air on the axis moves back toward the fan. The low pressure under that wall jet pulls on ring and wall with 0.16 N against the flow, which cancels the 0.15 N of the rotor: the net axial force on the air is -0.007 N. The rotor only holds the pressure difference between its two faces (about 5 Pa on the bladed annulus instead of 14 Pa for CCW), and the shaft power is a third lower as well. In the free-jet state (fine mesh, the reviewer's run, every CW variant, the bare rotor) the rotor thrust is about the same (0.13 ... 0.16 N over all CW runs of this study at free delivery, attached or not), but nothing cancels it: the jet carries it away.

**Housing variants** (coarse mesh settings, free delivery, one run per variant and direction).

- ringR CCW (`ringR_ccw_h102`): Q = 0.0892 m3/s = 189 CFM, x 1.09 of the sharp ring on the same mesh; shaft 3.14 W; rotor thrust 0.492 N of 0.533 N total; propeller in a hole; 300 iterations, settled
- ringR CW (`ringR_cw_h102`): Q = 0.0810 m3/s = 172 CFM, x 0.98 of the sharp ring on the same mesh; shaft 1.83 W; rotor thrust 0.130 N of 0.147 N total; propeller in a hole; 350 iterations, outside the settled criterion (band 28.1 %)
- ring250 CCW (`ring250_ccw_h102`): Q = 0.0828 m3/s = 175 CFM, x 1.01 of the sharp ring on the same mesh; shaft 3.13 W; rotor thrust 0.500 N of 0.504 N total; propeller in a hole; 300 iterations, settled
- ring250 CW (`ring250_cw_h102`): Q = 0.0637 m3/s = 135 CFM, x 0.77 of the sharp ring on the same mesh; shaft 1.82 W; rotor thrust 0.141 N of 0.131 N total; propeller in a hole; 800 iterations, outside the settled criterion (band 9.0 %)
- duct CCW (`duct_ccw_h102`): Q = 0.0987 m3/s = 209 CFM, x 1.20 of the sharp ring on the same mesh; shaft 2.63 W; rotor thrust 0.355 N of 0.453 N total; between duct and propeller; 700 iterations, outside the settled criterion (band 2.7 %)
- duct CW (`duct_cw_h102`): Q = 0.0894 m3/s = 190 CFM, x 1.08 of the sharp ring on the same mesh; shaft 2.04 W; rotor thrust 0.162 N of 0.236 N total; between duct and propeller; 800 iterations, settled

*Rounded lips.* CCW (`ringR_ccw_h102`, settled): the flow rises by 9 % (0.0892 against 0.0820 m3/s on the same mesh size), the shaft power by 12 % and the rotor thrust by 14 %. The rotor still carries 92 % of the axial force on the air and the jet still fills only half of the opening (D = 163 mm at the exit plane): rounding removes the separation at the sharp inlet edge and lets the blade tips work harder, but with a tip gap of 8.9 mm the bore still does not act as a duct. CW (`ringR_cw_h102`): 0.081 m3/s (x 0.98), not settled after 350 iterations: Q wanders between 0.067 and 0.089 m3/s without a regular cycle. The discharge is a wide free swirling jet (forward flow 0.16 m3/s 0.1 m downstream, net axial force on the air +0.15 N, of which the rotor gives 0.13 N), not the wall-attached state of the sharp ring on the same mesh.

*250 mm opening.* CCW (`ring250_ccw_h102`, settled after 300 iterations, band 0.4 %): 0.0828 m3/s (x 1.01), shaft power +12 % (3.13 W), rotor thrust +16 % (0.500 N), rotor share 99 %. The jet is the one of the 9 in ring (D = 163 against 161 mm at the exit plane, which is 42 % of the larger opening); the wider hole only adds recirculation around the tips (backflow through the exit plane 0.025 against 0.021 m3/s) and moves the rotor toward the loading of the bare rotor (3.47 W, 0.558 N). CW (`ring250_cw_h102`, 800 iterations): 0.0637 m3/s (x 0.77 of the wall-attached baseline), fluctuating between 0.060 and 0.066 m3/s without a regular cycle and without a trend (see Convergence). A free swirling jet (net axial force on the air +0.13 N, rotor 0.14 N; D = 334 mm 0.1 m downstream). Flow, power and thrust (1.82 W, 0.141 N) are close to those of the bare rotor in CW (0.0682 m3/s through the disc, 1.86 W, 0.140 N): for CW a sharp 250 mm hole does little more than no housing.

*Duct.* CCW (`duct_ccw_h102`, 700 iterations): 0.0987 m3/s = 209 CFM (x 1.20), 2.63 W (-6 %), rotor thrust 0.355 N (-17 %). Forces on the air: rotor 0.355 N, bore and lips 0.081 N, wall 0.017 N, total 0.453 N. That is the total of the sharp ring (0.445 N on the same mesh), but 22 % of it now comes from the housing, and the same force moves more air: the jet is a little wider (D = 168 against 161 mm at the exit plane, 60 % of the smaller opening) and slower (4.9 against 5.1 m/s top-hat velocity), and the backflow through the exit plane drops from 0.021 to 0.009 m3/s. Q = 0.84 x the duct limit and 1.37 x the propeller limit. The run misses the 'settled' criterion by its band (2.7 %): Q fluctuates between 0.0971 and 0.0998 m3/s about a steady mean (see Convergence). CW (`duct_cw_h102`, 800 iterations, settled, band 0.9 %): 0.0894 m3/s = 190 CFM (x 1.08 of the wall-attached baseline), 2.04 W (+5 %), rotor thrust 0.162 N; a free axial jet with 0.236 N of net force on the air, of which the rotor gives 69 %; jet on 76 % of the opening.

*Reading the CW ratios.* The CW baseline on the same mesh (`ring_cw_h102`) is in the wall-attached state; all three CW variants are free jets. Against the free jet of the sharp ring (0.0740 m3/s on the fine mesh, 0.0771 m3/s in the reviewer's run; other meshes, so indicative only) the CW ratios are x 1.05 ... 1.10 (ringR), x 0.83 ... 0.86 (ring250), x 1.16 ... 1.21 (duct): for the lips and the duct that is about the CCW gain (x 1.09, x 1.20). No CW variant reproduces the wall-attached state, which supports the reviewer's choice of the free jet as the CW value.

*What limits these numbers.* One run per variant and direction on the coarse mesh settings. In the duct the 3 mm tip gap is about two cells wide (1.6 mm cells), and the MRF cylinder (r = 110 mm) reaches the bore, which is declared a non-rotating patch: the leakage through the gap is modelled crudely. The independent review did not cover the variants.

**Closure check** (restarts of the converged k-omega SST field on the coarse mesh).

- `ring_ccw_h102_ke` (kEpsilon, 500 iterations from `ring_ccw_h102`): Q = 0.0829 m3/s (+1.1 %), shaft power 2.85 W (+1.8 %), rotor thrust 0.434 N (+1.0 %); band of Q 0.4 %, drift +0.1 %
- `ring_ccw_h102_lam` (laminar, 150 iterations from `ring_ccw_h102`): Q = 0.0832 m3/s (+1.4 %), shaft power 2.81 W (+0.4 %), rotor thrust 0.444 N (+3.2 %); band of Q 0.2 %, drift +0.0 %
- `ring_cw_h102_lam` (laminar, 200 iterations from `ring_cw_h102`): Q = 0.0850 m3/s (+2.4 %), shaft power 1.92 W (-0.8 %), rotor thrust 0.156 N (-0.4 %); band of Q 1.4 %, drift -0.7 %

All three restarts start from the converged k-omega SST field on the coarse mesh and settle (bands 0.4 / 0.2 / 1.4 %). They change Q by +1.1 % (k-epsilon, CCW), +1.4 % (laminar, CCW) and +2.4 % (laminar, CW), the shaft power by +1.8 / +0.4 / -0.8 % and the rotor thrust by +1.0 / +3.2 / -0.4 %. The flow pattern does not change: CCW stays a propeller in a hole, and the laminar CW restart stays in the wall-attached state it was started from (net axial force on the air -0.007 N, forward flow 0.1 m downstream 0.004 m3/s); a restart cannot say which CW state a fresh start would reach. On this mesh a 'laminar' run is not a resolved laminar flow (the mesh and the upwind-biased scheme supply dissipation), so this measures the sensitivity to the turbulence model, not the truth at Re = 2e4 ... 5e4; and with an eddy-viscosity ratio of about 1 in the rotor zone (reviewer) the model has little to act on, so the small changes are no validation of the near-wall treatment. In the k-epsilon restart the fluxes through the two plenum boundaries differ by 0.9 % in the mean (the downstream boundary flux is noisy); Q is the upstream flux.

**Fan curve and grille effect** (sharp ring, medium mesh; back pressure = total pressure of the downstream plenum).

- CCW: 0.0 Pa: 0.0831 m3/s, 2.78 W; 2.5 Pa: 0.0748 m3/s, 2.81 W; 5.0 Pa: 0.0666 m3/s, 2.68 W (not settled); 10.0 Pa: 0.0406 m3/s, 2.84 W (not settled)
- CW: 0.0 Pa: 0.0840 m3/s, 1.92 W; 2.5 Pa: 0.0748 m3/s, 2.02 W; 5.0 Pa: 0.0581 m3/s, 2.31 W

System curve dp = K rho/2 (Q/A)^2 with A = 0.0360 m2 (opening minus hub):

- CCW: K = 0.5: 0.0784 m3/s = 166 CFM at 1.4 Pa (94 % of free delivery); K = 1.0: 0.0746 m3/s = 158 CFM at 2.6 Pa (90 % of free delivery); K = 2.0: 0.0687 m3/s = 146 CFM at 4.4 Pa (83 % of free delivery)
- CW: K = 0.5: 0.0787 m3/s = 167 CFM at 1.4 Pa (94 % of free delivery); K = 1.0: 0.0744 m3/s = 158 CFM at 2.6 Pa (89 % of free delivery); K = 2.0: 0.0652 m3/s = 138 CFM at 3.9 Pa (78 % of free delivery)

Near free delivery both curves fall by about 0.0035 m3/s per Pa (10 % of the flow for 2.5 Pa): the fan is weak against pressure, as expected of a propeller in a hole. CCW is stalled and unsteady from about 5 Pa on; CW stays steady up to 5 Pa but loses flow faster (0.058 m3/s at 5 Pa). The CW points were started from the wall-attached solution and sit on that state; the fan curve of the free CW jet was not computed. The lumped K does not describe what a grille 20-40 mm from the blades does to the swirl, nor the blockage by the solid 72 mm centre cap, which covers the hub and costs little.

**Bare rotor** (`open_ccw_h077`, medium mesh settings without the wall, 543 k cells): thrust 0.56 N and shaft power 3.5 W, both larger than in the sharp ring (0.43 N, 2.8 W). In free air the blade tips draw air in radially, which the wall prevents; the sharp ring makes the rotor work less, not more. For the same reason the flow of the open rotor has no single value: 0.066 m3/s cross the tip-radius disc 4 mm ahead of the rotor and 0.104 m3/s the disc 5 mm behind it. The tabulated 0.085 m3/s is their mean and half the difference (22 %) is in the band. Momentum theory for a free propeller with this thrust gives sqrt(T A_disc / (2 rho)) = 0.090 m3/s. CW (`open_cw_h077`): 0.068 m3/s through the disc (0.060 ahead, 0.076 behind), thrust 0.14 N, 1.9 W; the run is not settled after 500 iterations (the disc flow wanders between 0.065 and 0.072 m3/s) and was not continued. Against its camber the bare rotor moves a fifth less air than with it, at a quarter of the thrust.

**Independent review** (`analysis/review_cfd/result.json`, evidence in `analysis/review_cfd/checks/`; verdict "sound with corrections"). It covers the six baseline runs and the back-pressure points, not the housing variants and not the closure restarts. Confirmed with the reviewer's own reader of the saved fields: the rotor geometry in the mesh, the closed wall, the MRF zone and the sign of the rotation, the boundary conditions, the momentum balance, and Q recomputed from the face fluxes inside the ring (within 0.5 % of the values here). Its corrections, all taken over in this file:

1. CW is two flow states (see Result and Mesh sensitivity). Reviewed CW value: 0.076 m3/s = 161 CFM (138 ... 186), the free jet; the wall-attached state (0.083 ... 0.084 m3/s) is not to be used as the CW value.
2. The mesh scatter is not the accuracy; reviewed CCW value 0.0825 m3/s = 175 CFM (148 ... 193).
3. Longer MRF zone (`analysis/review_cfd/runs/mrfz_ccw_h077`, `analysis/review_cfd/runs/mrfz_cw_h077`, medium mesh size): CCW Q 0.0831 m3/s (+0.0 %), 2.91 W (+4.6 %), 0.450 N (+4.9 %), same flow pattern; CW after 400 iterations a free jet, Q 0.0771 m3/s (band 6.9 %), 1.59 W, 0.125 N. The CCW flow is robust to the position of the MRF interface; the attached CW state is not.
4. An earlier version of this file said that the converged fields stay below 15 m/s. They do not: the saved fields reach 16.6 m/s for CCW and 22.4 m/s for CW on mesh_h077 (at the hooked leading edge). The 40 m/s limiter is inactive in them all the same.
5. `ring_cw_h060` was called 'not settled'. It is statistically stationary but fluctuating; its mean is a fair value of the free-jet state, and more iterations would only show whether the jet eventually attaches.
6. Back-pressure points: only the 2.5 Pa points and CW at 5 Pa are settled, and the CW points sit on the wall-attached state.

Left open by the review: which CW state a real fan takes (a grille, the housing rim or a window frame would decide; a steady frozen-rotor RANS cannot), the near-wall and transition error at these Reynolds numbers, and the difference between a steady frozen rotor and the real unsteady flow (no transient run was made).

**Added after the first version, and what is still not done.** The first version of this file was written with 16 runs; the `duct` and `ring250` variants, the k-epsilon restart and the laminar CW restart had been dropped for lack of CPU time. The study lead has run them since (`scripts/queue5b.sh` with the file `RUN_TAIL5`, then `scripts/queue6.sh`; logs `queue5.log`, `queue6.log`): `duct_ccw_h102` (700 iterations), `duct_cw_h102` (800 iterations), `ring250_ccw_h102` (300 iterations), `ring250_cw_h102` (800 iterations), `ring_ccw_h102_ke` (500 iterations), `ring_cw_h102_lam` (200 iterations). The first runs of `duct_ccw_h102`, `duct_cw_h102`, `ring250_cw_h102`, `ring_ccw_h102_ke` had 300 / 400 / 400 / 200 iterations and were extended by `scripts/queue6.sh`. All of them, and the laminar CCW restart and `ringR`, are on the coarse mesh settings (h0 = 102.4 mm), not the medium ones as first planned; `plot_data/` holds the coarse-mesh fields for them. Still not done: more iterations for `ringR_cw_h102`, `open_cw_h077` and the stalled back-pressure points; the variants on a finer mesh; a fresh CW start with another closure and a transient (sliding-mesh) run, which is what it would take to decide between the two CW states; a mesh with prism layers to test the near-wall treatment.
<!-- DETAILS-END -->

## What limits the accuracy

<!-- CAVEATS-BEGIN -->
1. **Housing (the largest unknown).** The real bore around the impeller, its lips, the motor on the -Z side, the three-armed mount, the 72 mm centre cap and both grilles are not modelled. The housing variants show how far the bore alone moves the flow: from x 0.77 (sharp 250 mm opening, CW) to x 1.20 (close-fitting duct, CCW) of the sharp ring. The grilles enter only as a lumped loss on the fan curve of the sharp ring. A grille close to the blades also changes the swirl and, for CW, may decide whether the discharge clings to the wall.
2. **Geometry.** The impeller is reverse-engineered from photos. Camber +-1 mm and scale +-2 % are worth about +-8 % of Q (geometry audit); this is the largest term of the error budget of 7 of the 10 cases; larger terms: `ringR` CW (the iteration scatter of the unsettled run, 14 %), the bare rotor CCW (the definition of the disc flow, 22 %), the bare rotor CW (the definition of the disc flow, 11 %).
3. **Steady frozen-rotor RANS.** The housing is axisymmetric, so no rotor-stator interaction is lost, but the stalled back-pressure points and the CW flow are unsteady: for CW the steady solver returns either the wall-attached branch (sharp ring, coarse and medium mesh) or a free jet (fine mesh, the reviewer's run, every CW variant), which fluctuates in all of these runs except the duct, and it cannot say which one a real fan takes. The MRF zone ends 3.6 mm / 5 mm from the blade edges; the reviewer's run with a longer zone leaves the CCW flow unchanged (+0.0 %), raises the shaft power by 4.6 % and the rotor thrust by 4.9 %, and gives the free jet for CW. 5 % stay in the budget of Q for the frozen-rotor treatment as a whole; that is an assumption, no transient run was made.
4. **Low Reynolds number and wall treatment.** The chord Reynolds number is 2e4 ... 5e4. k-omega SST runs fully turbulent with wall functions on a mesh without prism layers (y+ on the blades 7-11 on average, up to 45). Laminar separation and transition are not modelled. The closure restarts change Q by at most 2.4 %, but they share the mesh: they give the size of the closure effect, not the right answer. The reviewer's judgement for this item is -15 / +10 % on Q, with the CCW flow more likely 5-10 % too high than too low.
5. **Convergence.** The judgement rests on Q, force and torque, not on the residuals. The initial residuals at the last iteration fall below 1e-3 for U only in the 5 steady wall-attached CW solutions (down to 6e-5 for U and 1e-7 for p). In 14 of the 22 runs they stay above 5e-3 for U (typically 2e-2 for U and 4e-5 for p, at worst 5e-2 and 2e-4): all 7 runs outside the 'settled' criterion and 7 settled runs with an axial jet. 7 of 22 runs are outside the 'settled' criterion: 3 fluctuate about a steady mean, 2 are too short to tell, 2 have no steady solution (see Convergence). The variant and closure runs are single runs of 150-800 iterations on the coarse mesh.
6. **Domain.** A 1.3 m box with total-pressure boundaries 0.65 m from the fan cuts the far field of the jet. The fluxes through the two plenum boundaries agree within 0.5 % in the mean in every run except `ring_ccw_h102_ke` (0.9 %).
7. **Speed.** 1250 rpm is taken from sibling models. Q scales with rpm, pressures and thrust with rpm^2, shaft power with rpm^3.
8. **Shaft power** is aerodynamic only (1.7 ... 3.5 W per impeller over all cases, reviewed values included). It cannot be compared with the 65 W nameplate input of two small induction motors.
9. **Rotor thrust** includes the force on the disc that closes the cup of the hub (-0.047 N for CCW, reviewer); in the product the cup faces the motor.
<!-- CAVEATS-END -->

## Files

| Path | Content |
|---|---|
| `results.json` | Every number: runs, meshes, mesh sensitivity, fan-curve points and slopes, housing variants, closure check, momentum diagnosis, grille effect, low / best / high with the error budget, the product estimate (`product_estimate_per_impeller_1250rpm`, with the candidates that set its ends and the values of the previous definition), and the values of the independent review that this file quotes (`independent_review`) |
| `results_raw.json`, `results_tables.md` | Machine-collected summaries and the tables above |
| `histories/<run>_history.csv` | Per iteration: Q on both plenum boundaries, Q on the two ring planes (every 5th), force and moment on the rotor, shaft power |
| `histories/<run>_residuals.csv` | Initial residuals per iteration |
| `plot_data/<run>_planeY0.csv`, `_planeX0.csv` | U, p, k, nut on the planes y = 0.2 mm (passes between the blades) and x = 0.2 mm (cuts two blades). No x0 file for `ring_ccw_h102`, `ring_ccw_h077`, `ring_ccw_h060`, `ring_cw_h102` and `ring_cw_h077`; no sampled fields at all for the five back-pressure runs |
| `plot_data/<run>_exitplane_{minus,plus}.csv` | The same on planes 1 mm outside the two ends of the opening (z = -41.1 mm and z = +6.1 mm; duct: z = -61.1 mm and z = +26.1 mm) |
| `plot_data/<run>_exit_profile_{minus,plus}.csv` | Azimuthal mean / min / max of the axial velocity versus radius on those planes, mean radial and tangential velocity, pressure, cumulative flow |
| `plot_data/<run>_exit_line_*.csv`, `_axis.csv` | Line samples across the ring ends and along the axis |
| `plot_data/fan_curve.csv` | Sharp ring, mesh_h077: direction, back pressure, Q, shaft power, rotor thrust, settled yes / no |
| `plot_data/housing_variants.csv` | Variant, direction, Q, shaft power, rotor thrust, total axial force on the air ("total thrust"), dimensions, mesh |
| `runs/<run>/diagnosis.json` | Momentum diagnosis of a free-delivery run (also in `results.json`, key `momentum_diagnosis`) |
| `PROGRESS.md`, `queue*.log` | Log of the work and of the job queues (`queue5.log`: the variants and closure restarts, `queue6.log`: the added iterations) |
| `../review_cfd/result.json` | The independent review (not part of this directory). `finalize.py` copies the numbers this file quotes into `results.json` |
| `runs/<run>/` | Case directory: `system/`, `constant/`, `0.orig/`, logs, `postProcessing/` (raw function-object output, VTK planes), `history.csv`, `summary.json`, and the last time step in `processor*/` |
| `mesh_*/` | Mesh cases: dictionaries, logs, the decomposed mesh in `processor*/constant/polyMesh` |
| `geometry/` | STL surfaces in metres made by `scripts/make_geometry.py` |
| `scripts/` | `variants.py` (housing variants), `make_geometry.py`, `make_case.py`, `post.py`, `sample_post.py`, `diag.py`, `collect.py`, `finalize.py`; `readme_judgements.py`, `readme_notes.py`, `readme_fill.py` (the text blocks of this file, with their numbers from `results.json`) and `check_readme.py` (compares the flow rates quoted in the Result block with `results.json` and the review, and the static statements on the cut planes, on the files in `plot_data/` and the iterations asked for in `run_all.sh` with what is there); `clean.py` (removes old time folders of finished runs); the job queues that were used (`queue1.sh` ... `queue5.sh`, `queue5b.sh` for the variants and closure restarts, `queue6.sh` for the added iterations); `sha1shim.c` |

Run names: `<case>_<direction>_<mesh>[_bp<Pa>][_lam|_ke]`. `ring_ccw_h077_bp2p5` = ring, CCW, mesh `mesh_h077`, 2.5 Pa back pressure;
`duct_ccw_h102` = housing variant "duct" on `mesh_duct_h102`; `_lam` / `_ke` = laminar / k-epsilon restart.
The runs link to the decomposed mesh (`runs/<run>/processor*/constant` are symbolic links into `mesh_*/`).

## How to rerun

Everything, from `deliverables/fan.stl` (about 3 h on 4 cores), including the numbers and the text blocks of this file:

```bash
analysis/cfd/run_all.sh
```

`run_all.sh` stops if `runs/` already holds solver logs, as this repository does: a run directory with a log is continued, not
repeated, and its start-up iterations are skipped. Move `runs/` away first (`mv analysis/cfd/runs analysis/cfd/runs.stored`).
The script repeats the 22 runs of this study with their numbers of iterations; the two runs of the independent review
(`analysis/review_cfd`) and the reviewed values are not regenerated.

`run_all.sh` lists the runs in the order of the study. The study itself was run through the job queues `scripts/queue1.sh` ...
`scripts/queue5.sh`; the runs added last came from `touch RUN_TAIL5; scripts/queue5b.sh` (meshes and first runs of `duct` and
`ring250`, the k-epsilon restart, the laminar CW restart) and from `scripts/queue6.sh` (more iterations for `duct_ccw_h102`,
`duct_cw_h102`, `ring250_cw_h102` and `ring_ccw_h102_ke`). Both skip what is already finished.

One run, for example ring / CCW on the medium mesh:

```bash
cd analysis/cfd
export WM_PROJECT_DIR=/usr/share/openfoam
gcc -shared -fPIC -O2 -o scripts/libsha1shim.so scripts/sha1shim.c
python3 scripts/make_geometry.py
python3 scripts/make_case.py mesh --h0 0.0768 --out mesh_h077 && mesh_h077/Allmesh
python3 scripts/make_case.py run --mesh mesh_h077 --out runs/ring_ccw_h077 --rot CCW --end 500 && runs/ring_ccw_h077/Allrun
python3 scripts/post.py runs/ring_ccw_h077
```

- `Allrun [endTime]` continues from the latest time step, so `runs/ring_cw_h077/Allrun 1200` adds iterations to an existing run.
- A point with back pressure: add `--bp <Pa> --init runs/<converged run>` to `make_case.py run`.
- `make_case.py mesh --open` and `make_case.py run --open` give the bare rotor.
- A housing variant: `python3 scripts/make_geometry.py --variant duct`, then `--variant duct` on `make_case.py mesh` and `run`.
  `run --diag` records the forces on ring and wall and the jet planes; `run --model laminar|kEpsilon --init runs/<run>` restarts
  with another closure. `make_case.py diag --out runs/<run>` writes `system/diagDict` for a run made without `--diag`.
- Run the jobs one after the other. Two 4-rank jobs at once on 4 cores are several times slower.
- Numbers and text after a new or longer run: `python3 scripts/collect.py` (some minutes: it post-processes and re-samples every
  run), then `python3 scripts/finalize.py && python3 scripts/readme_judgements.py && python3 scripts/readme_notes.py &&
  python3 scripts/readme_fill.py && python3 scripts/check_readme.py` (seconds). `readme_judgements.py` holds the hand-written
  sentences; it stops with a message if one of its statements (which run is in which flow state, which runs fluctuate about a
  steady mean) no longer agrees with `results.json`, and the sentence has to be revised then.

## Two things this OpenFOAM build needs

1. **Function objects abort** with `FOAM FATAL IO ERROR: error in IOstream "sha1"` as soon as `controlDict` has a
   `functions` entry (also in `postProcess`). `scripts/sha1shim.c` replaces `Foam::dictionary::digest()` by a constant
   through `LD_PRELOAD`; `Allrun` sets it. The digest is only used to notice edited function-object dictionaries at
   run time.
2. **A run does not write its last step** unless it is a write time. `Allrun` therefore sets the write interval of the
   60 start-up iterations to 60.
