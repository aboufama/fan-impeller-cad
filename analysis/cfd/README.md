# CFD of the fan impeller (OpenFOAM v1912) — `analysis/cfd/`

Steady RANS of ONE impeller (`deliverables/fan.stl`) at 1250 rpm. All flows are per impeller.
Numbers: `results.json`. Convergence histories: `histories/*.csv`. Sampled fields for plotting: `plot_data/*.csv`.

## Result

@@RESULT@@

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
| Housing variants | `scripts/variants.py`. "ringR": the 228.6 mm opening, 45 mm long, both lips rounded with r = 15 mm. "ring250": sharp-edged 250 mm opening, 45 mm long (tip gap 19.6 mm). "duct": 216.8 mm bore (tip gap 3 mm), 85 mm long (z = +25 ... -60 mm), both lips rounded with r = 15 mm; here the MRF cylinder (r = 110 mm) reaches the bore, which is declared a non-rotating patch. All three on the COARSE mesh settings (see "Meshes") |
| Closure check | Restart of the converged k-omega SST field of `ring_ccw_h077` with `simulationType laminar` (`_lam`) and with standard k-epsilon and wall functions (`_ke`, epsilon = 0.09 k omega as start), 200 iterations each, if the run is in the table below |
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
| `ring_ccw_h060` | ring | h060 (863 k) | CCW | 0.0 | 0.0819 | 174 | -Z | 2.72 | +0.420 | 500 | 1.72 | yes |
| `ring_ccw_h077` | ring | h077 (546 k) | CCW | 0.0 | 0.0831 | 176 | -Z | 2.78 | +0.429 | 500 | 0.45 | yes |
| `ring_ccw_h077_bp10` | ring | h077 (546 k) | CCW | 10.0 | 0.0406 | 86 | -Z | 2.85 | +0.611 | 250 | 9.05 | no |
| `ring_ccw_h077_bp2p5` | ring | h077 (546 k) | CCW | 2.5 | 0.0748 | 158 | -Z | 2.81 | +0.465 | 250 | 1.46 | yes |
| `ring_ccw_h077_bp5` | ring | h077 (546 k) | CCW | 5.0 | 0.0666 | 141 | -Z | 2.68 | +0.458 | 500 | 28.83 | no |
| `ring_ccw_h102` | ring | h102 (314 k) | CCW | 0.0 | 0.0820 | 174 | -Z | 2.80 | +0.430 | 500 | 0.14 | yes |
| `ring_cw_h060` | ring | h060 (863 k) | CW | 0.0 | 0.0740 | 157 | +Z | 1.77 | -0.157 | 1000 | 10.43 | no |
| `ring_cw_h077` | ring | h077 (546 k) | CW | 0.0 | 0.0840 | 178 | +Z | 1.92 | -0.153 | 800 | 0.05 | yes |
| `ring_cw_h077_bp2p5` | ring | h077 (546 k) | CW | 2.5 | 0.0748 | 159 | +Z | 2.02 | -0.208 | 250 | 0.86 | yes |
| `ring_cw_h077_bp5` | ring | h077 (546 k) | CW | 5.0 | 0.0581 | 123 | +Z | 2.31 | -0.304 | 250 | 1.11 | yes |
| `ring_cw_h102` | ring | h102 (314 k) | CW | 0.0 | 0.0830 | 176 | +Z | 1.93 | -0.156 | 500 | 1.69 | yes |

| mesh | background cell mm | cells | blade-surface cell mm | tip-gap cell mm | max non-orth. deg | max skewness | max aspect | checkMesh |
|---|---|---|---|---|---|---|---|---|
| `mesh_h060` | 60.0 | 863303 | 0.47 | 1.88 | 65.0 | 2.99 | 5.1 | Mesh OK |
| `mesh_h077` | 76.8 | 545716 | 0.60 | 2.40 | 65.0 | 2.59 | 5.0 | Mesh OK |
| `mesh_h102` | 102.4 | 313647 | 0.80 | 3.20 | 65.0 | 2.39 | 5.6 | Mesh OK |

Housing variants, free delivery, k-omega SST ("Q / ring" = relative to the sharp 9 in ring on the same mesh size):

| variant | opening mm | length mm | lips | tip gap mm | rot. | Q m3/s | CFM | Q / ring | shaft W | rotor thrust N | total thrust N | rotor share | behaves as | settled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ring (`ring_ccw_h077`) | 228.6 | 45 | sharp | 8.9 | CCW | 0.0831 | 176 | 1.00 | 2.78 | 0.429 | 0.443 | 0.97 | propeller in a hole | yes |
| ring (`ring_cw_h077`) | 228.6 | 45 | sharp | 8.9 | CW | 0.0840 | 178 | 1.00 | 1.92 | 0.153 | -0.007 | -21.50 | radial discharge (duct by the force split) | yes |

Momentum diagnosis (forces of the bodies ON THE AIR in the flow direction; J = momentum flux, I = J + pressure integral over r < 0.5 m; D = diameter of the top-hat jet with the same flow and momentum flux):

| run | Q m3/s | U mean in opening m/s | F rotor N (p / visc.) | F ring N | F wall N | F total N | rotor share | J 0.1 m N | I 0.1 m N | I 0.3 m N | D 0.1 m mm | D 0.3 m mm | Q duct limit | Q propeller limit | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `ring_ccw_h077` | 0.0831 | 2.02 | 0.429 (0.434 / -0.005) | 0.010 | 0.004 | 0.442 | 0.97 | 0.526 | 0.426 | 0.419 | 206 | 343 | 0.1230 | 0.0790 | propeller in a hole |
| `ring_cw_h077` | 0.0840 | 2.05 | 0.153 (0.159 / -0.006) | -0.043 | -0.118 | -0.007 | -21.50 | 0.033 | -0.004 | 0.002 | 136 | - | 0.0000 | 0.0472 | radial discharge (duct by the force split) |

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
| ring | CCW | -Z | 0.0735 | 0.0823 | 0.0912 | 156 | 174 | 193 | 11 | 2.77 | 0.426 | 349 | 2.49 |
| ring | CW | +Z | 0.0696 | 0.0803 | 0.0911 | 147 | 170 | 193 | 13 | 1.88 | 0.155 | 340 | 2.56 |
<!-- TABLES-END -->

"Q band %" = (max - min) / mean of Q over the last 200 iterations. "conv." = band under 2 % and drift under 1 %
between the two halves of that window. Residuals do not fall far in any run (initial residuals of U about 2e-2,
p about 4e-5 at the end): the judgement rests on the integral quantities.
A run that is not settled is tested for a limit cycle (autocorrelation of Q over the last 600 iterations, `scripts/post.py`);
if there is one, all means are taken over whole cycles and the band is the range within them (`limit_cycle` in `results.json`).

@@DETAILS@@

## What limits the accuracy

@@CAVEATS@@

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
