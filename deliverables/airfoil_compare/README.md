# Our blade sections vs a normal airfoil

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
