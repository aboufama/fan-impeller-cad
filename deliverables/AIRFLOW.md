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

Because the gap to the published figure is so large, three things were added later: an audit of the simulation
setup, which found no error; a 3D tracing of the flow over the blades; and a third estimate from XFOIL section data,
which gives 181–245 CFM per impeller and shows that these blades stop pushing at 307–316 CFM. With these blade
sections at 1250 RPM, no change of blade pitch that the photos would allow reaches 435 CFM per impeller. A speed of
about 2200–3000 RPM would. The sections "Check of the simulation setup", "Flow over the blades" and "XFOIL strip
estimate" give the details.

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
| Eight certified ratings of 200 mm wall fans (KDK, tested to AMCA rules with their shutter, 1228–1410 RPM), scaled the same way | 363 (346–401) | 726 (692–802) |
| Flow at which the CAD blades would do no work on the air | 430 (386–474) | 860 (772–948) |
| Published | 435 (half of 870) | 870 |

- The first two rows are this blade in better housings than a window fan is likely to have. The upper bound in row
  two is for this opening and still includes the loss at the free blade tips. In a close-fitting nozzle without that
  tip loss the three theory codes give 276–297 CFM per impeller, and with no losses of any kind 338 CFM.
- The two catalogue rows compare with other fans; they are not limits for this blade. 435 CFM would be 1.3 times the
  best of the 16 industrial fans, but only 1.08 times the best certified 200 mm wall fan (KDK 20AUHT: 338 CFM at
  1234 RPM and 23.5 W, which scales to 401 CFM). A small wheel with steeper blades in a formed opening can therefore
  come close to the published figure at this speed. The CAD blade cannot: its pitch is too low, as the next bullet and
  the XFOIL estimate below show.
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
  opening area gives 538 CFM per impeller, about 1080 CFM for the pair. The mean speed in the jet, 5.2 m/s over the
  middle of the blade span, times the opening area gives about 450 CFM per impeller, 900 CFM for the pair. Read the
  other way, 870 CFM for the pair is 5.0 m/s over the whole of both openings. An anemometer held in the jet and
  multiplied by the opening area would therefore land on the published figure, although the jet fills only about half
  of each opening.

Points 2 and 3 are consistency checks. Known ways of rating a fan turn 350–400 CFM of through-flow into anything
from about 480 to 1080 CFM. Published window-fan figures bear this out: the one maker whose catalogue names a method
(Air King) rates by the 1999 thrust formula, and nine-inch twin window fans are listed anywhere from 81 to 1762 CFM
with no method stated. They do not show which method was used, if any. Neither US test procedure the research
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
   fans and one PC fan, and the rating standards. A later search added 112 ratings of window, box, portable and small
   wall fans (99 of them with diameter, speed and airflow read from the maker's own document).
6. **Audit of the setup.** Because the result is so far below the published figure, a separate pass looked for an
   error in the simulation setup, working from the raw mesh and field files with its own reader and two new runs.
7. **Flow over the blades.** Air paths were traced through the stored solution and drawn in 3D.
8. **XFOIL strip estimate.** A third, independent estimate of the blade thrust from two-dimensional section data.

![Computed air speed around one impeller in both directions](airflow/flow_field.png)

**Counter-clockwise** the air leaves as a ring-shaped jet at 4–6 m/s. The outer 14 mm of the opening, at the blade
tips and in the gap, carries air backwards: the blades push about 225 CFM forward and about 50 CFM returns
along the wall of the opening. Blade theory has no such return flow; its 200 CFM lies between the simulation's
forward flow and its net flow. The section "Flow over the blades" traces this return flow; its figures are counted
on one plane 5 mm below the blades and differ slightly from the ones here.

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

## Check of the simulation setup

The audit found **no error in the setup, the mesh or the post-processing**. The computed 174–176 CFM per impeller in
the plain opening stands.

| Check | Result |
|---|---|
| Wheel as meshed against `fan.stl` | Six blades, same hand, tip radius 105.40 mm. Blade faces lie a median 0.05 mm from the STL and 5 mm from its mirror image |
| Rotation | 1250.0 RPM about the fan axis, counter-clockwise seen from the closed hub face. Every face of the wheel carries the right speed; no stationary wall lies inside the rotating zone |
| Boundaries | Free air on both sides: no fixed speed, no resistance |
| Numerics | Second-order scheme for the velocity. The speed limiter (40 m/s) never acts; the highest speed is 16.6 m/s |
| Flow rate recomputed three ways from the raw files | 174–178 CFM |
| New run in a box twice as wide and deep | Flow changes by 0.02 % |
| New run at twice the speed | Flow × 2.05, thrust × 4.23, shaft power × 8.26 (2, 4 and 8 expected) |
| Blade loading at mid-span | The air meets the blade at 8–10° and stays attached. It leaves at 40° and 6.1 m/s, the loss-free value for that angle |

The audit corrected one statement in the simulation's own notes (how the run was started), which does not change the
result. It did not test the inputs: the speed, the plain opening without grilles and motor, and the shape of the CAD
blade. Its files are in `analysis/cfd/audit/`.

## Flow over the blades

![Air paths over the blades from the simulation, counter-clockwise at 1250 RPM](airflow/flow_3d.png)

Each line is the path of a small bit of air as seen from the turning wheel. Left: all paths, coloured by speed
relative to the blade. Right: the paths at the rim, blue where the air moves toward the outlet side and orange where
it moves back.

- **Hub to 90 % of the radius: the air follows the blades.** It meets the leading edge and leaves along the trailing
  edge. On the upper face a thin slow layer, less than 2 mm thick, sits just behind the leading edge and closes again
  before the middle of the blade. The air does not break away from the surface (no stall).
- **Outer 19 mm of the opening: air is drawn back in.** The blade flattens out there: its angle to the plane of
  rotation is 28° at mid-span, 17° at 95 mm radius and 4° at the tip (105.4 mm). About 41 CFM of air from the outlet
  side rises through the outer 19 mm of the opening, a little over half of it through the 8.9 mm gap and over the
  blade tips, the rest between and under the outer ends of the blades. The blades throw all of it down again.
- **Balance per impeller**, on the plane 5 mm below the blades: 220 CFM down, 44 back (41 at the rim, 3 in an eddy
  under the hub), 176 net. A quarter of the blade thrust is made outside 95 mm radius, where no net flow passes.
- **If all of the downward flow were fresh air**, the pair would move about 440 CFM, half of the published 870. The
  simulation does not test that case.

![The same flow on three cylinders around the axis, unrolled flat](airflow/flow_over_blades.png)

The interactive view (turn, zoom, ride with the wheel or stand in the room) is the page
`analysis/flowviz/web/impeller-flow-view.html`; `analysis/flowviz/README.md` says how it is built. A separate check
re-derived its numbers from the solver's own flux files and corrected the first wording of the return flow.

## XFOIL strip estimate

XFOIL is a standard program for the flow around a two-dimensional wing section. Each blade was cut into a few
hundred narrow strips, XFOIL gave the lift and drag of every strip at its own speed and angle, and the forces were
added up along the blade. Two builds were made independently, each with its own section cuts, XFOIL settings and
code: A with 240 sections per blade from the CAD surface, B with 260 sections per blade cut from `fan.stl`.

![Blade thrust from XFOIL section data against air flow, and thrust along the blade](airflow/xfoil_thrust.png)

An even flow pushed through the wheel, without swirl:

| Flow through one impeller | Blade thrust, build A | Blade thrust, build B |
|---|---|---|
| 0 CFM (fan blocked) | 1.31 N | 1.26 N |
| 175 CFM | 1.05 N | 1.07 N |
| 200 CFM | 1.00 N | 1.02 N |
| 435 CFM (half of the published 870) | −1.11 N | −1.08 N |
| Flow at which the thrust falls to zero | 307 CFM | 316 CFM |

The flow the wheel settles at is the one where the blades give just the thrust the air needs. That depends on how
much the jet narrows behind the wheel, which is set by the housing, so three cases are given. Here every ring of the
blade is balanced by itself, with the swirl it produces:

| Housing assumption | Flow per impeller, A / B | Blade thrust, A / B | Shaft power, A / B |
|---|---|---|---|
| Duct-like: the jet stays as wide as the wheel | 241 / 245 CFM | 0.28 / 0.29 N | 2.1 / 2.1 W |
| Propeller in a hole: the jet narrows to 65 % (the earlier blade theory's best case for this opening) | 210 / 215 CFM | 0.50 / 0.52 N | 2.9 / 3.0 W |
| Free rotor: the jet narrows to half | 181 / 185 CFM | 0.64 / 0.66 N | 3.3 / 3.4 W |

- **These blades cannot carry 435 CFM each at 1250 RPM.** Above 307–316 CFM they would brake the air instead of
  driving it (about 290–320 CFM over all the settings tried). For the pair that is 614–632 CFM, and a fan that has to speed
  up the air it moves stays well below it.
- **The flow agrees with the other two methods.** XFOIL gives 181–245 CFM per impeller depending on the housing
  assumption; the simulation gives 175 and the earlier blade theory 200. For the pair that is 360–490 CFM, 41–56 % of
  the published figure. The housing assumption, not XFOIL, sets where in that range the answer falls.
- **Thrust along the blade: an open difference.** The lower panel feeds the XFOIL strips with the simulation's own
  flow, averaged between the planes just above and just below the blades. The totals (0.62–0.67 N against 0.47 N) are
  not a firm comparison, because the answer swings from −0.04 to 1.2 N depending on which of the two planes is used.
  One thing holds for either choice: outside 85 mm radius the strips give about twice the simulation's thrust
  (0.48 against 0.24 N). XFOIL treats each strip as a wing section with no tip, no gap and no return flow, and this is
  where that is least true. The files cannot show which of the two is closer to the real blade there.
- **Limits.** The blades work at Reynolds numbers of about 13 000–54 000, where XFOIL is least reliable.
  - The cambered sections show a sudden rise of lift at an angle of attack of 1–4°, and the balanced points sit on
    it: 10–59 % of their thrust rests on values interpolated across gaps where XFOIL did not converge. The two builds
    place that rise half a degree apart, because they round the leading edge differently.
  - XFOIL finds two different solutions for many sections, and neighbouring strips land on different ones (the
    saw-tooth in the lower panel). This moves the thrust at 175–200 CFM by 5–10 % either way and the balanced flow by
    about 1 CFM.
  - Assuming a smoother oncoming flow (XFOIL's transition setting Ncrit 9 instead of 5) lowers the thrust at
    200 CFM by about 8 % and the balanced flow by 5–6 %.
  - At zero flow the blade stands far beyond XFOIL's range, so 68–80 % of the blocked-fan thrust comes from a
    flat-plate formula, as does a quarter to a half of the negative thrust at 435 CFM. The zero-thrust flow itself lies
    inside XFOIL's range.
  - Neighbouring blades, the tip gap and the housing are not in the estimate. A standard correction for neighbouring
    blades raises the thrust at a given flow by about 20 % and the balanced flow by 1–2 %; a standard tip-loss
    correction lowers the balanced thrust by 8 %.
- **Review.** A separate pass re-cut the blade from `fan.stl`, re-ran XFOIL and re-solved the strip equations with
  its own code. It reproduced both builds' numbers, confirmed the orientation of the sections (leading edge, suction
  side, camber) and judged build B the better founded, with build A confirming it within 7 % by a different route.
  A second pass re-ran XFOIL on 12 sections of each build with its own driver (97 % of the points came out
  identical), re-added the forces and found nothing tuned toward the simulation. The limits above are their
  corrections.

**What it would take to reach 435 CFM per impeller.** The same strip codes were asked how far the two unmeasured
inputs, the blade pitch and the speed, would have to move. Sections, chords and XFOIL data stay as they are.

| Change | Duct-like | Propeller in a hole | Free rotor |
|---|---|---|---|
| More pitch on the whole blade, 1250 RPM | reached, only just, at +22° (B) to +24° (A) | not reached: at most 275 CFM, at +16° | not reached: at most 205 CFM, at +10° |
| More pitch on the outer half only | not reached: 366–374 CFM at +40° at the tip | not reached: at most 276–281 CFM | not reached: at most 219–221 CFM |
| More speed, pitch as built | 2170–2260 RPM | 2510–2580 RPM | 2920–3000 RPM |
| Shaft power at that speed | 11–12 W | 24–25 W | 44–46 W |

- **A pitch error cannot explain the gap.** Moving 435 CFM through this opening takes 0.85 N of blade thrust in the
  duct-like case, 2.0 N as a propeller in a hole and 3.4 N as a free rotor. At 1250 RPM these blade sections give
  less than 1 N in balance at any pitch: more pitch helps at first, then the inner blade stalls and the flow falls
  again. Only the duct-like case gets there, with 22–24° more pitch on the whole blade. The blade would then stand
  at about 50° at mid-span instead of 28°, and its deepest section would reach about 47 mm along the axis instead
  of 28 mm. The photos fix the depth of the wheel far more closely than that.
- **Speed could.** 435 CFM needs about 2200–3000 RPM, depending on the housing, and 11–46 W at the shaft; each motor
  draws 32.5 W in all, so the free-rotor case is out. This agrees with the 2700–3100 RPM found from the simulation
  for the plain opening. These speeds are a plain scaling (flow with speed, power with speed cubed), because the
  XFOIL data stop at the Reynolds numbers of 1250 RPM.
- The strip codes give more thrust than the simulation on the outer blade, so these offsets and speeds are more
  likely too small than too large. Files: `analysis/xfoil_whatif_a/`, `analysis/xfoil_whatif_b/`.

Files: `analysis/xfoil_a/`, `analysis/xfoil_b/` (each with `report.md`, `results.json` and `run_all.py`),
`analysis/xfoil_summary/` (both side by side, and the figure) and `analysis/xfoil_review_method/`,
`analysis/xfoil_review_numbers/` (the reviews).

## How far to trust this

- **It is not a measurement.** Simulation and theory share the same CAD blade and the same idealised opening, so
  their agreement does not confirm the geometry. The three blade-theory codes also share one structure.
- **Housing: the largest unknown.** The simulated housings span 174–209 CFM per impeller counter-clockwise before
  grilles.
- **Speed.** 1250 RPM is not confirmed for this model. Listings of other nine-inch twin window fans give 1350, 2000
  and 2884 RPM on high (the first and the last seen only in search summaries). Measuring the speed of the real fan,
  with a tachometer or slow-motion video, would settle the largest open input.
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
- **Low against catalogue fans.** The computed flow is 65–75 % of a typical industrial catalogue fan of this size and
  about half of the certified 200 mm wall fans. It lies inside the range of consumer window and box fans whose rating
  method is known: scaled to this size and speed, three Air King models give 158–315 CFM per impeller as rated and
  112–222 CFM after correcting the 1999 thrust formula; this study gives 175–200. The reviewers put the low value down
  to the sharp-edged opening and the 8.9 mm gap, but even the simulated close-fitting duct stays below all 16
  industrial fans. The audit found no fault in the simulation, so the remaining explanations are the blade itself:
  either the real blade works harder than the CAD one (more pitch, above all on the outer third), or the fan really
  is a low-flow design.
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
| `analysis/research_windowfans/` | Ratings of 112 window, box, portable and small wall fans: `notes.md`, `fans.json`, `result.json` |
| `analysis/cfd/audit/` | Audit of the simulation setup: `README.md`, `result.json`, scripts `a01`–`a12`, logs of the two new runs |
| `analysis/flowviz/` | Air paths and the 3D view: `README.md`, `run_all.sh`, the page in `web/` |
| `analysis/xfoil_a/`, `analysis/xfoil_b/`, `analysis/xfoil_summary/` | The two XFOIL strip estimates and their comparison |
| `analysis/xfoil_review_method/`, `analysis/xfoil_review_numbers/` | Reviews of the XFOIL estimates |
| `analysis/xfoil_whatif_a/`, `analysis/xfoil_whatif_b/` | What pitch or speed 435 CFM per impeller would need |
| `analysis/flowviz_check_claims/`, `analysis/flowviz_check_page/` | Checks of the 3D view: its numbers against the solver's files, and the page itself |
| `deliverables/airflow/` | The four figures of the first study, made by `analysis/make_figures.py`, and the figures of the three later sections |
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
