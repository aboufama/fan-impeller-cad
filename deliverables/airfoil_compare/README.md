# Our blade vs a normal airfoil

## Airflow: the whole fan with normal-airfoil blades

Three fans were run in the same flow simulation as the as-built fan (OpenFOAM, one impeller at 1250 rpm in a 9 in
opening). The blade outline, chord, pitch and twist are the same in all three; only the cross-section changes. Each
"normal" blade puts a NACA airfoil on the as-built chord line at every radius, so it is 12 % thick (5–7 mm) instead of
the 2 mm plate.

| Blade | Airflow | Thrust | Motor power | Airflow per watt | Plastic in the impeller |
|---|---|---|---|---|---|
| Our blade (thin, curved) | **174 CFM** | 0.43 N | 2.80 W | 62 CFM/W | 64 cm³ |
| NACA 4412 (normal airfoil, 4 % camber) | **161 CFM** | 0.41 N | 2.24 W | 72 CFM/W | 115 cm³ |
| NACA 8412 (normal airfoil, 8 % camber, about as curved as ours) | **173 CFM** | 0.44 N | 2.75 W | 63 CFM/W | 115 cm³ |

- **A normal airfoil with the same curve moves the same air.** 173 against 174 CFM is inside the simulation's
  mesh uncertainty, which is about 1.5 % for this fan.
- **The curve sets the airflow, not the thickness.** The flatter NACA 4412 turns the air less, so it moves 7 % less
  air and draws 20 % less power. Its higher airflow per watt comes from running at lower flow. Sped up to move
  174 CFM, it would draw about the same 2.8 W as ours (fan laws: airflow ∝ rpm, power ∝ rpm³).
- **The thin blade gets the same airflow from 2 mm of plastic.** The airfoil blades need about 80 % more plastic in
  the whole impeller. A thin curved plate is lighter, cheaper and easier to mould, which is a likely reason fans
  use it.
- `airflow_vs_naca.png` is the graph, `airflow_results.json` has the numbers, and `fan_naca4412.stl` /
  `fan_naca8412.stl` are the two airfoil-blade fans (mm, same frame as `../fan.stl`). All three runs converged: the
  airflow changed by less than 0.2 % over the last 200 iterations.
- The blade's leading and trailing edges and tip keep their 0.6 mm rounds, and the root blends into the hub between
  r = 39.9 and 46 mm as in the as-built blade. Scripts: `analysis/naca_blade/` (`make_naca_fan.py`, `run_cfd.sh`,
  `compare.py`).

## Lift and drag of one section in XFOIL

Two of the saw-cut sections compared with a NACA 4412 of the same chord. The NACA 4412 is the textbook "normal" airfoil:
12 % thick, 4 % camber at 40 % chord. All four runs use XFOIL 6.99 at the fan's Reynolds number for that cut, with
Ncrit 5, 160 panel nodes, and angles from −6° to 16° in 0.5° steps. Every angle converged except two on cut 4|5.

| | Cut 6\|7, near the hub (S-shaped) | NACA 4412 | Cut 4\|5, mid-blade | NACA 4412 |
|---|---|---|---|---|
| Chord, Reynolds number | 43.6 mm, 20 424 | same | 56.9 mm, 36 616 | same |
| Thickness | 4.8 % | 12 % | 3.4 % | 12 % |
| Best lift ÷ drag | **6.6** at 3° | **9.3** at 7° | **11.6** at 1.5° | **21.7** at 9.5° |
| Lift coefficient at 4° | 0.44 | 0.46 | **0.90** | 0.66 |
| Lowest drag coefficient | 0.046 | 0.038 | 0.049 | 0.030 |
| Highest lift coefficient (−6° to 16°) | 0.80 | 0.92 | 1.15 | 1.13 |

- `s_cut_vs_naca4412.png`: the S-shaped cut against the NACA 4412.
- `midblade_cut_vs_naca4412.png`: the mid-blade "potato chip" cut against the NACA 4412.
- `naca4412.dat`: the NACA 4412 in Selig order (201 points), the same file XFOIL ran. XFOIL's own `NACA 4412`
  command gives the same shape.
- `results.json`: the numbers above.

## What it says

- **Lift for drag, the normal airfoil wins in XFOIL.** Its best lift ÷ drag is 1.4 times ours at the S-shaped cut and
  1.9 times ours at mid-blade. Our thin sections have more drag at every angle.
- **At low angles, the mid-blade cut makes more lift.** Its 7.4 % camber gives 0.90 at 4°, against 0.66 for the
  NACA 4412. To make the same lift, the normal airfoil has to be tilted further.
- **The S shape hurts.** The S-shaped cut is the worst of the four: low lift and early drag rise.
- **Treat the verdict with care.** XFOIL is least reliable at Reynolds numbers this low. Wind-tunnel tests in this
  range have found thin cambered plates doing as well as thick airfoils or better (for example Laitone 1997 and
  Mueller 1999). These are also 2D numbers for one section each. They leave out the blade's 3D flow, its weight, and
  the cost of moulding a blade 12 % thick (5–7 mm instead of 2 mm).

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

Use `VISC 36616` for the mid-blade comparison. The blade cuts are in `../xfoil_dat/cad_sharp_te/` (`cut_6-7.dat`,
`cut_4-5.dat`) and run the same way. Scripts: `analysis/airfoil_compare/run_polars.py` (XFOIL) and `figures.py`
(graphs).
