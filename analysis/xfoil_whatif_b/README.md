# What if the blade pitch or the speed is wrong? (build B polars)

**Asked.** The seller states 435 CFM per impeller; build B's XFOIL strip estimate gives 185 to 245 CFM at 1250 rpm. How much more blade pitch, or speed, would the same blade sections need for 435 CFM? A what-if only; the study is unchanged. `python3 whatif.py` rebuilds everything from `analysis/xfoil_b` without running XFOIL. Numbers: `whatif.json`; tables in 2-degree steps: `pitch_table.md`.

**Words.** *Pitch*: angle of the blade chord above the plane of rotation. *D*: degrees added to it; the sections and their lift and drag curves (polars) stay. *Angle of attack*: pitch + D minus the angle of the oncoming air; above about 8 deg these sections are stalled (no more lift, more drag). *Zero-thrust flow*: evenly spread flow at which the blades stop pushing. *Balanced flow*: each ring of the blade pushes as hard as its air needs (k_p x density x axial speed squared). *k_p*: an assumption about the housing, not a result.

**Check.** At D = 0 and 1250 rpm the rewritten solver returns the build's stored numbers (315.6 CFM zero-thrust; 245.5 / 214.9 / 185.2 CFM balanced) to 0.0000 % (14 numbers compared, limit 0.5 %).

## What gives a balanced flow of 435 CFM

| housing assumption | A: same extra pitch on the whole blade | B: extra pitch on the outer blade only | C: more speed, pitch as built |
|---|---|---|---|
| duct-like (k_p = 0.50) | **D = 22.1 deg**; 0.90 N, 10.0 W | **not reached**; 374 CFM at 40 deg, peak 379 CFM at 48 deg | **2173 rpm**; 0.90 N, 11.3 W |
| propeller in a hole (k_p = 1.18) | **not reached**; peak 276 CFM at 16 deg | **not reached**; peak 281 CFM at 28 deg | **2507 rpm**; 2.13 N, 24.4 W |
| free rotor (k_p = 2.0) | **not reached**; peak 207 CFM at 10 deg | **not reached**; peak 221 CFM at 20 deg | **2918 rpm**; 3.66 N, 44.0 W |

B: no change inside r = 75 mm, then a straight-line rise to D at the tip. N: blade thrust. W: shaft power; each motor draws 32.5 W of electricity, so the three speeds need 35 / 75 / 135 % of it at the shaft and the last is impossible.

## Flow against pitch offset at 1250 rpm

| D deg | A: zero-thrust CFM | A, k_p 0.50: CFM / N / W | A, k_p 1.18: CFM / N / W | A, k_p 2.0: CFM / N / W | B: zero-thrust CFM | B: CFM at k_p 0.50 / 1.18 / 2.0 |
|---|---|---|---|---|---|---|
| 0 | 316 | 245 / 0.29 / 2.1 | 215 / 0.52 / 3.0 | 185 / 0.66 / 3.4 | 316 | 245 / 215 / 185 |
| 4 | 374 | 285 / 0.38 / 2.9 | 242 / 0.65 / 4.0 | 199 / 0.77 / 4.3 | 325 | 261 / 226 / 196 |
| 8 | 438 | 323 / 0.48 / 3.9 | 261 / 0.77 / 5.2 | 206 / 0.81 / 4.9 | 343 | 274 / 238 / 206 |
| 12 | 507 | 360 / 0.60 / 5.2 | 274 / 0.84 / 6.3 | 206 / 0.81 / 5.4 | 363 | 287 / 250 / 215 |
| 16 | 584 | 395 / 0.73 / 6.9 | 276 / 0.86 / 6.9 | 199 / 0.76 / 5.6 | 386 | 298 / 262 / 220 |
| 20 | 672 | 423 / 0.84 / 8.8 | 269 / 0.82 / 7.2 | 183 / 0.65 / 5.7 | 417 | 312 / 272 / 221 |
| 24 | 773 | 442 / 0.93 / 10.8 | 249 / 0.71 / 7.2 | 172 / 0.57 / 5.9 | 451 | 327 / 277 / 215 |
| 28 | 892 | 442 / 0.94 / 11.9 | 230 / 0.60 / 7.2 | 163 / 0.51 / 6.1 | 484 | 341 / 281 / 211 |
| 32 | 1037 | 421 / 0.87 / 12.1 | 217 / 0.53 / 7.5 | 150 / 0.43 / 6.3 | 513 | 353 / 278 / 209 |
| 36 | 1223 | 370 / 0.67 / 10.9 | 199 / 0.45 / 7.6 | 139 / 0.38 / 6.4 | 537 | 364 / 275 / 207 |
| 40 | 1471 | 333 / 0.54 / 10.5 | 182 / 0.38 / 7.8 | 127 / 0.32 / 6.4 | 542 | 374 / 273 / 201 |

## How far to trust it

| point | flow CFM | angle of attack, lowest to highest, deg | at r = 42 / 75 / 104 mm, deg | blade span above 8 deg, % | thrust resting on converged XFOIL / interpolated gaps / plate model, % |
|---|---|---|---|---|---|
| A, k_p 0.5, D = 22.1 deg | 435 | 1.4 to 21.0 | 17 / 3 / 4 | 36 | 52 / 48 / 0 |
| A, k_p 1.18, peak at D = 16 deg | 276 | 2.5 to 22.9 | 21 / 12 / 4 | 69 | 86 / 12 / 2 |
| A, k_p 2, peak at D = 10 deg | 207 | 2.3 to 22.7 | 21 / 13 / 3 | 72 | 88 / 10 / 2 |
| B, k_p 0.5, D = 40 deg at the tip | 374 | 0.4 to 30.7 | 3 / 1 / 16 | 7 | 40 / 59 / 1 |
| C, k_p 0.5, 2173 rpm | 435 | -2.5 to 3.8 | 4 / 1 / -1 | 0 | 66 / 34 / 0 |
| C, k_p 1.18, 2507 rpm | 435 | -1.8 to 10.6 | 9 / 1 / -1 | 8 | 53 / 47 / 0 |
| C, k_p 2, 2918 rpm | 435 | -1.0 to 14.5 | 14 / 3 / -1 | 25 | 55 / 45 / 0 |

Gaps: XFOIL did not converge there; the value is interpolated between converged neighbours. Plate model: a separated flat plate, used above the 20 deg end of the XFOIL sweep.

- **A with k_p 0.50 is only just reached.** Flow passes 435 CFM at 22.1 deg, peaks at 445 CFM at 26 deg and is below 435 CFM again from 30 deg. Pitch would be 57 deg at the hub, 50 deg at mid-span, 26 deg near the tip; 36 % of the span, mostly the hub end, is stalled. Of the build's 15 variants (polar treatment, tip loss, choice of root) 13 reach 435 CFM (20.9 to 23.9 deg); 2 do not (lowest peak 412 CFM).
- **Why pitch fails elsewhere.** 435 CFM needs 0.85 / 2.0 / 3.4 N of blade thrust for k_p 0.50 / 1.18 / 2.0. At 1250 rpm these sections give at most 0.95 N in a balanced state, at any offset up to 40 deg: more pitch first helps, then stalls the blade. Up to 40 deg the best variant peaks at 294 / 219 CFM (A, k_p 1.18 / 2.0) and 393 / 315 / 242 CFM (B). Past 40 deg (B was followed to 80 deg) only the Prandtl tip loss variant with k_p 0.5 reaches 435 CFM, at 55 deg. The zero-thrust flow passes 435 CFM at D = 7.8 deg (A), but there the blades push nothing.
- **C and the Reynolds number** (speed x chord / viscosity). The build's polars stop at the Reynolds number of 1250 rpm with 7 m/s axial flow and are held unchanged above it. In C every section is above it (up to 98 thousand; XFOIL ran to 54 thousand), so flow goes with rpm and power with rpm cubed. Scaling the stored 1250 rpm points directly gives 2215 / 2531 / 2935 rpm and 11.8 / 24.5 / 44.2 W; the build's variants span 2173-2322 / 2490-2691 / 2851-3009 rpm. Any real gain from higher Reynolds number is not in these polars.
- **Inherited limits.** Where a ring balances at two flows the lower is taken, as in the build (the other moves these points by under 3 CFM). Sections are isolated and two-dimensional: no neighbouring blades, tip gap or radial flow. With the simulation's inflow the same polars give 0.67 N where the simulation has 0.47 N; if the simulation is nearer the truth, the offsets and speeds above are too small. Nothing was tuned.
