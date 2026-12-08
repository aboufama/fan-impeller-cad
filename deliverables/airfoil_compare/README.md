# Our blade vs a normal airfoil

The real fan turns **counter-clockwise seen from the motor side** (clockwise seen from the closed hub face). The first two
sections are for that direction. The blade's curve is shaped for the other direction, so the same tests for that
direction are at the end.

## Airflow: the whole fan with normal-airfoil blades

Three fans in the same flow simulation (OpenFOAM, one impeller at 1250 rpm in a 9 in opening in a wall). The blade
outline, chord, pitch and twist are the same in all three; only the cross-section changes. Each "normal" blade puts a
NACA airfoil on the as-built chord line at every radius, with its nose on the edge that leads in the real direction.
That makes it 12 % thick (5–7 mm) instead of the 2 mm plate.

| Blade | Airflow | Thrust | Motor power | Airflow per watt | Plastic in the impeller |
|---|---|---|---|---|---|
| Our blade (thin, curved) | **176 CFM** | 0.16 N | 1.93 W | 91 CFM/W | 64 cm³ |
| NACA 4412 (normal airfoil, 4 % camber) | **142 CFM** | 0.36 N | 1.94 W | 73 CFM/W | 116 cm³ |
| NACA 8412 (normal airfoil, 8 % camber) | **152 CFM** | 0.41 N | 2.37 W | 64 CFM/W | 116 cm³ |

- **Through the opening, our blade moves the most air for the least power.** To match its 176 CFM, the NACA fans would
  have to spin faster and draw about 3.7 W (fan laws: airflow ∝ rpm, power ∝ rpm³).
- **But the air does not carry.** Turning this way, our blade sends the air out in a wide cone, about 45° off the axis, and
  some air flows back toward the hub along the middle (`where_the_air_goes.png`). Its thrust is less than half that of
  the normal-airfoil blades, which throw a straight jet.
- **Why:** turning this way, our blade is curved the wrong way over most of its span (see the XFOIL section). The NACA
  blades were built with their noses leading in this direction.
- Graphs: `airflow_vs_naca_real_direction.png` (airflow) and `where_the_air_goes.png` (slice through the axis).
  Numbers: `airflow_results_real_direction.json`. Fans: `fan_naca4412_real_direction.stl`,
  `fan_naca8412_real_direction.stl` (mm, same frame as `../fan.stl`).
- The NACA runs converged (airflow changed by 0.02 % over the last 200 iterations). Ours varies by 1.7 %, and a finer mesh
  gives the same result (178 CFM, 0.15 N).

## Lift and drag of one section in XFOIL

Two of the saw-cut sections, turned to face the real direction (files in `../xfoil_dat/clockwise/`), against a NACA 4412
of the same chord. XFOIL 6.99 at the fan's Reynolds number for that cut, Ncrit 5, 160 panel nodes, −6° to 16° in 0.5°
steps. Every angle converged except two on cut 4|5.

| | Cut 6\|7, near the hub (S-shaped) | NACA 4412 | Cut 4\|5, mid-blade | NACA 4412 |
|---|---|---|---|---|
| Chord, Reynolds number | 43.6 mm, 20 424 | same | 56.9 mm, 36 616 | same |
| Thickness | 4.8 % | 12 % | 3.4 % | 12 % |
| Best lift ÷ drag | **13.3** at 3.5° | **9.3** at 7° | **3.9** at 7° | **21.7** at 9.5° |
| Lift coefficient at 4° | 0.77 | 0.46 | 0.25 | 0.66 |
| Lowest drag coefficient | 0.046 | 0.038 | 0.060 | 0.030 |
| Highest lift coefficient (−6° to 16°) | 0.99 | 0.92 | 0.73 | 1.13 |

- **Mid-blade, the normal airfoil wins by far.** Turned this way, the mid-blade cut is curved the wrong way. Its best
  lift ÷ drag is 3.9 against 21.7.
- **Near the hub, our S-shaped cut wins.** Turned around, the front half of the S curves the right way. Its best lift ÷ drag
  is 13.3 against 9.3.
- Graphs: `midblade_cut_vs_naca4412_real_direction.png`, `s_cut_vs_naca4412_real_direction.png`. Numbers:
  `results_real_direction.json`.

## The other direction (clockwise seen from the motor side)

This is the direction the blade's curve is shaped for. All the files without `_real_direction` in their names are for
this direction, with the NACA noses leading this way.

| Blade | Airflow | Thrust | Motor power | Airflow per watt |
|---|---|---|---|---|
| Our blade | **174 CFM** | 0.43 N | 2.80 W | 62 CFM/W |
| NACA 4412 | **161 CFM** | 0.41 N | 2.24 W | 72 CFM/W |
| NACA 8412 | **173 CFM** | 0.44 N | 2.75 W | 63 CFM/W |

| XFOIL | Cut 6\|7 | NACA 4412 | Cut 4\|5 | NACA 4412 |
|---|---|---|---|---|
| Best lift ÷ drag | 6.6 at 3° | 9.3 at 7° | 11.6 at 1.5° | 21.7 at 9.5° |
| Lift coefficient at 4° | 0.44 | 0.46 | 0.90 | 0.66 |

- All three fans throw a straight jet this way (`where_the_air_goes_other_direction.png`), and the NACA 8412, about as
  curved as our blade, moves the same air (173 against 174 CFM, inside the 1.5 % mesh uncertainty).
- The airfoil blades need about 80 % more plastic. A thin curved plate gets the same airflow from 2 mm of plastic, which
  is lighter, cheaper and easier to mould.
- Files: `airflow_vs_naca.png`, `airflow_results.json`, `fan_naca4412.stl`, `fan_naca8412.stl`,
  `s_cut_vs_naca4412.png`, `midblade_cut_vs_naca4412.png`, `results.json`.

## Limits

- XFOIL is least reliable at Reynolds numbers this low. Wind-tunnel tests in this range have found thin cambered plates
  doing as well as thick airfoils or better (for example Laitone 1997 and Mueller 1999). XFOIL numbers are 2D, for one
  section each.
- The flow simulation has the impeller alone in a hole in a flat wall: no grille, housing or second fan. The grille
  and housing can change how the air leaves, which matters most for the wide cone in the real direction.

## Running it yourself

```bash
cd deliverables/airfoil_compare
xfoil << 'EOF'
LOAD naca4412.dat
PANE
OPER
VPAR
N 5

VISC 20424
ITER 200
PACC
polar_naca4412_re20424.txt

ASEQ -6 16 0.5

QUIT
EOF
```

Use `VISC 36616` for the mid-blade comparison. The blade cuts are in `../xfoil_dat/clockwise/` (real direction) and
`../xfoil_dat/cad_sharp_te/` (other direction), `cut_6-7.dat` and `cut_4-5.dat`, and run the same way.

Scripts: `analysis/naca_blade/` (`make_naca_fan.py [--cw]`, `run_cfd.sh`, `run_cfd_rot.sh`, `compare.py [--cw]`,
`jet_figure.py [--ccw]`), `analysis/airfoil_compare/` (`run_polars.py [--cw]`, `figures.py [--cw]`),
`analysis/xfoil_dat/cw_cuts.py`. Here `--cw` means clockwise seen from the closed hub face, the real direction.
