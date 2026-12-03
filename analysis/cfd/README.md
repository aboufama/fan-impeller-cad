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

## Meshes

blockMesh (uniform cubes, two blocks that meet inside the wall) + snappyHexMesh, 7 refinement levels, no layers.
The three meshes differ only in the background cell size, so the refinement is uniform (ratio 1.33 and 1.28).
Blade surfaces are at level 7 everywhere (the blade is so thin that the curvature criterion always fires),
the tip gap and the lips of the opening at level 5, the rest of the rotor zone at level 4-6.

## Results

<!-- TABLES-BEGIN -->
<!-- TABLES-END -->

"Q band %" = (max - min) / mean of Q over the last 200 iterations. "conv." = band under 2 % and drift under 1 %
between the two halves of that window. Residuals do not fall far in any run (initial residuals of U about 2e-2,
p about 4e-5 at the end): the judgement rests on the integral quantities.

@@DETAILS@@

## What limits the accuracy

@@CAVEATS@@

## Files

| Path | Content |
|---|---|
| `results.json` | Every number: runs, meshes, mesh sensitivity, fan-curve points and slopes, low / best / high |
| `results_raw.json`, `results_tables.md` | Machine-collected summaries and the tables above |
| `histories/<run>_history.csv` | Per iteration: Q on both plenum boundaries, Q on the two ring planes (every 5th), force and moment on the rotor, shaft power |
| `histories/<run>_residuals.csv` | Initial residuals per iteration |
| `plot_data/<run>_planeY0.csv`, `_planeX0.csv` | U, p, k, nut on the planes y = 0.2 mm (passes between the blades) and x = 0.2 mm (cuts two blades). x0 only where noted below |
| `plot_data/<run>_exitplane_{minus,plus}.csv` | The same on planes 1 mm outside the two ends of the ring (z = -41.1 mm and z = +6.1 mm) |
| `plot_data/<run>_exit_profile_{minus,plus}.csv` | Azimuthal mean / min / max of the axial velocity versus radius on those planes, mean radial and tangential velocity, pressure, cumulative flow |
| `plot_data/<run>_exit_line_*.csv`, `_axis.csv` | Line samples across the ring ends and along the axis |
| `runs/<run>/` | Case directory: `system/`, `constant/`, `0.orig/`, logs, `postProcessing/` (raw function-object output, VTK planes), `history.csv`, `summary.json`, and the last time step in `processor*/` |
| `mesh_*/` | Mesh cases: dictionaries, logs, the decomposed mesh in `processor*/constant/polyMesh` |
| `geometry/` | STL surfaces in metres made by `scripts/make_geometry.py` |
| `scripts/` | `make_geometry.py`, `make_case.py`, `post.py`, `sample_post.py`, `collect.py`, `finalize.py`, the job queues that were used, `sha1shim.c` |

Run names: `<case>_<direction>_<mesh>[_bp<Pa>]`. `ring_ccw_h077_bp2p5` = ring, CCW, mesh `mesh_h077`, 2.5 Pa back pressure.
The runs link to the decomposed mesh (`runs/<run>/processor*/constant` are symbolic links into `mesh_*/`).

## How to rerun

Everything, from `deliverables/fan.stl` (about 1.5 h on 4 cores):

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
- Run the jobs one after the other. Two 4-rank jobs at once on 4 cores are several times slower.

## Two things this OpenFOAM build needs

1. **Function objects abort** with `FOAM FATAL IO ERROR: error in IOstream "sha1"` as soon as `controlDict` has a
   `functions` entry (also in `postProcess`). `scripts/sha1shim.c` replaces `Foam::dictionary::digest()` by a constant
   through `LD_PRELOAD`; `Allrun` sets it. The digest is only used to notice edited function-object dictionaries at
   run time.
2. **A run does not write its last step** unless it is a write time. `Allrun` therefore sets the write interval of the
   60 start-up iterations to 60.
