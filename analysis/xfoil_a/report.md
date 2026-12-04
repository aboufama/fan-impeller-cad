# Blade thrust of the six-blade impeller from XFOIL strip theory (builder A)

One impeller, 1250 rpm (counter-clockwise from +Z), air 1.20 kg/m3. `python3 run_all.py` reproduces everything; all numbers are in `results.json`, the figure is `fig_thrust.png`.

## Numbers

**Uniform axial velocity, no swirl** (flow = v_a x 0.0299 m2):

| flow (CFM) | 0 | 100 | 175 | 200 | 250 | 300 | 435 | 500 |
|---|---|---|---|---|---|---|---|---|
| blade thrust (N) | 1.31 | 1.22 | 1.05 | 1.00 | 0.85 | 0.17 | -1.11 | -1.32 |
| shaft power (W) | 5.3 | 4.7 | 4.8 | 4.9 | 4.8 | 2.3 | -3.6 | -4.5 |

Zero thrust at **307 CFM**. The static value is 80 % flat-plate model (the sections stand at their pitch angle, 3 to 36 degrees); between 150 and 300 CFM the model carries 2 to 9 %.

**Operating point, strip by strip with induced swirl:**

| closure | k_p | flow (CFM) | range over the sensitivities | blade thrust (N) | shaft power (W) | uniform-inflow crossing (CFM) |
|---|---|---|---|---|---|---|
| duct-like | 0.50 | **241** | 218 to 248 | 0.28 | 2.1 | 290 |
| propeller in a hole | 1.18 | **210** | 192 to 214 | 0.50 | 2.9 | 263 |
| free rotor | 2.00 | **181** | 166 to 186 | 0.64 | 3.3 | 231 |

The last column is where the uniform-inflow curve crosses the thrust the air needs, rho k_p v_a2 x 0.0299 m2. It is higher: uniform inflow at 200 CFM puts the sections between 55 and 85 mm at 9 to 11 degrees; strip by strip (k_p 1.18) they draw up to 4.2 m/s plus 1.4 m/s of swirl and sit near 2.7 degrees, on the steep part of the lift curve.

**With the simulation's inflow** (mean of the planes above and below the blades): **0.624 N, 0.0187 N m** against 0.467 N, 0.0200 N m in the simulation at 176 CFM (+33 %, -7 %).

| radius (mm) | 40 to 55 | 55 to 70 | 70 to 85 | 85 to 95 | 95 to 105 |
|---|---|---|---|---|---|
| thrust, XFOIL / simulation (N) | 0.033 / 0.024 | 0.018 / 0.073 | 0.095 / 0.127 | 0.251 / 0.125 | 0.227 / 0.118 |
| torque, XFOIL / simulation (N m) | 0.0013 / 0.0012 | 0.0015 / 0.0038 | 0.0051 / 0.0066 | 0.0078 / 0.0052 | 0.0030 / 0.0032 |

The totals hide opposite errors. From 55 to 80 mm the sections meet the inflow at 0.5 to 1.5 degrees, below XFOIL's steep lift rise (Cl 0.10 to 0.28; the simulation's loading corresponds to 0.40 to 0.52). Outboard of 85 mm they stand at 5 to 12 degrees and XFOIL's Cl averages 1.2 against 0.7. Below the blades the simulation's flow is reversed from 95.5 mm; the mean axial velocity is negative from 101 mm, where phi is negative and the same formulas apply.

## Method

- **Sections.** 240 cylinder cuts of the CAD blade surface, 0.27 mm apart, hub wall (39.9 mm) to 0.5 mm inside the tip (0.8 % of the span left out; shortest chord 15 mm, so none dropped). Profile: thickness normal to the camber line, 2:1 elliptic leading edge one thickness long, trailing edge thinned parabolically over six thicknesses to a 0.1-thickness base (the real round edge does not run in XFOIL).
- **XFOIL 6.99.** 220 panels, Ncrit 5, Re = W c / nu = 12,800 to 47,400. -12 to +18 degrees in 0.5-degree steps, up and down from a small start angle plus a downward sweep from 18 degrees; failed angles retried from a fresh boundary layer; gaps of 1.5 degrees or more re-entered in 0.25-degree steps. Converged: rms < 1e-4 within 200 iterations.
- **Polar.** Converged points; linear interpolation across gaps up to 2 degrees; a longer gap ends the polar. Beyond it a flat plate (Hoerner): C_N = 1 / (0.222 + 0.283 / sin a), Cd = C_N sin a + 0.02, offset at the last converged point fading over 6 degrees.
- **Thrust.** dT = 6 x 0.5 rho W2 c (Cl cos phi - Cd sin phi) dr, dTorque = 6 x 0.5 rho W2 c (Cl sin phi + Cd cos phi) r dr. Operating point per strip: 0.5 sigma W2 C_t = 2 v_a v_t and 0.5 sigma W2 C_n = k_p v_a2, no tip loss.

## What XFOIL delivered

- 20,628 of 22,895 attempted points converged. Of the angles used between 100 and 300 CFM, 85 % carry a converged value (80 % before the 0.25-degree pass), 4 % are interpolated, 11 % fall to the flat plate. 15 sections keep a gap longer than 2 degrees; their 364 converged points beyond it are unused (narrow dips in the figure).
- The cambered sections have a steep lift rise: between 55 and 100 mm Cl climbs by 0.4 to 0.7 within one degree, starting at 1 to 3 degrees. Forced transition shows the same rise. Of 594 angles that never converged, 233 lie on or next to it.
- With plotting off (PLOP, G F) this Debian build traps at the first operating point, so it ran with plotting on under a private Xvfb display. XFOIL died or hung 40 times and was restarted.

## Sensitivities, one change at a time

| change | static thrust | thrust at 200 CFM | zero-thrust flow (CFM) | operating flow, k_p 1.18 | thrust with simulation inflow |
|---|---|---|---|---|---|
| no 0.25-degree second pass | -2 % | -5 % | 307 | -1 % | -4 % |
| flat-plate offset fading over 3 / 12 degrees | -5 % / +6 % | -1 % / 0 % | 307 | 0 % | -1 % / +1 % |
| all gaps interpolated | +1 % | +2 % | 307 | 0 % | +1 % |
| gaps interpolated only up to 1 degree | -7 % | -20 % | 307 | -1 % | -19 % |
| drag x 1.5 | 0 % | -2 % | 306 | -2 % | -2 % |
| Weinig cascade factor on lift | +19 % | +22 % | 308 | +1 % | +20 % |
| Prandtl tip loss | - | - | - | -9 % | - |
| Ncrit 9 (24) | -4 % | -28 % | 288 | -8 % | -40 % |
| fully turbulent (24) | 0 % | +9 % | 319 | +1 % | +8 % |
| Re x 0.8 (24) | -8 % | -11 % | 301 | -2 % | -23 % |
| semicircular leading edge (24) | -3 % | 0 % | 311 | +1 % | -1 % |

(24): every tenth section against the baseline on the same sections (zero thrust at 308 CFM). Ncrit 9 converges worse (81 % of points usable against 95 %), so its row mixes physics and missing data. Preferring the stalled-side solution where XFOIL has two changes nothing. The Weinig factor (K = 1.02 to 1.26) is the one labelled interference sensitivity; the headline stays plain XFOIL.

## Limits

- Isolated aerofoils, although the solidity is 0.74 to 0.88 inboard of 75 mm and 0.63 at 89 mm.
- Re of 13,000 to 47,000 is XFOIL's weakest range, and the result hangs on where the lift rise sits.
- Two-dimensional, independent strips: no radial flow, tip vortex, tip clearance, hub or housing. Thinned trailing edge (base drag missing), no root blend, Re fixed per section.
- Static thrust is mostly the flat-plate model; above 400 CFM its share is 21 to 57 %.
- The closures are idealisations; this work does not choose between them. The comparison with the simulation is not a validation, and nothing was tuned toward it.
