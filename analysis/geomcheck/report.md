# Geometry audit: blade sections and aerodynamic sign conventions

Working directory `analysis/geomcheck/`. Everything here is recomputed from `deliverables/fan.stl` by
`geomcheck.py`; the parametric model and `analysis/extract_sections.py` are not used.

## Result in short

- **`analysis/sections.json` is a faithful description of the delivered solid.** At its 18 radii the chord
  agrees with my own cut of `fan.stl` to +0.05 … +0.13 mm (+0.29 mm at the last station, r = 103.9 mm), the pitch
  to +0.02 … +0.10° (+0.32° at r = 103.9 mm) and the camber line to 0.001 chord or better (0.005 chord at
  r = 103.9 mm). Camber sign, position of the maximum, and "low edge = clockwise edge" agree at every radius.
  **Nothing exceeds the audit thresholds** (1 mm, 1°, 0.01 chord).
- **Which way it works.** The blade is hooked at its low edge and bulges toward +Z (convex face = +Z face,
  concave face = −Z face). The concave face is the pressure side only when the fan turns
  **counter-clockwise seen from +Z**; the high edge then leads and the air goes **toward −Z**
  (in at the closed hub face, out on the open, motor side of the cup).
- **Bladed annulus** 0.02988 m² (r = 39.99 … 105.40 mm), **hub-to-tip ratio 0.379**. The 228.6 mm ring opening
  minus the hub is 0.03602 m².
- **Geometric no-load flow at 1250 rpm, per impeller** (every section at zero lift, inviscid; an upper bound):

  | direction | air moves | best | low | high |
  |---|---|---|---|---|
  | CCW (seen from +Z) | −Z | 0.203 m³/s = 430 CFM | 0.182 m³/s = 386 CFM | 0.224 m³/s = 474 CFM |
  | CW | +Z | 0.120 m³/s = 254 CFM | 0.113 m³/s = 240 CFM | 0.127 m³/s = 269 CFM |
  | flat blades at the same pitch | either | 0.129 m³/s = 274 CFM | | |

  Low and high combine camber ±1 mm and pitch ±1°.
- **The published 870 CFM is 435 CFM per impeller, which equals the CCW no-load bound.** At that flow the
  blades do no work on the air, so a real free-delivery flow at 1250 rpm has to be below it in either direction.
  How far below is the job of the performance estimates, not of this audit.
- **Not verified here:** that the real part's camber has the sign and chordwise placement the CAD gives it.
  The repository's own notes rate the orientation of the sawn strips at 0.45–0.75 confidence. A check against
  the pen lines in photo 01 (section 4) supports the sign; it does not re-measure the amount.

## 1. Sections cut from `fan.stl` against `sections.json`

**Method.** Each triangle edge of `fan.stl` that crosses the cylinder r = r0 is intersected exactly (quadratic
in the edge parameter). The crossing points are chained into closed loops through shared edges; every radius
between hub and tip gives six loops of 280–570 points, one per blade. A loop is unrolled to (u = r·θ, z).
The camber line is the mid-line between the two faces. The rims are rounded, so the last 1.5 mm at each end
is continued by a quadratic fitted to the adjacent 4 mm, and the chord ends are where that continuation leaves
the loop. This matches the definition in `sections.json` (mid-surface clipped by the outline); taking the two
farthest points of the loop instead would lengthen the chord by up to 0.3 mm. Pitch is the chord angle above
the plane of rotation, x_c runs from the low-z edge to the high-z edge, and y_c is positive on the +Z side.

**Checks on the method.** The six blades of `fan.stl` give the same section to 0.009 mm in chord, 0.02° in
pitch and 0.0002 chord in camber. `cad_model/blade.stl` gives the same section as the matching blade of
`fan.stl` (0.006 mm, 0.02°, 0.0003 chord).

**Comparison at the 18 radii of `sections.json`** (no interpolation; also in `compare_sections.csv`):

| r (mm) | chord STL / json (mm) | Δ chord (mm) | pitch STL / json (°) | Δ pitch (°) | max camber STL (at x_c) | max camber json (at x_c) | max abs Δ camber (chord) | low edge STL / json | thickness STL / json (mm) |
|---|---|---|---|---|---|---|---|---|---|
| 41.88 | 38.63 / 38.53 | +0.10 | 35.82 / 35.77 | +0.05 | -0.0513 (0.750) | -0.0510 (0.750) | 0.0003 | cw / cw | 2.11 / 1.99 |
| 45.53 | 41.00 / 40.91 | +0.10 | 35.14 / 35.05 | +0.09 | -0.0414 (0.775) | -0.0405 (0.775) | 0.0009 | cw / cw | 2.10 / 1.97 |
| 49.18 | 43.16 / 43.06 | +0.09 | 34.28 / 34.23 | +0.05 | +0.0386 (0.225) | +0.0386 (0.225) | 0.0004 | cw / cw | 2.08 / 1.94 |
| 52.82 | 45.38 / 45.30 | +0.08 | 33.42 / 33.38 | +0.04 | +0.0466 (0.225) | +0.0467 (0.250) | 0.0003 | cw / cw | 2.06 / 1.92 |
| 56.47 | 47.72 / 47.62 | +0.10 | 32.66 / 32.58 | +0.08 | +0.0554 (0.250) | +0.0552 (0.250) | 0.0006 | cw / cw | 2.03 / 1.90 |
| 60.12 | 50.08 / 50.01 | +0.07 | 32.02 / 31.95 | +0.07 | +0.0650 (0.275) | +0.0651 (0.250) | 0.0005 | cw / cw | 2.00 / 1.88 |
| 63.76 | 52.28 / 52.22 | +0.05 | 31.40 / 31.31 | +0.09 | +0.0749 (0.275) | +0.0743 (0.275) | 0.0007 | cw / cw | 1.98 / 1.85 |
| 67.41 | 54.21 / 54.09 | +0.12 | 30.63 / 30.54 | +0.10 | +0.0822 (0.275) | +0.0819 (0.275) | 0.0005 | cw / cw | 1.95 / 1.83 |
| 71.06 | 55.99 / 55.90 | +0.09 | 29.72 / 29.68 | +0.04 | +0.0882 (0.275) | +0.0881 (0.275) | 0.0003 | cw / cw | 1.92 / 1.81 |
| 74.70 | 57.73 / 57.67 | +0.06 | 28.88 / 28.83 | +0.04 | +0.0947 (0.275) | +0.0949 (0.275) | 0.0003 | cw / cw | 1.87 / 1.79 |
| 78.35 | 59.28 / 59.18 | +0.10 | 27.92 / 27.85 | +0.07 | +0.1016 (0.275) | +0.1014 (0.275) | 0.0004 | cw / cw | 1.82 / 1.77 |
| 82.00 | 60.32 / 60.19 | +0.13 | 26.67 / 26.63 | +0.04 | +0.1076 (0.300) | +0.1075 (0.300) | 0.0003 | cw / cw | 1.76 / 1.74 |
| 85.64 | 60.30 / 60.20 | +0.10 | 24.99 / 24.95 | +0.04 | +0.1116 (0.300) | +0.1114 (0.300) | 0.0003 | cw / cw | 1.70 / 1.72 |
| 89.29 | 58.61 / 58.52 | +0.09 | 22.57 / 22.55 | +0.02 | +0.1109 (0.300) | +0.1109 (0.300) | 0.0005 | cw / cw | 1.67 / 1.70 |
| 92.94 | 54.96 / 54.85 | +0.11 | 19.30 / 19.27 | +0.03 | +0.1040 (0.300) | +0.1042 (0.300) | 0.0005 | cw / cw | 1.63 / 1.68 |
| 96.58 | 49.52 / 49.45 | +0.08 | 15.14 / 15.10 | +0.04 | +0.0910 (0.300) | +0.0910 (0.300) | 0.0005 | cw / cw | 1.63 / 1.65 |
| 100.23 | 41.65 / 41.54 | +0.11 | 10.10 / 10.06 | +0.03 | +0.0732 (0.325) | +0.0732 (0.325) | 0.0004 | cw / cw | 1.62 / 1.63 |
| 103.88 | 26.82 / 26.54 | +0.29 | 4.07 / 3.75 | +0.32 | +0.0421 (0.325) | +0.0444 (0.350) | 0.0050 | cw / cw | 1.61 / 1.61 |

![differences](fig_differences.png)

![sections](fig_sections.png)

**Round radii, with the json interpolated in r** (cubic spline). This checks that nothing odd sits between
the json stations:

| r (mm) | chord STL (mm) | json interpolated (mm) | Δ chord (mm) | pitch STL (°) | Δ pitch (°) | max camber STL (at x_c) | max abs Δ camber (chord) |
|---|---|---|---|---|---|---|---|
| 45.0 | 40.71 | 40.59 | +0.12 | 35.23 | +0.07 | -0.0424 (0.775) | 0.0007 |
| 53.0 | 45.49 | 45.41 | +0.08 | 33.38 | +0.04 | +0.0471 (0.225) | 0.0002 |
| 61.0 | 50.64 | 50.57 | +0.07 | 31.84 | +0.04 | +0.0673 (0.275) | 0.0004 |
| 69.0 | 55.00 | 54.88 | +0.12 | 30.24 | +0.07 | +0.0850 (0.275) | 0.0004 |
| 77.0 | 58.74 | 58.67 | +0.07 | 28.30 | +0.06 | +0.0995 (0.275) | 0.0005 |
| 85.0 | 60.41 | 60.30 | +0.11 | 25.32 | +0.03 | +0.1112 (0.300) | 0.0003 |
| 93.0 | 54.88 | 54.78 | +0.11 | 19.24 | +0.03 | +0.1038 (0.300) | 0.0004 |
| 99.0 | 44.71 | 44.73 | -0.02 | 11.89 | +0.01 | +0.0793 (0.300) | 0.0009 |
| 102.0 | 36.15 | 35.49 | +0.66 | 7.24 | +0.05 | +0.0612 (0.325) | 0.0008 |

**Findings.**

1. No discrepancy above 1 mm, 1° or 0.01 chord at any radius.
2. The STL chord is longer by a steady 0.05–0.13 mm. That is the size of the rim detail and of no consequence.
3. The last json station (r = 103.88 mm, 1.5 mm inside the tip) is the weakest: +0.29 mm, +0.32°, 0.005 chord.
   The cylinder grazes the rounded tip outline there, so the section depends on the rim rounding.
4. **Tip interpolation, not an error in the json but a trap for its users.** The chord falls from 41.6 mm at
   r = 100.2 to 26.8 mm at 103.9 and 14 mm at 104.8 mm, and the json has two stations in that range. A spline
   through the json is 0.66 mm short at r = 102 mm. The outer 5.4 mm (r > 100 mm) holds 11.7 % of the bladed
   annulus area. `noload_table.csv` lists the STL sections every 2 mm.
5. **Thickness.** The json value is the nominal wall (2.0 mm at the root to 1.6 mm at the tip, linear in r).
   Measured along the surface normal the STL wall is 2.00 → 1.61 mm, within 0.04 mm of the json. Seen in a
   cylinder cut the section is about 0.1 mm thicker inboard, because the blade surface is inclined to the
   radial direction there (radial component of the normal ≈ 0.3 for r < 72 mm).

| r (mm) | thickness along the surface normal (mm) | thickness in the cylinder cut (mm) | json nominal (mm) |
|---|---|---|---|
| 41.9 | 2.00 | 2.11 | 1.99 |
| 45.5 | 1.99 | 2.10 | 1.97 |
| 49.2 | 1.98 | 2.08 | 1.94 |
| 52.8 | 1.96 | 2.06 | 1.92 |
| 56.5 | 1.94 | 2.03 | 1.90 |
| 60.1 | 1.91 | 2.00 | 1.88 |
| 63.8 | 1.88 | 1.98 | 1.85 |
| 67.4 | 1.86 | 1.95 | 1.83 |
| 71.1 | 1.82 | 1.92 | 1.81 |
| 78.4 | 1.76 | 1.82 | 1.77 |
| 82.0 | 1.73 | 1.76 | 1.74 |
| 85.6 | 1.70 | 1.70 | 1.72 |
| 89.3 | 1.67 | 1.67 | 1.70 |
| 92.9 | 1.65 | 1.63 | 1.68 |
| 96.6 | 1.62 | 1.63 | 1.65 |
| 100.2 | 1.61 | 1.62 | 1.63 |
| 103.9 | 1.61 | 1.61 | 1.61 |

**Main dimensions measured on the meshes.** Hub outer radius 39.63 mm (z = −4) to 40.09 mm (z = −26.6);
39.99 mm at mid-height of the root attachment, used as the hub radius. Tip radius 105.40 mm. The blades reach
from z = −34.40 to −1.40 mm, so they hang 7.4 mm below the hub rim (z = −27.04 mm).

## 2. Aerodynamic reading

### The section, in words

Unroll a cylinder section and look at it from outside the fan, +Z up and u = r·θ to the right
(u increases counter-clockwise seen from +Z):

```
  +Z (closed hub face)
   ^
   |                                         _.o  high-z edge = counter-clockwise end
   |                               _.--''''''        (locally near the chord angle)
   |                 _.--'''''''''
   |             .-'       <- +Z face, convex: looks up and toward -u
   |           .'
   |          /            <- -Z face, concave: looks down and toward +u
   |         /
   |        o  low-z edge = clockwise end (hooked: 23-33 deg steeper than the chord)
   +-----------------------------------------------> u  (counter-clockwise seen from +Z)
```

The chord rises from the low (clockwise) edge to the high (counter-clockwise) edge at the pitch angle β.
From mid-span outward the camber line leaves the low edge 23–33° steeper than the chord (mean over the
first 10 % of chord), reaches its largest offset (7–11 % of chord, toward +Z) 27–33 % of the chord from the
low edge, and stays within 3 % of chord of the chord line from 70 % on. The outer sections therefore look
like a flat plate with a 30 %-chord flap bent toward −Z at the low edge. Toward the hub the hump shrinks and
a reverse lobe grows near the high edge; inboard of r ≈ 48 mm the reverse lobe is the larger one
(+2 to +3 % near the low edge, −4 to −5 % near the high edge).

### Velocity triangle

U = ωr is the blade speed, v the axial speed of the air, W the air velocity relative to the blade,
φ = atan(v / U) the angle of W to the plane of rotation and α = β − φ the angle of attack.

| | CCW seen from +Z | CW seen from +Z |
|---|---|---|
| Blade velocity (u, z) | (+U, 0) | (−U, 0) |
| Leading edge | high-z edge (counter-clockwise end) | low-z edge (clockwise end) |
| Trailing edge | low-z edge | high-z edge |
| Face that pushes the air (outward normal has a component along the motion) | −Z face, normal (+sin β, −cos β) | +Z face, normal (−sin β, +cos β) |
| Air is driven | toward −Z, with swirl in +u | toward +Z, with swirl in −u |
| Air velocity, relative velocity W | (0, −v), W = (−U, −v) | (0, +v), W = (+U, +v) |
| Lift on the blade (⟂ W, toward the suction side) | (−sin φ, +cos φ): thrust on the rotor toward +Z | (+sin φ, −cos φ): thrust on the rotor toward −Z |
| Pressure side | −Z face = concave face | +Z face = convex face |
| Suction side | +Z face = convex face | −Z face = concave face |
| Camber as an airfoil (x from the leading edge, y toward the suction side) | positive, maximum 70 % of chord from the leading edge (aft-loaded, flap-like) | negative, maximum 30 % of chord from the leading edge, with a nearly straight rear half |
| Thin-airfoil zero-lift angle, r = 64 … 96 mm | −11° … −17° (cascade −10° … −13.5°) | −0.5° … +3.5° (cascade +0.2° … +3.7°) |
| Leading-edge metal angle against the inflow (r = 80 mm, v = 5 m/s, φ = 25.5°) | 29.8°: 4° of incidence | 59.5°: 34° of incidence |
| Does the camber help? | **Yes.** It adds 9–13.5° of effective pitch over the outer two thirds of the span and turns the flow toward axial at the trailing edge | **No**, outboard of r ≈ 64 mm it removes up to 3.7° of effective pitch and the hooked leading edge meets the flow 30–35° off. Inboard of 64 mm the S-shape helps a little (α0 = −8° at the hub) |
| No-load flow (section 3) | 0.203 m³/s = 430 CFM | 0.120 m³/s = 254 CFM |

Worked example at r = 80 mm (U = 10.47 m/s, β = 27.4°) with v = 5 m/s: φ = 25.5°, α = +1.9° in both directions.
CCW: α − α0 = 1.9 + 13.1 = 15.0°, the section lifts strongly. CW: α − α0 = 1.9 − 3.0 = −1.1°, the section is
already past zero lift.

**Favoured direction: CCW seen from +Z, high edge leading, air toward −Z.** Seen from the motor side the
same rotation is clockwise. The convex side of the camber faces +Z, which is the upstream (suction) side in
this direction. CW still pumps, toward +Z, because the pitch dominates, but with about 60 % of the CCW
no-load flow and with the leading edge badly misaligned.

## 3. Annulus, solidity and the geometric no-load velocity

| quantity | value |
|---|---|
| Hub radius (mid-height of the blade roots) | 39.99 mm |
| Tip radius | 105.40 mm |
| Hub-to-tip ratio | 0.379 |
| Bladed annulus area π (r_tip² − r_hub²) | 0.02988 m² |
| Disc area π r_tip² | 0.03490 m² |
| Ring opening (Ø 228.6 mm) minus hub | 0.03602 m², 1.205 × the bladed annulus |
| Radial tip gap in the ring | 8.9 mm, 8.4 % of the tip radius |
| Tip speed at 1250 rpm | 13.80 m/s |
| Solidity 6 c / (2 π r) | 0.85–0.88 at the hub, 0.80 at r = 60, 0.71 at 80, 0.58 at 92, 0.40 at 100, 0.24 at 104 mm; area mean 0.64 |
| Chord Reynolds number at v = 5 m/s | 18 000 at the hub, 50 000 at r = 88 mm, 25 000 at r = 104 mm |

**No-load velocity.** A section carries no lift when the relative flow runs along its zero-lift direction,
at the angle φ0 = β − α0 to the plane of rotation. The axial speed at which that happens is
v0 = ω r tan(β − α0). Above v0 the section takes energy out of the air. α0 is computed three ways from the
camber lines cut from the STL:

- **thin**: the thin-airfoil integral α0 = −(1/π) ∫ (dy/dx)(cos θ − 1) dθ, isolated and linear;
- **isolated**: lumped vortices on the true camber line (160 panels, ¼–¾ rule), no small-angle assumption;
- **cascade**: the same with the periodic kernel for six blades at the true spacing 2πr/6. The zero-lift
  direction is the onset direction for which the total circulation vanishes.

The lumped-vortex code reproduces α0 = −2 h/c for a parabolic arc to 0.02°, returns the plate direction for a
flat-plate cascade, and tends to the trailing-edge tangent at high solidity. For CW the x axis starts at the
low edge and the camber counts as negative; for CCW it starts at the high edge and counts as positive.

| r (mm) | U (m/s) | chord (mm) | solidity | pitch (°) | camber (mm) | v pitch only (m/s) | CCW α0 thin / cascade (°) | CCW v0 thin / cascade (m/s) | CW α0 thin / cascade (°) | CW v0 thin / cascade (m/s) |
|---|---|---|---|---|---|---|---|---|---|---|
| 41.0 | 5.37 | 36.6 | 0.852 | 35.5 | -1.9 | 3.83 | -1.5 / -1.1 | 4.04 / 3.98 | -8.9 / -8.4 | 5.26 / 5.17 |
| 44.0 | 5.76 | 40.2 | 0.872 | 35.5 | -1.8 | 4.10 | -3.4 / -2.9 | 4.63 / 4.56 | -6.7 / -6.3 | 5.21 / 5.14 |
| 48.0 | 6.28 | 42.4 | 0.844 | 34.6 | +1.6 | 4.33 | -5.4 / -4.8 | 5.27 / 5.17 | -5.1 / -4.5 | 5.21 / 5.11 |
| 52.0 | 6.81 | 44.9 | 0.824 | 33.6 | +2.0 | 4.53 | -6.7 / -6.0 | 5.77 / 5.64 | -3.9 / -3.3 | 5.23 / 5.11 |
| 56.0 | 7.33 | 47.4 | 0.808 | 32.8 | +2.6 | 4.72 | -8.0 / -7.2 | 6.33 / 6.14 | -2.8 / -2.1 | 5.24 / 5.11 |
| 60.0 | 7.85 | 50.0 | 0.796 | 32.0 | +3.2 | 4.92 | -9.7 / -8.6 | 7.01 / 6.75 | -1.6 / -0.9 | 5.23 / 5.09 |
| 64.0 | 8.38 | 52.4 | 0.782 | 31.4 | +4.0 | 5.11 | -11.3 / -10.0 | 7.72 / 7.38 | -0.5 / +0.2 | 5.20 / 5.06 |
| 68.0 | 8.90 | 54.5 | 0.765 | 30.5 | +4.5 | 5.24 | -12.4 / -10.8 | 8.28 / 7.83 | +0.3 / +1.0 | 5.19 / 5.04 |
| 72.0 | 9.42 | 56.4 | 0.749 | 29.5 | +5.1 | 5.34 | -13.3 / -11.4 | 8.73 / 8.18 | +1.0 / +1.6 | 5.13 / 4.99 |
| 76.0 | 9.95 | 58.3 | 0.733 | 28.6 | +5.7 | 5.42 | -14.6 / -12.3 | 9.32 / 8.62 | +1.7 / +2.3 | 5.04 / 4.91 |
| 80.0 | 10.47 | 59.8 | 0.714 | 27.4 | +6.2 | 5.43 | -15.7 / -13.1 | 9.80 / 8.93 | +2.4 / +3.0 | 4.87 / 4.76 |
| 84.0 | 11.00 | 60.5 | 0.688 | 25.8 | +6.7 | 5.32 | -16.5 / -13.5 | 10.02 / 9.01 | +3.1 / +3.5 | 4.61 / 4.52 |
| 88.0 | 11.52 | 59.4 | 0.645 | 23.5 | +6.6 | 5.02 | -16.7 / -13.5 | 9.77 / 8.70 | +3.5 / +3.7 | 4.21 / 4.16 |
| 92.0 | 12.04 | 56.1 | 0.582 | 20.2 | +6.0 | 4.44 | -15.7 / -12.7 | 8.72 / 7.80 | +3.4 / +3.5 | 3.64 / 3.62 |
| 96.0 | 12.57 | 50.5 | 0.503 | 15.9 | +4.7 | 3.58 | -13.9 / -11.6 | 7.19 / 6.52 | +3.1 / +3.1 | 2.86 / 2.86 |
| 100.0 | 13.09 | 42.3 | 0.404 | 10.4 | +3.2 | 2.41 | -11.0 / -9.6 | 5.13 / 4.78 | +3.0 / +2.9 | 1.72 / 1.74 |
| 102.0 | 13.35 | 36.1 | 0.338 | 7.2 | +2.2 | 1.70 | -8.9 / -8.1 | 3.87 / 3.67 | +2.9 / +2.8 | 1.02 / 1.03 |
| 104.0 | 13.61 | 25.8 | 0.237 | 3.8 | +1.1 | 0.91 | -5.8 / -5.5 | 2.31 / 2.24 | +2.5 / +2.5 | 0.32 / 0.32 |
| 104.8 | 13.72 | 14.3 | 0.131 | 3.7 | +0.4 | 0.89 | -3.6 / -3.5 | 1.76 / 1.74 | +2.4 / +2.4 | 0.31 / 0.31 |

"Camber" is the largest mid-line offset, + toward +Z. `noload_table.csv` has every 2 mm, the isolated value,
the edge metal angles and the ±1 mm, ±1° variants.

![no-load velocity](fig_noload.png)

**Integrated over the bladed annulus** (end values held to the hub and to the tip):

| no-load flow through the bladed annulus | Q (m³/s) | Q (CFM) | mean axial velocity (m/s) |
|---|---|---|---|
| pitch only (flat blades), either direction | 0.129 | 274 | 4.33 |
| CCW, thin-airfoil zero-lift angle (isolated, linear) | 0.219 | 464 | 7.32 |
| CCW, lumped vortex on the true camber line, isolated | 0.211 | 447 | 7.06 |
| **CCW, same as a cascade at the true spacing (best)** | 0.203 | 430 | 6.80 |
| CCW, cascade, camber +1 mm / −1 mm | 0.222 / 0.184 | 470 / 390 | 7.43 / 6.16 |
| CCW, cascade, pitch +1° / −1° | 0.212 / 0.194 | 449 / 412 | 7.10 / 6.51 |
| CW, thin-airfoil zero-lift angle (isolated, linear) | 0.122 | 259 | 4.09 |
| CW, lumped vortex on the true camber line, isolated | 0.122 | 259 | 4.09 |
| **CW, same as a cascade at the true spacing (best)** | 0.120 | 254 | 4.02 |
| CW, cascade, camber +1 mm / −1 mm | 0.118 / 0.122 | 250 / 258 | 3.95 / 4.08 |
| CW, cascade, pitch +1° / −1° | 0.127 / 0.114 | 268 / 241 | 4.24 / 3.80 |

**How to read the bound.**

- Best estimate of the bound: the cascade value. Low and high: camber ±1 mm (scaled shape; ±0.019 m³/s for
  CCW, ±0.002 m³/s for CW) and pitch ±1° (±0.009 and ±0.006 m³/s), added in quadrature.
- It is a bound on the flow through the bladed annulus. In the "ring" case the 8.9 mm gap adds 20 % of area
  with no blade acting on it. I did not estimate the flow there; it can be entrained forward or leak back.
- It is inviscid. A 30 %-chord hook of 25–35° at a chord Reynolds number of 2–5 × 10⁴ will not deliver the full
  thin-airfoil zero-lift shift. The real CCW no-load flow therefore lies between the flat-blade value
  (274 CFM) and 430 CFM. Where exactly was not determined here.
- 435 CFM per impeller (half of the published 870 CFM) needs a mean axial speed of 6.87 m/s through the
  bladed annulus, against 6.80 m/s at CCW no-load and 4.02 m/s at CW no-load.

## 4. What rests on the photos, and a plausibility check of the camber sign

The comparison in section 1 shows that the json describes the CAD. It cannot show that the CAD has the real
part's camber. `HANDOFF.md` (section 7) and `reports/profiles_10+11.json` state that the sawn-strip close-ups
fix the section shape but that "which end is which, and which face is convex" carry confidences of 0.45–0.75.
The favoured direction above depends on exactly that sign.

One piece of evidence is independent of the strips. In photo 01 the blade with six pen lines points at the
camera, which looks down at 29° from the axis, so a point raised toward +Z moves up in the image. An earlier
step traced the lines (`work/scene01/blades.json`). Each trace bows upward at 10–30 % from the low-edge end
and, on the inner lines, downward at 70 %:

| pen line | bow of the traced line in photo 01 at 10 / 30 / 50 / 70 / 90 % from the low edge (px, + = up in the image) | camber of the CAD along the same line (mm, + = toward +Z) | radius at mid-line (mm) |
|---|---|---|---|
| 1 | +1.6 / +2.2 / -0.6 / -3.3 / -1.9 | +0.7 / +0.3 / -1.0 / -1.9 / -1.2 | 47 |
| 2 | +2.0 / +2.1 / +0.1 / -1.5 / +0.1 | +0.9 / +0.6 / -0.8 / -1.8 / -1.0 | 59 |
| 3 | +2.9 / +1.8 / -0.7 / -2.8 / -0.6 | +1.5 / +2.0 / +0.5 / -1.2 / -1.0 | 69 |
| 4 | +2.1 / +3.2 / +0.2 / -0.4 / -0.8 | +2.8 / +4.0 / +2.2 / -0.2 / -0.5 | 78 |
| 5 | +2.5 / +3.9 / +1.9 / -0.1 / -0.6 | +2.4 / +3.7 / +2.4 / +0.5 / -0.3 | 88 |
| 6 | +1.3 / +1.1 / -0.6 / -1.9 / -1.4 | +1.0 / +1.8 / +1.4 / +0.5 / -0.1 | 98 |

A line drawn straight across the blade shows an upward bow only if the surface bulges toward +Z there. A line
drawn as an arc about the hub would bow the other way (by about 11 px on the outer lines), which would call
for more +Z camber, not less. A freehand line that strays about 1 mm toward the hub one third of the way
along would mimic the bow without any camber, but the same pattern on all six lines makes that unlikely.
So the sign (bulge toward +Z near the low edge, reverse lobe near the high edge inboard) is supported by
photo 01. The amount is not tested: the right-hand column is the CAD, which was fitted to these same traces
on the assumption of straight lines. The ruler lettering in photo 01 reads normally, so the photo is not
mirrored.

The handedness (counter-clockwise edge = high edge) I verified on the STL only. If the real part were the
mirror image, the labels CCW and CW would swap and everything else would stand: the high edge has to lead for
the concave face to be the pressure side.

## 5. Not determined

- The real direction of rotation and of airflow.
- The real zero-lift angle with viscous effects; all α0 here are inviscid.
- Flow, power and thrust at free delivery. This audit gives the no-load bound only.
- The flow through the tip gap of the ring.
- The camber amount independently of the earlier fit (±1 mm is taken as given).

## Files

| file | content |
|---|---|
| `geomcheck.py` | slicing, section analysis, zero-lift directions, bound; run `python3 analysis/geomcheck/geomcheck.py` (8 s) |
| `tables_plots.py` | tables and figures, called by `geomcheck.py` |
| `penline_check.py` | pen lines of photo 01 against the CAD |
| `compare_sections.csv` | STL against `sections.json`, 18 radii |
| `sections_from_stl.json` | my sections in the conventions of `sections.json` |
| `noload_table.csv` | 34 radii: chord, pitch, solidity, camber, edge angles, α0 and v0 for both directions |
| `geomcheck_results.json`, `penline_check.json` | all numbers |
| `tables.md` | the tables of this report as written by the script |
| `fig_sections.png`, `fig_differences.png`, `fig_noload.png` | figures |
