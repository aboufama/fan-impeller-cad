# Airflow of the fan at 1250 RPM

**Result.** At 1250 RPM the CAD model moves about **175 CFM per impeller** in a flow simulation (range 148–193) and
about 200 CFM by blade theory (range 170–240). For the twin fan that is **350–400 CFM**, which is 40–46 % of the
870 CFM published for the Utilitech WDF9-1. The published figure cannot be air passing through the impellers at
that speed. A likely reason for the gap is how airflow figures for such fans are obtained, explained below.

These are calculations on a CAD model that was rebuilt from photos. Nothing was measured on the real fan.

![Computed airflow of the twin fan against the published and measured figures](airflow/comparison.png)

## The numbers

One impeller alone in a plain round opening in a flat wall, free air on both sides, 1250 RPM, air density 1.20 kg/m³.
The opening is 228.6 mm (9 in) wide and 45 mm deep with sharp edges; there are no grilles and no motor.

| Method | Rotation | One impeller, CFM | Twin fan, CFM | Share of 870 CFM |
|---|---|---|---|---|
| Simulation (CFD) | counter-clockwise | 175 (148–193) | 350 (296–386) | 40 % |
| Simulation (CFD) | clockwise | 161 (138–186) | 322 (276–372) | 37 % |
| Blade theory | counter-clockwise | 200 (170–240) | 400 (340–480) | 46 % |
| Blade theory | clockwise | 148 (100–190) | 296 (200–380) | 34 % |
| Published, Utilitech WDF9-1 | not stated | 435 | 870 | 100 % |

- **Rotation** is named as seen from the closed face of the hub. Counter-clockwise sends the air toward the open
  side of the hub, where the motor sits. Clockwise sends it the other way.
- **Both directions are real operating modes.** The manual describes a switch on each fan for intake, exhaust or
  exchange, so each motor runs both ways. Which rotation is intake is not published. The motor appears to sit on the
  room side, which would make counter-clockwise the intake mode; that reading comes from drawings and is not certain.
- **The blades favour counter-clockwise.** Their curvature helps in that direction and works against the flow in the
  other. Clockwise still moves about 90 % as much air in the simulation, with about 60 % of the shaft power.
- **Shaft power** is 2.8 W per impeller counter-clockwise in the simulation (3.7 W by theory). The label's 65 W is the
  electrical input of both motors.
- **Twin fan** means twice one impeller. The two impellers were not simulated side by side.
- **870 CFM is read as the whole twin unit on high.** The listing gives one figure for the product and does not say
  "per fan".

## Why the published figure is higher

The listing says "up to 870 CFM" and gives no test method, so the cause cannot be settled from here. Three things can
be said.

**1. It is not air passing through the impellers at 1250 RPM.** Four separate limits all sit well below 870 CFM for the
pair:

| Limit | One impeller, CFM | Twin fan, CFM |
|---|---|---|
| Best housing simulated (close-fitting duct with rounded edges) | 209 | 418 |
| 17 catalogue fans of this size, in proper nozzles, scaled to 210.8 mm and 1250 RPM | 269 (186–331) | 538 (372–662) |
| Flow at which these blades would stop doing any work (counter-clockwise) | 430 | 860 |
| Published | 435 | 870 |

For the plain opening to pass 870 CFM, this impeller would have to turn at about 2700–3100 RPM.

**2. A fan jet drags room air along, and a measurement taken in the jet counts that air too.** In the simulation the
jet 0.3 m downstream of one impeller carries 389–420 CFM. That is 2.2–2.4 times what went through the fan, or
780–840 CFM for the pair. TechGearLab tested a sibling model (WDF9-1S) with a home-made box and an anemometer and
reported 754.5 CFM.

**3. Ratings that are calculated instead of measured also come out high.**
- The standard for air-circulating fans (AMCA 230) computes airflow from thrust. Its 1999 formula, since corrected
  because it read 41 % high, turns the simulated thrust of 0.43 N into 335 CFM per impeller. With the 0.60 N from
  blade theory it gives 396 CFM.
- The peak air speed at the outlet is 6.2 m/s, but the average over the whole opening is 2.0 m/s. Peak speed times
  opening area gives 538 CFM per impeller.

Points 2 and 3 show that ordinary rating practice can produce a number near 870 for a fan that passes 350–400 CFM.
They do not show which method was used, and the research found no standard that governs how a 65 W window fan is
rated. One listing of another sibling (WDF9-2) gives 363.8 CFM, which matches the computed flow; its basis is not
published either.

**Speed is the other possibility.** The 1250 RPM figure comes from listings of sibling models, not from this fan's
own data. Airflow rises in step with speed.

## How it was done

1. **Geometry.** `deliverables/fan.stl`, tip diameter 210.8 mm (the published 8.3 in blade diameter), six blades.
2. **Simulation.** OpenFOAM v1912, steady flow with a rotating zone around the impeller, k-omega SST turbulence
   model. 22 runs: both directions, three mesh sizes (0.31, 0.55 and 0.86 million cells), back pressures of 2.5, 5
   and 10 Pa, four housings and the bare rotor, and three repeats with other turbulence settings. The airflow is the
   net flow through the opening.
3. **Blade theory.** Two separate blade-element calculations from the blade sections of the CAD model: one with
   momentum theory, one treating the blades as a cascade.
4. **Independent review.** A second pass re-checked the simulation (geometry, boundary conditions, flow rate, force
   balance, two extra runs) and a third re-derived the theory with its own code. Both verdicts were "sound with
   corrections". The table above gives the corrected values.
5. **Outside data.** The product manual and listings, an independent test of a sibling fan, 17 catalogue fans and
   the rating standards.

![Computed air speed around one impeller in both directions](airflow/flow_field.png)

**Counter-clockwise** the air leaves as a ring-shaped jet at 4–6 m/s. The outer 14 mm of the opening, at the blade
tips and in the gap, carries air backwards: the blades push about 225 CFM forward and about 50 CFM returns
along the wall of the opening. Blade theory has no such return flow; its 200 CFM lies between the simulation's
forward flow and its net flow.

**Clockwise** the discharge is slower and wider, and the simulation finds two patterns with different flow: one clings
to the wall (176–178 CFM), the other is a free swirling cone (157–163 CFM). The quoted 161 CFM is the cone; the range
covers both.

## Housing and grilles

The real housing is the largest unknown: its bore, its edges, the motor and its mount, and the grilles on both sides
are not published.

![Airflow of one impeller in four housings and without one](airflow/housing.png)

- **Counter-clockwise:** rounding the edges of the opening adds 9 %. Widening it to 250 mm changes nothing (+1 %). A
  close-fitting duct with a 3 mm gap adds 20 % and is the best case tried.
- **Clockwise:** the values scatter between 135 and 190 CFM, because small changes decide which of the two flow
  patterns forms.
- These runs used the coarse mesh. Runs marked "fluctuating" did not settle to a steady value; the value is an
  average.

![Airflow of one impeller against back pressure, with grille resistance curves](airflow/fan_curve.png)

Grilles were not modelled as shapes. As a plain resistance of ordinary size (loss factor 1) they would leave about
90 % of the flow: roughly 315 CFM for the pair instead of 350. A light grille (0.5) leaves 94 %, a dense one (2)
leaves 83 % counter-clockwise and 78 % clockwise. The fan is weak against pressure: 2.5 Pa of back pressure costs
10 % of the flow.

## How far to trust this

- **Housing: the largest unknown.** The simulated housings span 174–209 CFM per impeller counter-clockwise before
  grilles.
- **Speed.** 1250 RPM is not confirmed for this model.
- **Geometry.** The impeller was rebuilt from photos. Blade curvature within ±1 mm and scale within ±2 % are worth
  about ±8 % of the flow. If the real blades curve the other way, the two rotation directions swap roles; the size of
  the flow stays about the same.
- **Simulation.** The mesh has no fine layers at the blade surfaces, and the blades work at low Reynolds numbers
  (20 000–50 000), where separation is hard to predict. The reviewer judged the counter-clockwise value more likely
  5–10 % too high than too low. Counter-clockwise, three mesh sizes agree within 1.5 % and two other turbulence
  settings within 1.4 %; that shows the result is stable, not that it is right.
- **Simulation against theory.** The two differ by 14 % counter-clockwise (175 against 200 CFM). Their ranges
  overlap between 170 and 193 CFM.
- **Not done.** No measurement, no simulation of the real housing with grilles and motor, no time-resolved
  simulation, no second impeller alongside.

## Files

| Path | Content |
|---|---|
| `analysis/airflow_summary.json` | Every number quoted here, collected by `analysis/build_summary.py` |
| `analysis/cfd/` | The simulation: `README.md`, `results.json`, cases, scripts |
| `analysis/review_cfd/` | Review of the simulation: `result.json`, `checks/` |
| `analysis/bemt/`, `analysis/cascade/` | The two blade-theory calculations |
| `analysis/review_analytic/` | Review of the theory: `report.md`, `result.json` |
| `analysis/geomcheck/` | Audit of the blade sections and the no-work flow limit |
| `analysis/research_specs/`, `analysis/research_benchmarks/` | Product data, sibling tests, catalogue fans, rating standards |
| `deliverables/airflow/` | The four figures, made by `analysis/make_figures.py` |

Rebuild the summary and the figures from the result files:

```bash
python3 analysis/build_summary.py
```

```bash
python3 analysis/make_figures.py
```

Rerun the simulation from `deliverables/fan.stl` (a few hours on four cores; needs OpenFOAM v1912):

```bash
analysis/cfd/run_all.sh
```
