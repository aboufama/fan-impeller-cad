# XFOIL strip estimate of the impeller thrust (builder B)

One impeller, 1250 rpm, rho 1.2 kg/m3, nu 1.5e-05 m2/s. Blade-element sum over **260 sections per blade**, each with its own XFOIL 6.99 polars; no tip loss and no cascade correction in the headline. `python3 run_all.py` reproduces everything; numbers and per-section tables: `results.json`; figure: `fig_thrust_xfoil_b.png`.

## Method

**Sections.** `deliverables/fan.stl` is cut with 260 cylinders (0.252 mm strips, 39.9 to 105.4 mm) by an own triangle/cylinder intersection and unrolled; the six blades agree within 0.05 mm. Chord line: through the centres of circles fitted to the two rounded edges (leading edge = high-z end); pitch = its angle to the plane of rotation. Mid-line: degree-8 polynomial through the mean of the two faces; thickness normal to it.

| r mm | chord mm | pitch deg | thickness mm | camber % | solidity | Re, thousand |
|---|---|---|---|---|---|---|
| 42 | 39.1 | 35.1 | 2.11 | 1.6 | 0.89 | 14-23 |
| 55 | 47.0 | 32.1 | 2.04 | 4.6 | 0.82 | 22-31 |
| 70 | 55.8 | 29.3 | 1.93 | 8.0 | 0.76 | 34-43 |
| 85 | 60.7 | 24.7 | 1.71 | 10.4 | 0.68 | 45-53 |
| 100 | 42.4 | 10.1 | 1.61 | 6.8 | 0.40 | 37-42 |

Check against `analysis/sections.json` (opened after this table was final, 18 radii): chord +0.34 mm (largest 0.42), pitch -0.57 deg (largest 0.86), thickness +3 %. The pitch offset is one of chord-line definition on 1 mm edge radii and does not enter the thrust (XFOIL coordinates and pitch share one frame).

**Profile given to XFOIL.** Mid-line plus the measured thickness. Leading edge: semicircle of radius t/2, as built (reconstruction within 0.12 mm of the STL outline, median). Trailing edge: the real full round is a blunt base XFOIL cannot treat; it is replaced by a linear taper over the last 4 thicknesses to a 0.2 % chord gap at x/c = 1, so base drag is missing.

**Polars.** Ncrit 5, free transition, 160 panels, alpha -14 to +20 deg in 0.25 deg steps, marched both ways from a converged start. Two polars per section, Re = U c/nu and sqrt(U^2 + 7^2) c/nu (XFOIL cannot change Re inside a stored polar), interpolated in log Re at the actual W c/nu (5 000 to 54 000). Converged: 96.7 % of 71240 points, 96.3 % inside the angles used, 93.9 % in the band of the operating points. No coefficient is invented: gaps of at most 2 deg between converged neighbours are bridged linearly and flagged; the 3 polars with a longer hole (up to 3.75 deg) take, there, the converged values of the neighbouring sections, flagged separately. Beyond the last converged angle the end value blends over 4 deg into Hoerner's separated plate, C_N = 1/(0.222 + 0.283/|sin a|). The packaged XFOIL crashes (SIGFPE) with graphics off; the shim `nofpe.c` cures that. Hung XFOIL points are killed by a wall-clock watchdog, so a fresh polar run repeats within the scatter shown below, not digit for digit.

## Numbers

| uniform axial flow, no swirl | 0 CFM | 175 CFM | 200 CFM | 435 CFM |
|---|---|---|---|---|
| blade thrust N | **1.26** | **1.07** | **1.02** | **-1.08** |
| shaft power W | 4.9 | 4.9 | 5.0 | -3.4 |
| of it on converged XFOIL points % | 32 | 92 | 94 | 66 |

Blade thrust falls to zero at **316 CFM**. The static value is 68 % plate model: at zero flow the angle of attack equals the pitch, beyond XFOIL's range on most of the span.

| balanced annuli, with swirl | k_p | flow CFM | thrust N | shaft W | CFM, all variants | N, all variants | tip loss: CFM / N |
|---|---|---|---|---|---|---|---|
| duct-like | 0.50 | **245** | **0.29** | 2.1 | 234-250 | 0.26-0.30 | 246 / 0.26 |
| propeller in a hole | 1.18 | **215** | **0.52** | 3.0 | 202-218 | 0.46-0.54 | 216 / 0.48 |
| free rotor | 2.00 | **185** | **0.66** | 3.4 | 181-191 | 0.61-0.70 | 187 / 0.61 |

**With the CFD inflow** (mean of the planes above and below the blades, 176 CFM) the XFOIL polars give **0.67 N** and 0.0204 N m; the simulation has 0.467 N and 0.0200 N m. Thrust by radius, XFOIL / CFD in N: 40-55 mm 0.035 / 0.024; 55-70 mm 0.033 / 0.073; 70-85 mm 0.114 / 0.127; 85-95 mm 0.252 / 0.125; 95-105 mm 0.232 / 0.118. The CFD axial flow is reversed outside r = 101 mm; there the inflow angle is negative and the polar is read at alpha = pitch - phi > pitch (0.08 N of the total). All angles of attack shifted by -1 / +1 deg: 0.59 / 0.81 N.

## Sensitivities (one thing changed at a time)

| variant | static N | 175 CFM N | zero-thrust CFM | k_p 1.18: CFM / N | CFD inflow N |
|---|---|---|---|---|---|
| baseline (all) | 1.26 | 1.07 | 316 | 215 / 0.52 | 0.67 |
| 10th: baseline | 1.29 | 1.09 | 315 | 215 / 0.52 | 0.68 |
| 10th: Ncrit 9 | 1.22 | 1.06 | 300 | 202 / 0.46 | 0.51 |
| 10th: tripped | 1.30 | 1.16 | 322 | 216 / 0.52 | 0.72 |
| gaps held low | 1.26 | 1.06 | 313 | 214 / 0.51 | 0.65 |
| gaps held high | 1.26 | 1.07 | 318 | 216 / 0.52 | 0.69 |
| branch: upper | 1.31 | 1.16 | 317 | 217 / 0.53 | 0.71 |
| branch: lower | 1.20 | 0.93 | 315 | 213 / 0.51 | 0.60 |
| Re: low only | 1.26 | 1.07 | 313 | 215 / 0.52 | 0.66 |
| Re: high only | 1.26 | 1.07 | 318 | 217 / 0.53 | 0.73 |
| cascade factor | 1.50 | 1.31 | 317 | 218 / 0.54 | 0.81 |

"10th": every 10th section only; "tripped": XTR 0.05 on both sides. "Gaps held low / high": a short non-converged gap takes its lower- / higher-angle neighbour. "Branch": highest / lowest converged lift among the sections within 1 mm (see Limits). On 5 check sections the thrust at 175 CFM is 1.08 (baseline), 1.11 (240 panels), 1.00 (2:1 elliptic nose), 1.08 (tail taper over 2 thicknesses) N. Cascade: Cl times Weinig's flat-plate lattice factor (1.00 to 1.27), not the headline.

## Limits

- **Isolated aerofoils.** No blade-to-blade interference (solidity 0.9 at hub, 0.4 outboard).
- **Two-dimensional strips.** No radial flow, tip gap, tip vortex or wall ring. With the CFD inflow the blade outside r = 85 mm gives 0.48 N in XFOIL and 0.24 N in the simulation; between 55 and 85 mm XFOIL gives less. Nothing was tuned.
- **Low Reynolds number.** The polars have a sudden lift rise between 0 and 3 deg; the balanced points sit on it, and 36 / 59 / 50 % of their thrust (k_p 0.50 / 1.18 / 2.0) comes from short gaps where XFOIL did not converge and the value is interpolated. Above 8 deg XFOIL converges on either of two branches (Cl about 1.0 or 1.3 at 10 deg), neighbouring sections on different ones: the saw-tooth in the figure. Ncrit 9 instead of 5 lowers the CFD-inflow thrust from 0.68 to 0.51 N.
- **Geometry, closures.** Tapered, not blunt, trailing edge. k_p is an input, not a result.
