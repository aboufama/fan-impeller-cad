# Airflow of the fan at 1250 RPM

**Result.** At 1250 RPM, turning counter-clockwise (the direction its blades favour), the CAD model moves about
**175 CFM per impeller** in a flow simulation and about 200 CFM by blade theory, in a plain round opening without
grilles. For the twin fan that is about **350–400 CFM**, which is 40–46 % of the 870 CFM published for the Utilitech
WDF9-1. Each method has its own error band; together they span about 300–480 CFM for the pair. Turning clockwise,
the fan's other operating mode, the pair moves less: about 320 CFM simulated and about 300 by theory (34–37 %).
Grilles would take off roughly another tenth.

If the CAD blades are close to the real ones, 870 CFM cannot be air passing through the impellers at 1250 RPM. How
the published figure was obtained is not stated. The section "Why the published figure is higher" lists the possible
reasons, and one outside test that this study does not explain.

These are calculations on a CAD model that was rebuilt from photos. Nothing was measured on the real fan.

![Computed airflow of the twin fan against the published and measured figures](airflow/comparison.png)

Black bars show each row's own range. For the computed rows that is the method's error band as judged by its
reviewer (for the ideal duct, the spread of the three theory codes); for the catalogue row it is the lowest and
highest of the 16 fans. The bars do not cover the unknown housing, the grilles, errors in the rebuilt blade shape or
a different speed.

**Terms used.** CFM: cubic feet of air per minute (1 CFM is 1.7 m³/h). Impeller: the bladed wheel. Simulation (CFD):
computing the air flow on a three-dimensional mesh of cells. Blade theory: cutting the blade into strips and adding
up the lift of each. Shaft power: the mechanical power the motor delivers to the wheel. Thrust: the force with which
the wheel pushes the air. Back pressure: the pressure the fan has to push against. Swirl: the rotation the wheel
leaves in the air behind it. Sibling: a fan of the same design family sold under another brand; whether it has the
same impeller is not known.

## The numbers

One impeller alone in a plain round opening in a flat wall, free air on both sides, 1250 RPM, air density 1.20 kg/m³.
The opening is 228.6 mm (9 in) wide and 45 mm deep with sharp edges; there are no grilles and no motor. In the
simulation the open side of the hub is closed with a flat cap.

| Method | Rotation | One impeller, CFM | Twin fan, CFM | Share of 870 CFM |
|---|---|---|---|---|
| Simulation (CFD) | counter-clockwise | 175 (148–193) | 350 (296–386) | 40 % |
| Simulation (CFD) | clockwise | 161 (138–186) | 322 (276–372) | 37 % |
| Blade theory | counter-clockwise | 200 (170–240) | 400 (340–480) | 46 % |
| Blade theory, indicative only | clockwise | 148 (100–190) | 296 (200–380) | 34 % |
| Published, Utilitech WDF9-1 | not stated | 435 (half of 870) | 870 | 100 % |

- **The ranges in brackets** are each method's own error band, as judged by its reviewer. They do not cover the
  unknown housing, the grilles, errors in the rebuilt blade shape or a different speed. For clockwise blade theory the
  range is a bracket, not an error band: it spans two ways of treating the swirl and the assumed lift limit of the
  blade.
- **Rotation** is named as seen from the closed face of the hub. Counter-clockwise sends the air toward the open
  side of the hub, where the motor sits in the real fan. Clockwise sends it the other way. Seen from the motor side,
  the names are reversed.
- **Both directions are real operating modes.** The manual describes a switch on each fan for intake, exhaust or
  exchange, so each motor runs both ways. Which rotation is intake is not published. The motor appears to sit on the
  room side, which would make counter-clockwise the intake mode; that reading comes from drawings and is not certain.
- **In the CAD model the blades favour counter-clockwise.** Their curvature helps in that direction and works against
  the flow in the other. Clockwise still moves about 90 % as much air in the simulation with about 60 % of the shaft
  power, but as a slow, wide, swirling discharge with a third of the thrust (0.14 N against 0.43 N). Blade theory puts
  clockwise lower, at about three quarters of the counter-clockwise flow.
- **Shaft power** is 2.8 W per impeller counter-clockwise in the simulation and 3.7 W by theory. That is 9–11 % of the
  32.5 W each motor draws; the listing gives 65 W for the whole unit.
- **Twin fan** means twice one impeller. The two impellers were not simulated side by side.
- **870 CFM is read as the whole twin unit on high.** The listing gives one figure for the product and does not say
  "per fan".

## Why the published figure is higher

The listing says "up to 870 CFM" and gives no test method. It is not known whether the figure comes from a test at
all, so the cause cannot be settled here. Five things can be said.

**1. If the CAD blades are right, 870 CFM is not air passing through the impellers at 1250 RPM.**

| Comparison | One impeller, CFM | Twin fan, CFM |
|---|---|---|
| Best of four housings simulated: a close-fitting duct (one coarse run, not reviewed) | 209 | 418 |
| Blade theory with an ideal duct, an upper bound | 255 (235–271) | 510 (470–542) |
| 16 industrial catalogue fans in nozzles, wall plates or short ducts (three with guard grilles), scaled to 210.8 mm and 1250 RPM; best value: a typical plain sheet-metal wheel | 269 (221–328) | 538 (442–656) |
| Flow at which the CAD blades would do no work on the air | 430 (386–474) | 860 (772–948) |
| Published | 435 (half of 870) | 870 |

- The first two rows are this blade in better housings than a window fan is likely to have. The upper bound in row
  two is for this opening and still includes the loss at the free blade tips. In a close-fitting nozzle without that
  tip loss the three theory codes give 276–297 CFM per impeller, and with no losses of any kind 338 CFM.
- The catalogue row is a comparison with other fans, not a limit for this blade. 435 CFM would be 1.3 times the best
  of the 16.
- The published 435 CFM per impeller equals the no-work flow: the flow at which air would pass between the blades
  without being pushed. A fan that has to push air through an opening stays well below that. The no-work figure
  ignores friction, so the real one is lower. The upper end of its range (474 CFM) lies above 435, but that does not
  rescue the published figure: at the no-work flow the blades add no energy, while a jet of 435 CFM carries about 6 W
  per impeller that only the blades can supply. In the simulation the blades pass 52 % of their no-work flow.
- Put the other way round, the plain opening would need about 2700–3100 RPM to pass 870 CFM. Shaft power rises with
  the cube of speed, so each impeller would then take about 38–43 W, more than the 32.5 W each motor draws.

**2. Fan airflow is often measured in the jet, and the jet carries room air along.** The Indian standard for table
fans (IS 555:1979), the one standard of this kind the research could read, measures "air delivery" with an
anemometer moved across the jet three fan diameters downstream. By then the jet has drawn in room air. The
international household-fan standard IEC 60879 is taken to use the same kind of test, but it could not be read.
IS 555 demands at least 494 CFM of a single 200 mm table fan on that measure, so 435 CFM per impeller would be an
ordinary figure there.

In the simulation the jet 0.3 m beyond the opening (1.4 fan diameters, less than half the standard's distance)
carries 2.2–2.4 times what went through the fan: 389–420 CFM per impeller for the plain opening, counting all
forward-moving air inside a circle 1 m across (353–529 CFM across all the counter-clockwise runs; at 0.1 m the factor
is 1.4–1.5). The standard's plane, 0.63 m away, lies at the outer edge of the simulated volume and was not evaluated.
This jet figure is a by-product of the steady simulation and was not reviewed. It is above the 1.3–2.0 times that the
research estimated for three diameters, a judgement from the free-jet literature that was not re-read. Two jets side
by side merge and share the room air, so the pair carries less than twice one jet.

**3. Converting another measurement into airflow also reads high.**
- The standard for air-circulating fans (AMCA 230) computes airflow from measured thrust. It weighs the whole fan, so
  the thrust that counts is the force on the wheel plus the pull on the wall: 0.44 N in the simulation, 0.63–0.69 N
  by theory. Its 1999 formula, since corrected because it read 41 % high, turns that into 340–425 CFM per impeller,
  or 680–850 CFM for the pair. The current formula gives 480–600 CFM for the pair.
- The peak air speed at the outlet is 6.2 m/s, but the average over the whole opening is 2.0 m/s. Peak speed times
  opening area gives 538 CFM per impeller, about 1080 CFM for the pair.

Points 2 and 3 are consistency checks. Known ways of rating a fan turn 350–400 CFM of through-flow into anything
from about 480 to 1080 CFM. They do not show which method was used, if any. Neither US test procedure the research
read covers a 65 W window fan: the circulating-fan standard and the federal test procedure both start at 125 W.

**4. One outside test reads higher, and this study does not explain it.** TechGearLab sealed a sibling model
(WDF9-1S, possibly with a different impeller) into a home-made box and reported 754.5 CFM from one anemometer. How
the reading was converted to CFM is not published, and the same 754.5 CFM is listed for a different fan in that test.
That is 2.2 times the simulated flow of the pair. The same test gives the thrust of the whole unit as 0.67 N in its
table and 1.27 N in its text, that is 0.33 or 0.64 N per fan. The computed thrust on one whole fan (0.44 N simulated,
0.63–0.69 N by theory) is of that size, which is weak support because the two published values differ by a factor of
1.9. Converted with the momentum of a uniform jet, those thrusts give only 190–330 CFM per fan, less than the
377 CFM per fan of the box reading, so the test does not agree with itself. Listings of another sibling (WDF9-2)
disagree with each other: one gives 363.8 CFM, another 870. Both were seen only in search-result snippets, so the
closeness of 363.8 to the computed flow may be coincidence.

**5. Speed can explain part of the gap, not all of it.** The 1250 RPM figure comes from listings of sibling models,
and the same sentence appears on a listing of an older fan from another maker, so it may be inherited text. Airflow
rises in step with speed. A shaft power of 9–11 % of the electrical input is within what small fan motors of this
kind deliver, so it neither confirms nor rules out a higher real speed or a real blade that works harder than the
CAD one. Point 1 shows that speed alone cannot reach 870 CFM.

## How it was done

1. **Geometry.** `deliverables/fan.stl`, tip diameter 210.8 mm (the published 8.3 in blade diameter), six blades.
2. **Simulation.** OpenFOAM v1912, steady flow with the impeller frozen in one position; its rotation is applied
   through a rotating frame of reference in a zone around it. Turbulence model k-omega SST. 22 runs: both directions,
   three mesh sizes (0.31, 0.55 and 0.86 million cells), back pressures of 2.5, 5 and 10 Pa, four housings and the
   bare rotor, and three repeats with other turbulence settings. The airflow is the net flow through the opening.
3. **Blade theory.** Two separate blade-element calculations from the blade sections of the CAD model: one with
   momentum theory, one treating the blades as a cascade (a row of blades that influence one another).
4. **Independent review.** A second pass re-checked the simulation (geometry, boundary conditions, flow rate, force
   balance, two extra runs) and judged it sound with corrections. A third re-derived the theory with its own code and
   judged it sound with corrections for counter-clockwise and indicative only for clockwise. The first table gives
   the corrected values. The simulation review covered the plain-opening runs and the back-pressure points. The
   housing runs, the bare rotor, the repeats with other turbulence settings, the jet figures and the grille estimate
   come from the first pass only.
5. **Outside data.** The product manual and listings, an independent test of a sibling fan, 16 industrial catalogue
   fans and one PC fan, and the rating standards.

![Computed air speed around one impeller in both directions](airflow/flow_field.png)

**Counter-clockwise** the air leaves as a ring-shaped jet at 4–6 m/s. The outer 14 mm of the opening, at the blade
tips and in the gap, carries air backwards: the blades push about 225 CFM forward and about 50 CFM returns
along the wall of the opening. Blade theory has no such return flow; its 200 CFM lies between the simulation's
forward flow and its net flow.

**Clockwise** the discharge is slower and wider, and the simulation finds two patterns with different flow: one clings
to the wall (176–178 CFM), the other is a free swirling cone (157–163 CFM). The quoted 161 CFM is the cone; the range
covers both. Which pattern a real fan takes cannot be settled by this kind of simulation. A grille or the window
frame would probably decide it.

## Housing and grilles

The real housing is the largest unknown: its bore, its edges, the motor and its mount, and the grilles on both sides
are not published.

![Airflow of one impeller in four housings and without one](airflow/housing.png)

- **Counter-clockwise:** rounding the edges of the opening adds 9 %. Widening it to 250 mm changes nothing (+1 %). A
  close-fitting duct with a 3 mm gap adds 20 % and is the best of the four; that run still fluctuates between 206 and
  211 CFM.
- **Theory expects more of a good housing** than the simulation shows: up to 255 CFM against 209. This difference is
  not resolved.
- **Clockwise:** only the plain sharp opening gives the wall-clinging pattern on this mesh (176 CFM). The other three
  housings give a free jet and run from 135 CFM (wider opening) to 190 CFM (duct). Two of them had not settled; the
  rounded opening swings between 141 and 189 CFM. The clockwise effect of the housing is therefore not resolved.
- The four housings were run on the coarse mesh. The bare rotor was run on the medium mesh, and its value depends on
  where the flow is counted: counter-clockwise 140 CFM just ahead of the blades, 220 CFM just behind. The mean is
  shown, so that row is not directly comparable with the housings.
- The plain opening counter-clockwise gives 174, 176 and 174 CFM on the coarse, medium and fine mesh; the table's
  175 CFM is the mean of four runs: these three and the reviewer's extra run (176 CFM).

![Airflow of one impeller against back pressure, with grille resistance curves](airflow/fan_curve.png)

Grilles were not modelled. A grille is described here by a loss factor K: the pressure it costs is K times the
dynamic pressure (½ × density × speed²) of the mean air speed through the free area of the opening (the opening less
the hub, 0.036 m²; 2.3 m/s without grilles). If both grilles together have K = 1 (an assumption; the real grilles are
not known), about 90 % of the flow remains: roughly 315 CFM for the pair instead of 350. K = 0.5 leaves 94 %. K = 2
leaves about 83 %, an indication only: that value lies between the 2.5 Pa point and the 5 Pa point, and the 5 Pa
point did not settle. A grille that sits in the fast, swirling outlet jet may cost more. The fan is weak against pressure: 2.5 Pa of back pressure costs 10 % of the flow.

Housing and grilles together: the simulation's own estimate for the product is 163 CFM per impeller counter-clockwise
(123–197), which is 327 CFM for the pair (245–394). Clockwise it is 141 CFM starting from the reviewed 161 CFM, or
149 CFM starting from the first pass's mean over both clockwise patterns (range 93–189). The best value assumes an
opening halfway between sharp and rounded edges behind K = 1 grilles. The range stacks the extremes of the simulated housings and of K = 0.5 to 2; it
is not an error band, and this estimate was not reviewed.

In the figure, the counter-clockwise points above 2.5 Pa did not settle (dashed). The clockwise curve belongs to the
wall-clinging pattern, which gives 178 CFM at zero back pressure, not to the 161 CFM quoted in the table.

## How far to trust this

- **It is not a measurement.** Simulation and theory share the same CAD blade and the same idealised opening, so
  their agreement does not confirm the geometry. The three blade-theory codes also share one structure.
- **Housing: the largest unknown.** The simulated housings span 174–209 CFM per impeller counter-clockwise before
  grilles.
- **Speed.** 1250 RPM is not confirmed for this model.
- **Blade shape.** The impeller was rebuilt from photos. The simulation's error budget allows ±8 % of the flow for
  that; this is an allowance, not a computed figure, and the ranges in the first table do not include it. Computed in
  the blade theory: ±1° of blade pitch changes the flow by ±1.8 %, and ±15 % of blade curvature by about ±1.5 %. Flow
  goes with diameter cubed. The scale was set from the 8.3 in diameter in the Lowe's table, which was seen only in
  search-result summaries (called "fan diameter" in two and "blade diameter" in one). A steel rule in one photo
  suggests a wheel 1.4 % smaller, which would lower the flow by about 4 %.
- **Which way the blades curve** was read from photos of sawn strips with only 0.45–0.75 confidence. Pen lines drawn
  across the blades bow in one photo the way the CAD curvature requires, on all six lines, which supports the
  direction but not the amount. If it is the other way, the two rotation directions swap roles; the size of the flow stays about the same.
- **Simulation.** The mesh has no fine layers at the blade surfaces, and the blades work at low Reynolds numbers
  (20 000–50 000; the Reynolds number compares the inertia of the air with its viscosity), where it is hard to
  predict where the flow lifts off the blade surface. The reviewer judged the counter-clockwise value more likely
  5–10 % too high than too low. Counter-clockwise, three mesh sizes agree within 1.5 % and two other turbulence
  settings within 1.4 %; that shows the result is stable, not that it is right.
- **Simulation against theory.** The two differ by 14 % counter-clockwise (175 against 200 CFM). Their ranges
  overlap between 170 and 193 CFM.
- **Low against catalogue fans.** The computed flow is 65–75 % of a typical catalogue fan of this size. The reviewers
  put this down to the sharp-edged opening and the 8.9 mm gap, but even the simulated close-fitting duct stays below
  all 16 catalogue fans. Either this blade is less effective than catalogue wheels, or the model or the simulation
  underrates it.
- **Not done.** No measurement, no simulation of the real housing with grilles and motor, no time-resolved
  simulation, no second impeller alongside.

## Files

| Path | Content |
|---|---|
| `analysis/airflow_summary.json` | The headline numbers and everything in the three chart figures, collected by `analysis/build_summary.py`; the flow-field figure is drawn from `analysis/cfd/plot_data/` |
| `analysis/cfd/` | The simulation: `README.md`, `results.json` (runs, meshes, housings, back pressure), cases, scripts |
| `analysis/review_cfd/` | Review of the simulation: `result.json` (corrected values, flow patterns), `checks/` |
| `analysis/bemt/`, `analysis/cascade/` | The two blade-theory calculations |
| `analysis/review_analytic/` | Review of the theory: `report.md`, `result.json` |
| `analysis/geomcheck/` | Audit of the blade sections and the no-work flow |
| `analysis/research_specs/`, `analysis/research_benchmarks/` | Product data, sibling tests, catalogue fans, rating standards |
| `deliverables/airflow/` | The four figures, made by `analysis/make_figures.py` |
| `deliverables/AIRFLOW_onepage.pdf`, `.html` | This report on one page with one chart; source and build script in `analysis/onepage/` |

Rebuild the summary and the figures from the result files, from the repository root (needs numpy, scipy, matplotlib
and trimesh):

```bash
python3 analysis/build_summary.py
```

```bash
python3 analysis/make_figures.py
```

Rerun the simulation cases from `deliverables/fan.stl` (about three hours on four cores; needs the Ubuntu package of
OpenFOAM v1912 under `/usr/share/openfoam`, gcc and MPI). The script stops if `analysis/cfd/runs/` still holds the
stored runs, because it would continue them instead of repeating them: move that directory away first. It repeats the
22 runs of the first pass with their stored numbers of iterations; the two review runs and the reviewed values are
not regenerated. Runs that did not settle will give slightly different values.

```bash
analysis/cfd/run_all.sh
```
