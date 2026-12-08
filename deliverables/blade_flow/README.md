# Air past the blades: cross-sections with continuous streamlines

Flow past the blades on a cylinder at three radii, unrolled flat, as the blade sees it. Same flow simulation as the
rest of the project (OpenFOAM, 1250 rpm, 9 in opening in a wall), the six blade passages averaged into one.

| Radius | Where | Real direction | Other direction |
|---|---|---|---|
| 50 mm | near the hub, saw cut 6\|7 | `real_direction_r50.png` | `other_direction_r50.png` |
| 72.5 mm | middle of the blade, saw cut 4\|5 | `real_direction_r72.5.png` | `other_direction_r72.5.png` |
| 92 mm | outer blade, saw cut 2\|3 | `real_direction_r92.png` | `other_direction_r92.png` |

Real direction = counter-clockwise seen from the motor side. In every figure the air goes down the page and the blades
move left, so the relative air comes in from the upper left.

## How to read them

- **Lines:** paths of the air relative to the blade. They start a set amount of air apart, so lines crowding together
  means the air is speeding up, and lines spreading means it is slowing down.
- **A, B, C:** the first line above the blade (suction side), the middle of the passage, and the first line below the
  blade (pressure side).
- **Speed relative to the blade:** white means slow air, including separated air.
- **Pressure:** compared with the air arriving. Blue means suction, orange means pressure higher than the arriving air.
- **Energy lost:** ½ρ(ωr)² − (p + ½ρW²), compared with still room air. **White means Bernoulli holds** (nothing lost).
  Orange marks friction, separation and wakes. It is worked out point by point, so it does not depend on the lines.
- **Line plots:** pressure, ½ρW² and their sum along A, B and C, measured from where each line starts.
  - Where Bernoulli holds, pressure and ½ρW² trade against each other and the black sum stays flat.
  - A drop in the black line is energy lost.

## What they show

- **Real direction: a separation bubble behind the leading edge at every radius.**
  - Turning this way, the blade's sharp low edge leads. The air cannot follow it around the nose and lifts off the
    suction side.
  - It leaves a pocket of slow, recirculating air behind the nose: white in the speed map, with a strong low-pressure
    core. The pocket covers about the front quarter of the chord near the hub and about half at the outer blade. Its
    middle has lost about 35 Pa near the hub and 90–110 Pa further out.
  - Past the bubble the air reattaches and follows the rest of the blade.
- **Bernoulli holds outside the bubble.** The cleanest example is line A at mid-blade:
  - the pressure falls about 50 Pa at the nose while ½ρW² rises about 45 Pa, so through the nose the black line stays
    within a few Pa;
  - the losses sit in the bubble, the thin layer on the blade and the wake behind it.
- **The outer blade, real direction (r = 92 mm), gets air that has already lost energy.**
  - The air arrives about 20 Pa down, and more as it nears the blades.
  - Just upstream of the blade tips (r = 100–115 mm), air flows backwards out of the blade row over about a third of
    that region, swirling with the fan. It has lost about 45 Pa, and it mixes into the air coming in. That is why this
    map is orange upstream of the blades.
- **Other direction: no bubble.**
  - The flow stays attached. The loss is a thin layer on the blades plus the wake, and the rest of the passage is white.
  - At the outer blade, the air leaving has lost about 50 Pa: thick wakes plus mixing near the tips.

## Data

- `*_streamlines.csv`: every line, one row per point:
  - `line` and `mark` (A/B/C);
  - `x_mm`, `y_mm`: position as drawn;
  - `s_mm` = r·θ and `z_mm`: position in the fan's frame;
  - `W_ms`: speed relative to the blade, including the small radial part;
  - `p_Pa`: pressure, 0 = still room air;
  - `p0rel_Pa` = p + ½ρW²;
  - `loss_Pa`: energy lost compared with still room air.
- `*_field.npz`: the gridded field for one passage (`x_mm`, `y_mm`, `Wx`, `Wy`, `W`, `p`, `p0rel`, `loss`, `blade`). It
  is periodic in x, with the period given in `note`.
- `*_summary.json`: the arriving speed, the highest speed, the pressure range, the loss already in the arriving air,
  and the change in the black sum along A, B and C.

## Limits

- **These are 2D cuts of a 3D flow.** The air also moves in radius, about 5–10° off the cylinder. Over a 100–150 mm line
  that moves it 10–20 mm in radius, so a long line is not quite the same air from end to end.
  - Use the lines for directions and for where the air speeds up or slows down.
  - Use the energy-lost map to judge Bernoulli: it is exact at each point.
- **The simulation is coarse.** It uses a steady RANS model (k-ω SST with wall functions), a frozen rotor (MRF) and a
  smallest cell of 0.35 mm. The bubble's size and the boundary-layer losses are approximate; where they occur is more
  reliable.
- The impeller sits alone in a hole in a flat wall: no grille, housing or second fan.

## Running it

```bash
python3 analysis/blade_flow/extract.py ring_cw_h077 800
```

```bash
python3 analysis/blade_flow/slices.py
```

```bash
python3 analysis/blade_flow/slices.py --ccw
```

The first command turns the real-direction run into a VTK grid. The second makes the real-direction figures. The third
makes the other direction from `analysis/flowviz/work/grid.vtu`. Tools: OpenFOAM v1912, VTK 9.6 (cut and resample),
NumPy/SciPy (RK4 streamlines), Matplotlib.
