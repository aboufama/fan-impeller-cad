# CFD of the fan impeller (OpenFOAM v1912) — `analysis/cfd/`

Steady RANS of ONE impeller (`deliverables/fan.stl`) at 1250 rpm. All flows are per impeller.
Numbers: `results.json`. Convergence histories: `histories/*.csv`. Sampled fields for plotting: `plot_data/*.csv`.

## Result

<!-- RESULT-BEGIN -->
All numbers are for ONE impeller at 1250 rpm, rho = 1.20 kg/m3, free delivery unless a back pressure is given.

| case | rotation | best estimate |
|---|---|---|
| ring (sharp 9 in opening in a wall) | CCW | **0.082 m3/s = 174 CFM** (low 0.074 / high 0.090 m3/s, 157 ... 192 CFM), air toward -Z, shaft power 2.8 W, axial thrust on the rotor 0.43 N |
| ring (sharp 9 in opening in a wall) | CW | **0.080 m3/s = 170 CFM** (low 0.070 / high 0.091 m3/s, 148 ... 192 CFM), air toward +Z, shaft power 1.9 W, axial thrust on the rotor 0.15 N |
| open (bare rotor; flow through the disc r <= 105.4 mm) | CCW | **0.085 m3/s = 180 CFM** (low 0.064 / high 0.106 m3/s, 136 ... 224 CFM), air toward -Z, shaft power 3.5 W, axial thrust on the rotor 0.56 N |
| open (bare rotor; flow through the disc r <= 105.4 mm) | CW | **0.068 m3/s = 144 CFM** (low 0.057 / high 0.079 m3/s, 121 ... 168 CFM), air toward +Z, shaft power 1.9 W, axial thrust on the rotor 0.14 N |
| ringR (9 in opening, lips rounded r = 15 mm), coarse mesh | CCW | **0.089 m3/s = 189 CFM** (low 0.080 / high 0.098 m3/s, 170 ... 208 CFM), air toward -Z, shaft power 3.1 W, axial thrust on the rotor 0.49 N |
| ringR (9 in opening, lips rounded r = 15 mm), coarse mesh | CW | **0.081 m3/s = 172 CFM** (low 0.067 / high 0.095 m3/s, 142 ... 201 CFM), air toward +Z, shaft power 1.8 W, axial thrust on the rotor 0.13 N |

**Sharp 9 in ring, free delivery, no grilles:** CCW 0.082 m3/s = 174 CFM (157 ... 192) toward -Z; CW 0.080 m3/s = 170 CFM (148 ... 192) toward +Z. The two directions move the same volume within the error band. CCW does it with a fast axial jet (rotor thrust 0.43 N, shaft power 2.8 W), CW with a slower swirling discharge (0.15 N, 1.9 W) that has two states (attached to the wall or detached, see Details).

**Bare rotor in free air:** CCW 0.085 m3/s = 180 CFM through the rotor disc (136 ... 224), thrust 0.56 N, 3.5 W; CW 0.068 m3/s = 144 CFM (121 ... 168), thrust 0.14 N, 1.9 W. The disc flow depends on where the disc is put (CCW: 0.066 m3/s ahead of the rotor, 0.104 m3/s behind it; the number given is the mean), and the CW run is not settled (band 10 %).

**Housing sensitivity** (coarse mesh; Q relative to the sharp ring on the same mesh): ringR CCW: x 1.09; ringR CW: x 0.98. Rounding both lips (r = 15 mm) changes the CCW flow by +9 % and the CW flow by -2 %: the sharp inlet edge does cost flow. Opening diameter and tip gap were NOT tested: the `ring250` and `duct` variants are prepared but were not run (see 'Not done' under Details), so this study does not say what a close, long duct would deliver. Momentum theory gives a ceiling only: if the rotor of the sharp ring put its axial force into a jet that fills the opening, the flow would be sqrt(F A_ring / rho) = 0.123 m3/s (x 1.5), and an ideal duct at the same ideal power gives x 1.59 of an open propeller; that is about 0.13 m3/s = 275 CFM per impeller, still far from 435 CFM. Treat it as a bound from theory, not as a result.

**Closure:** laminar restart (CCW): Q +1.4 %, shaft power +0.4 %. The flow rate hardly depends on the closure: thin blades with sharp edges fix the separation lines, and the forces are pressure forces. A floor of 3 % is kept in the error budget, because this is one restart of 150 iterations on the coarse mesh, for CCW only.

**Grilles** (lumped loss K on the net opening area, from the fan curve of the sharp ring): K = 0.5 / 1 / 2 leave 94 % / 90 % / 83 % of the free-delivery flow for CCW and 94 % / 89 % / 78 % for CW. Grilles with K around 1 cost about a tenth of the flow; they do not change the comparison with the published figure. The K = 2 value for CCW rests on the unsettled 5 Pa point (+-0.005 m3/s).

**Product estimate** (one impeller in a housing between the variants, with grilles): CCW: 0.077 m3/s = 163 CFM (130 ... 197), twin unit 327 CFM (259 ... 393); CW: 0.070 m3/s = 149 CFM (113 ... 180), twin unit 298 CFM (225 ... 360). Best = sharp-ring estimate x mean of the sharp and the rounded lips x grille loss K = 1; low / high = extremes of the housings that were run (ring and ringR; ring250 and duct were not run) with K = 2 / K = 0.5 on top of the error band. 

**Against the published 870 CFM** (taken as the twin unit on high): two impellers in sharp rings give 2 x 174 = 348 CFM without grilles, about 316 CFM with a grille loss of K = 1; the largest free-delivery flow of any housing computed here is 189 CFM per impeller (ringR), 378 CFM for the pair. 870 CFM is 2.5 x the sharp-ring value. It is equal to twice the inviscid zero-lift bound of the bladed annulus for CCW (2 x 0.203 m3/s = 860 CFM), the flow at which the blades would do no work, so it cannot be a delivered flow of this impeller at 1250 rpm in any housing; the sharp-ring configuration would need about 3125 rpm for 435 CFM per impeller. The thrust measured on a sibling model (0.33 ... 0.64 N per fan, research notes) brackets the computed axial force of 0.44 N per impeller; the 754 CFM box test of the same sibling does not fit the computation. 

**Closest to the product:** the sharp 9 in ring (`ring`) with a grille loss of about K = 1, with the rounded ring (`ringR`) as the favourable side for the lips; this is the product estimate above. Reasons: (1) the fan is sold as '9 inch' with an 8.3 in blade, so a bore of about 228.6 mm (tip gap about 9 mm) is the natural reading, while 250 mm is the visible grille opening and not necessarily the bore; (2) a moulded housing has edge radii of a few millimetres, between the sharp edge and the 15 mm of `ringR`; (3) a 3 mm tip gap over 85 mm (`duct`) is not credible for a low-cost moulded housing around a flexible one-piece impeller: it is the upper bound for a good housing; (4) the product has a grille on each side, and the fan curve shows that such losses cost flow directly.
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
| Housing variants | `scripts/variants.py`. "ringR": the 228.6 mm opening, 45 mm long, both lips rounded with r = 15 mm. "ring250": sharp-edged 250 mm opening, 45 mm long (tip gap 19.6 mm). "duct": 216.8 mm bore (tip gap 3 mm), 85 mm long (z = +25 ... -60 mm), both lips rounded with r = 15 mm; here the MRF cylinder (r = 110 mm) reaches the bore, which is declared a non-rotating patch. All three are prepared for the COARSE mesh (0.32 million cells for `ringR`); only `ringR` was run (CCW 300, CW 350 iterations). `ring250` and `duct` have geometry, case generator and queue entries but were NOT meshed or run |
| Closure check | Restart of the converged k-omega SST field of the coarse-mesh baseline (`ring_ccw_h102`) with `simulationType laminar` (`_lam`), 150 iterations. A restart with standard k-epsilon and wall functions (`_ke`, epsilon = 0.09 k omega as start) is prepared in `make_case.py` and in the queue; it was NOT run |
| Domain | Box. Half-width 0.63-0.67 m in x and y, 0.64-0.69 m of plenum depth on each side of the wall (depends on the background cell size) |
| Open boundaries | All outer faces of each plenum are one patch (`plenumPlus` for z > wall, `plenumMinus` for z < wall): p `totalPressure` (p0 = 0; back pressure = p0 > 0 on the downstream patch), U `pressureInletOutletVelocity`, k / omega `inletOutlet` (k = 1e-3 m2/s2, omega = 10 1/s on inflow). Either side can be the inlet |
| Numerics | Convection of U: `linearUpwind` (second order); k, omega: `upwind`. Gradients: Gauss linear, cell-limited for U. Laplacian: `limited corrected 0.33`. SIMPLEC, relaxation U 0.8 / p 0.9 / k, omega 0.7. A fresh start runs 60 first-order SIMPLE iterations first (`fvSchemes.start`, `fvSolution.start`) |
| Safety net | `fvOptions` `limitVelocity` 40 m/s. It only matters in the first iterations: the converged fields stay below 15 m/s |

Flow rate: the wall separates the two plenums, so the flux through the opening equals the net flux through either
plenum boundary. `Q` is the flux through the UPSTREAM plenum boundary (`sum(phi)` on the patch, every iteration).
The downstream boundary gives the same mean (the difference is the "mass balance" column) but is noisier from
iteration to iteration. Two cut planes inside the ring (z = +4.1 mm and z = -39.1 mm, `areaNormalIntegrate` of U) are
recorded as a cross-check; they interpolate cell values and are within 2 % of the exact flux.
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
They were planned on the medium settings; with three job queues sharing the four cores that did not fit into the time, and the
baseline ring agrees between the coarse and the medium mesh within 1.3 % in both directions, so each variant is compared with
the baseline run on the same mesh size (`ring_ccw_h102`, `ring_cw_h102`).

## Results

<!-- TABLES-BEGIN -->
| run | case | mesh (cells) | rot. | back pr. Pa | Q m3/s | CFM | air to | shaft W | thrust on rotor N | iters | Q band % | conv. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `duct_ccw_h102` | duct | duct_h102 (362 k) | CCW | 0.0 | 0.0987 | 209 | -Z | 2.63 | +0.355 | 700 | 2.69 | no |
| `duct_cw_h102` | duct | duct_h102 (362 k) | CW | 0.0 | 0.0894 | 190 | +Z | 2.04 | -0.162 | 800 | 0.91 | yes |
| `open_ccw_h077` | open | open_h077 (543 k) | CCW | 0.0 | 0.0849 | 180 | -Z | 3.47 | +0.558 | 500 | 0.01 | yes |
| `open_cw_h077` | open | open_h077 (543 k) | CW | 0.0 | 0.0682 | 144 | +Z | 1.86 | -0.140 | 500 | 10.53 | no |
| `ring250_ccw_h102` | ring250 | ring250_h102 (327 k) | CCW | 0.0 | 0.0828 | 176 | -Z | 3.13 | +0.500 | 300 | 0.45 | yes |
| `ring250_cw_h102` | ring250 | ring250_h102 (327 k) | CW | 0.0 | 0.0637 | 135 | +Z | 1.82 | -0.141 | 800 | 8.96 | no |
| `ringR_ccw_h102` | ringR | ringR_h102 (322 k) | CCW | 0.0 | 0.0892 | 189 | -Z | 3.14 | +0.492 | 300 | 0.14 | yes |
| `ringR_cw_h102` | ringR | ringR_h102 (322 k) | CW | 0.0 | 0.0810 | 172 | +Z | 1.83 | -0.130 | 350 | 28.06 | no |
| `ring_ccw_h060` | ring | h060 (863 k) | CCW | 0.0 | 0.0819 | 174 | -Z | 2.72 | +0.420 | 500 | 1.72 | yes |
| `ring_ccw_h077` | ring | h077 (546 k) | CCW | 0.0 | 0.0831 | 176 | -Z | 2.78 | +0.429 | 500 | 0.45 | yes |
| `ring_ccw_h077_bp10` | ring | h077 (546 k) | CCW | 10.0 | 0.0406 | 86 | -Z | 2.85 | +0.611 | 250 | 9.05 | no |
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
| `mesh_duct_h102` | 102.4 | 362042 | 0.80 | 3.20 | 64.9 | 2.39 | 5.6 | Mesh OK |
| `mesh_h060` | 60.0 | 863303 | 0.47 | 1.88 | 65.0 | 2.99 | 5.1 | Mesh OK |
| `mesh_h077` | 76.8 | 545716 | 0.60 | 2.40 | 65.0 | 2.59 | 5.0 | Mesh OK |
| `mesh_h102` | 102.4 | 313647 | 0.80 | 3.20 | 65.0 | 2.39 | 5.6 | Mesh OK |
| `mesh_open_h077` | 76.8 | 542867 | 0.60 | 2.40 | 65.0 | 2.39 | 5.0 | Mesh OK |
| `mesh_ring250_h102` | 102.4 | 327284 | 0.80 | 3.20 | 65.0 | 2.39 | 5.6 | Mesh OK |
| `mesh_ringR_h102` | 102.4 | 322074 | 0.80 | 3.20 | 65.0 | 2.39 | 5.6 | Mesh OK |

Housing variants, free delivery, k-omega SST ("Q / ring" = relative to the sharp 9 in ring on the same mesh size):

| variant | opening mm | length mm | lips | tip gap mm | rot. | Q m3/s | CFM | Q / ring | shaft W | rotor thrust N | total thrust N | rotor share | behaves as | settled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ring (`ring_ccw_h077`) | 228.6 | 45 | sharp | 8.9 | CCW | 0.0831 | 176 | 1.00 | 2.78 | 0.429 | 0.443 | 0.97 | propeller in a hole | yes |
| ring (`ring_cw_h077`) | 228.6 | 45 | sharp | 8.9 | CW | 0.0840 | 178 | 1.00 | 1.92 | 0.153 | -0.007 | - | radial discharge along the wall (net axial force about zero) | yes |
| ringR (`ringR_ccw_h102`) | 228.6 | 45 | r = 15 mm | 8.9 | CCW | 0.0892 | 189 | 1.09 | 3.14 | 0.492 | 0.533 | 0.92 | propeller in a hole | yes |
| ringR (`ringR_cw_h102`) | 228.6 | 45 | r = 15 mm | 8.9 | CW | 0.0810 | 172 | 0.98 | 1.83 | 0.130 | 0.147 | 0.88 | propeller in a hole | no |
| ring250 (`ring250_ccw_h102`) | 250.0 | 45 | sharp | 19.6 | CCW | 0.0828 | 176 | 1.01 | 3.13 | 0.500 | 0.504 | 0.99 | propeller in a hole | yes |
| ring250 (`ring250_cw_h102`) | 250.0 | 45 | sharp | 19.6 | CW | 0.0637 | 135 | 0.77 | 1.82 | 0.141 | 0.131 | 1.08 | propeller in a hole | no |
| duct (`duct_ccw_h102`) | 216.8 | 85 | r = 15 mm | 3.0 | CCW | 0.0987 | 209 | 1.20 | 2.63 | 0.355 | 0.453 | 0.78 | between duct and propeller | no |
| duct (`duct_cw_h102`) | 216.8 | 85 | r = 15 mm | 3.0 | CW | 0.0894 | 190 | 1.08 | 2.04 | 0.162 | 0.236 | 0.69 | between duct and propeller | yes |
| open (`open_ccw_h077`) | - | - | - | - | CCW | 0.0849 | 180 | 1.02 | 3.47 | 0.558 | 0.558 | 1.00 | - | yes |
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
| CCW | 1.0 | 2.57 | 0.0745 | 158 | 0.90 | no |
| CCW | 2.0 | 4.36 | 0.0687 | 146 | 0.83 | no |
| CW | 0.5 | 1.43 | 0.0787 | 167 | 0.94 | no |
| CW | 1.0 | 2.56 | 0.0744 | 158 | 0.89 | no |
| CW | 2.0 | 3.94 | 0.0652 | 138 | 0.78 | no |

Low / best / high per impeller, free delivery, 1250 rpm (error budget in results.json):

| case | rot. | air to | Q low | Q best | Q high (m3/s) | CFM low | CFM best | CFM high | band % | shaft W | rotor thrust N | twin unit CFM | 870 / twin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ring | CCW | -Z | 0.0741 | 0.0823 | 0.0905 | 157 | 174 | 192 | 10 | 2.77 | 0.426 | 349 | 2.49 |
| ring | CW | +Z | 0.0701 | 0.0803 | 0.0906 | 148 | 170 | 192 | 13 | 1.88 | 0.155 | 340 | 2.56 |
| ringR | CCW | -Z | 0.0803 | 0.0892 | 0.0982 | 170 | 189 | 208 | 10 | 3.14 | 0.492 | 378 | 2.30 |
| ringR | CW | +Z | 0.0671 | 0.0810 | 0.0950 | 142 | 172 | 201 | 17 | 1.83 | 0.130 | 343 | 2.53 |
| ring250 | CCW | -Z | 0.0745 | 0.0828 | 0.0911 | 158 | 175 | 193 | 10 | 3.13 | 0.500 | 351 | 2.48 |
| ring250 | CW | +Z | 0.0567 | 0.0637 | 0.0707 | 120 | 135 | 150 | 11 | 1.82 | 0.141 | 270 | 3.22 |
| duct | CCW | -Z | 0.0888 | 0.0987 | 0.1087 | 188 | 209 | 230 | 10 | 2.63 | 0.355 | 418 | 2.08 |
| duct | CW | +Z | 0.0805 | 0.0894 | 0.0984 | 171 | 190 | 209 | 10 | 2.04 | 0.162 | 379 | 2.30 |
| open | CCW | -Z | 0.0640 | 0.0849 | 0.1059 | 136 | 180 | 224 | 25 | 3.47 | 0.558 | 360 | 2.42 |
| open | CW | +Z | 0.0573 | 0.0682 | 0.0791 | 121 | 144 | 168 | 16 | 1.86 | 0.140 | 289 | 3.01 |

Product estimate per impeller (housing between the variants, with grilles; see `product_estimate_per_impeller_1250rpm` in results.json):

| rot. | air to | Q low | Q best | Q high (m3/s) | CFM low | CFM best | CFM high | twin unit CFM low / best / high | 870 / twin best |
|---|---|---|---|---|---|---|---|---|---|
| CCW | -Z | 0.0612 | 0.0771 | 0.0929 | 130 | 163 | 197 | 259 / 327 / 393 | 2.7 |
| CW | +Z | 0.0418 | 0.0703 | 0.0850 | 89 | 149 | 180 | 177 / 298 / 360 | 2.9 |
<!-- TABLES-END -->

"Q band %" = (max - min) / mean of Q over the last 200 iterations. "conv." = band under 2 % and drift under 1 %
between the two halves of that window. Residuals do not fall far in any run (initial residuals of U about 2e-2,
p about 4e-5 at the end): the judgement rests on the integral quantities.
A run that is not settled is tested for a limit cycle (autocorrelation of Q over the last 600 iterations, `scripts/post.py`);
if there is one, all means are taken over whole cycles and the band is the range within them (`limit_cycle` in `results.json`).

<!-- DETAILS-BEGIN -->
**Mesh sensitivity (sharp ring, 0.31 / 0.55 / 0.86 million cells).** CCW: Q = 0.0820 / 0.0831 / 0.0819 m3/s (spread 1.5 %), shaft power 2.80 / 2.78 / 2.72 W. CW: Q = 0.0830 / 0.0840 / 0.0740 m3/s (spread 12.5 %), shaft power 1.93 / 1.92 / 1.77 W. The CCW result does not depend on the mesh. The CW result does: the coarse and the medium mesh converge to a steady solution in which the discharge turns outward and runs along the wall; the fine mesh gives a different, oscillating state with 12 % less flow (see the momentum diagnosis). The CW best estimate is the mean of the three meshes and the spread is in its band.

**Convergence.** 11 of 16 runs are settled (band of Q over the averaging window under 2 %, drift under 1 %). Not settled: `open_cw_h077` (500 iterations): band 10.5 %, drift -2.3 %, no regular cycle; `ringR_cw_h102` (350 iterations): band 28.1 %, drift -0.7 %, no regular cycle; `ring_ccw_h077_bp10` (250 iterations): band 9.1 %, drift +0.7 %, no regular cycle; `ring_ccw_h077_bp5` (500 iterations): band 28.8 %, drift +15.1 %, no regular cycle; `ring_cw_h060` (1000 iterations): band 10.4 %, drift +0.3 %, limit cycle of about 118 iterations, mean over 5 whole cycles. The CCW points at 5 and 10 Pa lie in the stalled part of the fan curve, where a steady frozen-rotor solution does not exist: at 5 Pa the flow wanders between 0.058 and 0.077 m3/s, and at 10 Pa it fell from 0.066 to 0.041 m3/s during the 250 iterations (the value given is the mean of the last 50). They are indications only and were not continued, because the CPU time went into the housing variants. 

**Momentum diagnosis** (forces of the bodies on the air in the flow direction; full table above, everything in `results.json`).

- `ring_ccw_h077`: rotor +0.429 N (blades +0.463, hub -0.034), ring +0.010 N, wall +0.004 N, total +0.442 N; exit plane: J = 0.664 N, I = 0.429 N, forward flow 0.1030 m3/s, D = 160 mm; 0.1 m: I = 0.426 N, D = 206 mm, forward flow 0.1209 m3/s; 0.3 m: I = 0.419 N, D = 343 mm. axial jet
- `ring_cw_h077`: rotor +0.153 N (blades +0.147, hub +0.007), ring -0.043 N, wall -0.118 N, total -0.007 N; exit plane: J = 0.353 N, I = -0.025 N, forward flow 0.0861 m3/s, D = 179 mm; 0.1 m: I = -0.004 N, D = 136 mm, forward flow 0.0045 m3/s; 0.3 m: I = 0.002 N, D = n/a mm. radial jet along the wall (no axial jet 0.1 m downstream)
- `ring_ccw_h102`: rotor +0.430 N (blades +0.464, hub -0.034), ring +0.010 N, wall +0.006 N, total +0.445 N; exit plane: J = 0.661 N, I = 0.422 N, forward flow 0.1033 m3/s, D = 161 mm; 0.1 m: I = 0.417 N, D = 199 mm, forward flow 0.1149 m3/s; 0.3 m: I = 0.400 N, D = 336 mm. axial jet
- `ring_cw_h102`: rotor +0.156 N (blades +0.149, hub +0.007), ring -0.032 N, wall -0.125 N, total -0.001 N; exit plane: J = 0.344 N, I = -0.015 N, forward flow 0.0843 m3/s, D = 178 mm; 0.1 m: I = -0.017 N, D = 209 mm, forward flow 0.0162 m3/s; 0.3 m: I = 0.003 N, D = n/a mm. radial jet along the wall (no axial jet 0.1 m downstream)
- `ring_ccw_h060`: rotor +0.420 N (blades +0.452, hub -0.031), ring +0.009 N, wall +0.004 N, total +0.433 N; exit plane: J = 0.663 N, I = 0.424 N, forward flow 0.1020 m3/s, D = 159 mm; 0.1 m: I = 0.410 N, D = 213 mm, forward flow 0.1211 m3/s; 0.3 m: I = 0.419 N, D = 349 mm. axial jet
- `ring_cw_h060`: rotor +0.157 N (blades +0.160, hub +0.001), ring +0.006 N, wall -0.014 N, total +0.149 N; exit plane: J = 0.324 N, I = 0.179 N, forward flow 0.0780 m3/s, D = 170 mm; 0.1 m: I = 0.152 N, D = 349 mm, forward flow 0.1434 m3/s; 0.3 m: I = 0.130 N, D = 642 mm. axial jet
- `open_ccw_h077`: rotor +0.558 N (blades +0.600, hub -0.043), ring n/a N, wall n/a N, total +0.558 N; exit plane: J = 0.693 N, I = 0.540 N, forward flow 0.1080 m3/s, D = 161 mm; 0.1 m: I = 0.533 N, D = 196 mm, forward flow 0.1293 m3/s; 0.3 m: I = 0.526 N, D = 282 mm. axial jet
- `open_cw_h077`: rotor +0.140 N (blades +0.157, hub -0.021), ring n/a N, wall n/a N, total +0.140 N; exit plane: J = 0.361 N, I = 0.119 N, forward flow 0.0872 m3/s, D = 181 mm; 0.1 m: I = 0.115 N, D = 262 mm, forward flow 0.1025 m3/s; 0.3 m: I = 0.119 N, D = 405 mm. axial jet
- `ringR_ccw_h102`: rotor +0.492 N (blades +0.529, hub -0.037), ring +0.022 N, wall +0.019 N, total +0.533 N; exit plane: J = 0.696 N, I = 0.509 N, forward flow 0.1085 m3/s, D = 163 mm; 0.1 m: I = 0.506 N, D = 184 mm, forward flow 0.1181 m3/s; 0.3 m: I = 0.480 N, D = 274 mm. axial jet
- `ringR_cw_h102`: rotor +0.130 N (blades +0.134, hub -0.004), ring +0.021 N, wall -0.003 N, total +0.147 N; exit plane: J = 0.363 N, I = 0.151 N, forward flow 0.0870 m3/s, D = 179 mm; 0.1 m: I = 0.107 N, D = 439 mm, forward flow 0.1631 m3/s; 0.3 m: I = 0.085 N, D = 701 mm. axial jet
- `ring_ccw_h102_lam`: rotor +0.444 N (blades +0.478, hub -0.034), ring +0.011 N, wall +0.010 N, total +0.465 N; exit plane: J = 0.662 N, I = 0.440 N, forward flow 0.1036 m3/s, D = 161 mm; 0.1 m: I = 0.432 N, D = 195 mm, forward flow 0.1140 m3/s; 0.3 m: I = 0.396 N, D = 320 mm. axial jet

Sharp ring, CCW: an open propeller in a hole. The rotor carries 97 % of the axial force on the air, ring and wall the rest. At the exit plane the jet fills 49 % of the opening area (a free propeller slipstream contracts to 50 % of the disc); the jet carries 0.103 m3/s forward, and 0.020 m3/s of that are drawn back into the opening along the bore wall, outside the blade tips. The axial impulse is conserved downstream (0.43 / 0.43 / 0.42 N at 1 mm / 0.1 m / 0.3 m against 0.44 N of total force), which closes the balance within 5 %. Q = 1.05 x the propeller limit sqrt(F_rotor A_disc / (2 rho)) = 0.079 m3/s and 0.68 x the duct limit sqrt(F_total A_ring / rho) = 0.123 m3/s. The short sharp ring with its 8.9 mm gap carries no load: it is a hole, not a duct.

Sharp ring, CW, coarse and medium mesh: the discharge clings to the wall, the net axial force on the air is zero, no jet is left 0.1 m downstream. Sharp ring, CW, fine mesh and rounded ring, CW: a detached, unsteady swirling jet (see the lines above for the forces). Rounded ring, CCW: still a propeller in a hole (rotor 92 % of the force, jet on 51 % of the opening area). Open rotor: the propeller limit sqrt(T A_disc / (2 rho)) is 0.090 m3/s for CCW, between the disc flows ahead of and behind the rotor. No variant that was run behaves as a duct (jet at the opening area, rotor carrying half of the force).

**Why the CW rotor thrust is only a third of the CCW one at the same flow.** Thrust follows the axial momentum the rotor has to give the air, not the volume flow. CCW: the blades work with their camber (zero-lift flow bound 0.203 m3/s), the air leaves as a fast annular jet between r = 45 and 93 mm (peak 6.2 m/s, momentum flux 0.66 N at the exit plane) and keeps going straight; its axial impulse of 0.43 N comes from the rotor alone. CW: the blades work against their camber (bound 0.120 m3/s); the same volume leaves slower through a wider annulus (r = 53 ... 100 mm, peak 4.3 m/s, momentum flux 0.35 N, hardly any backflow along the bore), and on the coarse and medium mesh this swirling discharge does not form an axial jet at all: it turns outward and runs along the downstream face of the wall. 0.1 m downstream the forward flow is 0.005 m3/s and the air on the axis moves back toward the fan. The low pressure under that wall jet pulls on ring and wall with 0.16 N against the flow, which cancels the 0.15 N of the rotor: the net axial force on the air is -0.007 N. The rotor only holds the pressure difference between its two faces (about 5 Pa on the bladed annulus instead of 14 Pa for CCW), and the shaft power is a third lower as well. 

**Housing variants** (coarse mesh settings, free delivery).

- ringR CCW (`ringR_ccw_h102`): Q = 0.0892 m3/s = 189 CFM, x 1.09 of the sharp ring on the same mesh; shaft 3.14 W; rotor thrust 0.492 N of 0.5326 N total; propeller in a hole; settled
- ringR CW (`ringR_cw_h102`): Q = 0.0810 m3/s = 172 CFM, x 0.98 of the sharp ring on the same mesh; shaft 1.83 W; rotor thrust 0.130 N of 0.1471 N total; propeller in a hole; NOT settled (band 28.1 %)

Rounded lips, CCW: the flow rises by 9 % (0.0892 against 0.0820 m3/s on the same mesh size), the shaft power by 12 % and the rotor thrust by 14 %. The rotor still carries 92 % of the axial force on the air (lips and wall 8 %) and the jet still fills only half of the opening (D = 163 mm at the exit plane): rounding removes the separation at the sharp inlet edge and lets the blade tips work harder, but with a tip gap of 8.9 mm the bore still does not act as a duct. The sharp edge costs about a tenth of the flow; it is not what holds the flow at 40 % of the published figure. Rounded lips, CW: 0.081 m3/s (x 0.98), NOT settled after 350 iterations: Q wanders between 0.067 and 0.089 m3/s without a regular cycle. The discharge is a wide, detached swirling jet here (forward flow 0.16 m3/s 0.1 m downstream, net axial force on the air +0.15 N, of which the rotor gives 0.13 N), not the wall-attached state of the sharp ring on the coarse and medium mesh. Together with the fine-mesh run of the sharp ring this shows that the two CW states lie close together and that small changes (mesh, lip shape) decide between them; within that scatter the lips do not change the CW flow.

**Closure check.**

- `ring_ccw_h102_lam` (laminar, 150 iterations from `ring_ccw_h102`): Q = 0.0832 m3/s (+1.4 %), shaft power 2.81 W (+0.4 %), rotor thrust 0.444 N (+3.2 %); band of Q 0.2 %, drift +0.0 %

The laminar restart settles within 150 iterations (band 0.2 %) and changes Q by +1.4 %, the shaft power by +0.4 % and the rotor thrust by +3 %; the flow pattern stays that of a propeller in a hole. On this mesh a 'laminar' run is not a resolved laminar flow (the mesh and the upwind-biased scheme supply dissipation), so this measures the sensitivity to the turbulence model, not the truth at Re = 2e4 ... 5e4. The k-epsilon restart and the CW restart were not run.

**Fan curve and grille effect** (sharp ring, medium mesh; back pressure = total pressure of the downstream plenum).

- CCW: 0.0 Pa: 0.0831 m3/s, 2.78 W; 2.5 Pa: 0.0748 m3/s, 2.81 W; 5.0 Pa: 0.0666 m3/s, 2.68 W (not settled); 10.0 Pa: 0.0406 m3/s, 2.85 W (not settled)
- CW: 0.0 Pa: 0.0840 m3/s, 1.92 W; 2.5 Pa: 0.0748 m3/s, 2.02 W; 5.0 Pa: 0.0581 m3/s, 2.31 W

System curve dp = K rho/2 (Q/A)^2 with A = 0.0360 m2 (opening minus hub):

- CCW: K = 0.5: 0.0784 m3/s = 166 CFM at 1.4 Pa (94 % of free delivery); K = 1.0: 0.0745 m3/s = 158 CFM at 2.6 Pa (90 % of free delivery); K = 2.0: 0.0687 m3/s = 146 CFM at 4.4 Pa (83 % of free delivery)
- CW: K = 0.5: 0.0787 m3/s = 167 CFM at 1.4 Pa (94 % of free delivery); K = 1.0: 0.0744 m3/s = 158 CFM at 2.6 Pa (89 % of free delivery); K = 2.0: 0.0652 m3/s = 138 CFM at 3.9 Pa (78 % of free delivery)

Near free delivery both curves fall by about 0.0035 m3/s per Pa (10 % of the flow for 2.5 Pa): the fan is weak against pressure, as expected of a propeller in a hole. CCW is stalled and unsteady from about 5 Pa on; CW stays steady up to 5 Pa but loses flow faster (0.058 m3/s at 5 Pa). The lumped K does not describe what a grille 20-40 mm from the blades does to the swirl, nor the blockage by the solid 72 mm centre cap, which covers the hub and costs little.

**Bare rotor** (`open_ccw_h077`, medium mesh settings without the wall, 543 k cells): thrust 0.56 N and shaft power 3.5 W, both larger than in the sharp ring (0.43 N, 2.8 W). In free air the blade tips draw air in radially, which the wall prevents; the sharp ring makes the rotor work less, not more. For the same reason the flow of the open rotor has no single value: 0.066 m3/s cross the tip-radius disc 4 mm ahead of the rotor and 0.104 m3/s the disc 5 mm behind it. The tabulated 0.085 m3/s is their mean and half the difference (22 %) is in the band. Momentum theory for a free propeller with this thrust gives sqrt(T A_disc / (2 rho)) = 0.090 m3/s. CW (`open_cw_h077`): 0.068 m3/s through the disc (0.060 ahead, 0.076 behind), thrust 0.14 N, 1.9 W; the run is not settled after 500 iterations (the disc flow wanders between 0.065 and 0.072 m3/s, the thrust between 0.12 and 0.17 N) and was not continued. Against its camber the bare rotor moves a fifth less air than with it, at a quarter of the thrust.

**Not done (CPU time).** For most of the session three job queues shared the four cores (the lead's queue4, the reviewer's two medium-mesh runs, this one), and a serial job of another agent slowed the solver for some minutes. Dropped from the list: the `duct` variant (both directions), the `ring250` variant (both directions), the k-epsilon restart, the laminar restart for CW, and the continuation of the points that are not settled (`ring_ccw_h077_bp5`, `ring_ccw_h077_bp10`, `ring_cw_h060`, `open_cw_h077`). The cases are prepared: `touch RUN_TAIL5; scripts/queue5b.sh` runs the variants and restarts (about 20 minutes on four free cores); the pipeline (`collect.py`, `finalize.py`, `readme_judgements.py`, `readme_notes.py`, `readme_fill.py`) then updates every table, and the hand-written conclusions in `scripts/readme_hand.py` have to be revisited. Changed against the plan: the housing variant and the closure check ran on the coarse mesh settings (h0 = 102.4 mm), not the medium ones; `plot_data/` therefore holds the coarse-mesh fields for them.
<!-- DETAILS-END -->

## What limits the accuracy

<!-- CAVEATS-BEGIN -->
1. **Housing (the largest unknown).** The real bore around the impeller, its lips, the motor on the -Z side, the three-armed mount, the 72 mm centre cap and both grilles are not modelled. The housing variants show how far the bore alone moves the flow; the grilles enter only as a lumped loss on the fan curve of the sharp ring. A grille close to the blades also changes the swirl and, for CW, may decide whether the discharge clings to the wall.
2. **Geometry.** The impeller is reverse-engineered from photos. Camber +-1 mm and scale +-2 % are worth about +-8 % of Q (geometry audit); this is the largest term of the error budget of every case.
3. **Steady frozen-rotor RANS.** The housing is axisymmetric, so no rotor-stator interaction is lost, but the stalled back-pressure points and the CW flow are unsteady: the steady solver returns one branch (coarse and medium mesh) or a limit cycle (fine mesh). The MRF zone ends 3.6 mm / 5 mm from the blade edges (the reviewer tests a longer zone); 5 % is assumed for this in the budget, it is not computed here.
4. **Low Reynolds number.** The chord Reynolds number is 2e4 ... 5e4. k-omega SST runs fully turbulent with wall functions on a mesh without prism layers (y+ on the blades 7-11 on average, up to 45). Laminar separation and transition are not modelled; the closure check gives the size of the effect, not the right answer.
5. **Convergence.** Residuals stall (U about 2e-2, p about 4e-5); the judgement rests on Q, force and torque. The variant and closure runs are single runs of 200-400 iterations on the coarse mesh.
6. **Domain.** A 1.3 m box with total-pressure boundaries 0.65 m from the fan cuts the far field of the jet. The mass balance closes within 0.3 % in every run.
7. **Speed.** 1250 rpm is taken from sibling models. Q scales with rpm, pressures and thrust with rpm^2, shaft power with rpm^3.
8. **Shaft power** is aerodynamic only (2-3 W per impeller). It cannot be compared with the 65 W nameplate input of two small induction motors.
<!-- CAVEATS-END -->

## Files

| Path | Content |
|---|---|
| `results.json` | Every number: runs, meshes, mesh sensitivity, fan-curve points and slopes, housing variants, closure check, momentum diagnosis, grille effect, low / best / high with the error budget |
| `results_raw.json`, `results_tables.md` | Machine-collected summaries and the tables above |
| `histories/<run>_history.csv` | Per iteration: Q on both plenum boundaries, Q on the two ring planes (every 5th), force and moment on the rotor, shaft power |
| `histories/<run>_residuals.csv` | Initial residuals per iteration |
| `plot_data/<run>_planeY0.csv`, `_planeX0.csv` | U, p, k, nut on the planes y = 0.2 mm (passes between the blades) and x = 0.2 mm (cuts two blades). x0 only where noted below |
| `plot_data/<run>_exitplane_{minus,plus}.csv` | The same on planes 1 mm outside the two ends of the ring (z = -41.1 mm and z = +6.1 mm) |
| `plot_data/<run>_exit_profile_{minus,plus}.csv` | Azimuthal mean / min / max of the axial velocity versus radius on those planes, mean radial and tangential velocity, pressure, cumulative flow |
| `plot_data/<run>_exit_line_*.csv`, `_axis.csv` | Line samples across the ring ends and along the axis |
| `plot_data/fan_curve.csv` | Sharp ring, mesh_h077: direction, back pressure, Q, shaft power, rotor thrust, settled yes / no |
| `plot_data/housing_variants.csv` | Variant, direction, Q, shaft power, rotor thrust, total axial force on the air ("total thrust"), dimensions, mesh |
| `runs/<run>/diagnosis.json` | Momentum diagnosis of a free-delivery run (also in `results.json`, key `momentum_diagnosis`) |
| `PROGRESS.md`, `queue*.log` | Log of the work and of the job queues |
| `runs/<run>/` | Case directory: `system/`, `constant/`, `0.orig/`, logs, `postProcessing/` (raw function-object output, VTK planes), `history.csv`, `summary.json`, and the last time step in `processor*/` |
| `mesh_*/` | Mesh cases: dictionaries, logs, the decomposed mesh in `processor*/constant/polyMesh` |
| `geometry/` | STL surfaces in metres made by `scripts/make_geometry.py` |
| `scripts/` | `variants.py` (housing variants), `make_geometry.py`, `make_case.py`, `post.py`, `sample_post.py`, `diag.py`, `collect.py`, `finalize.py`, the job queues that were used (`queue*.sh`), `sha1shim.c` |

Run names: `<case>_<direction>_<mesh>[_bp<Pa>][_lam|_ke]`. `ring_ccw_h077_bp2p5` = ring, CCW, mesh `mesh_h077`, 2.5 Pa back pressure;
`duct_ccw_h102` = housing variant "duct" on `mesh_duct_h102`; `_lam` / `_ke` = laminar / k-epsilon restart.
The runs link to the decomposed mesh (`runs/<run>/processor*/constant` are symbolic links into `mesh_*/`).

## How to rerun

Everything, from `deliverables/fan.stl` (about 2 h on 4 cores):

```bash
analysis/cfd/run_all.sh
```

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

## Two things this OpenFOAM build needs

1. **Function objects abort** with `FOAM FATAL IO ERROR: error in IOstream "sha1"` as soon as `controlDict` has a
   `functions` entry (also in `postProcess`). `scripts/sha1shim.c` replaces `Foam::dictionary::digest()` by a constant
   through `LD_PRELOAD`; `Allrun` sets it. The digest is only used to notice edited function-object dictionaries at
   run time.
2. **A run does not write its last step** unless it is a write time. `Allrun` therefore sets the write interval of the
   60 start-up iterations to 60.
