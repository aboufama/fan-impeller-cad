# XFOIL files for the real turning direction

The real fan turns **counter-clockwise seen from the motor side** (clockwise seen from the closed hub face). Turning that
way, the blade's low edge leads and the motor-side face does the lifting. The files in `../cad_sharp_te/` are set up for
the other direction: there the nose is the high edge.

These files are the same seven sections turned end for end:

- The nose is the edge that leads in the real direction.
- The upper surface is the motor-side face.
- The camber now curves the other way (negative camber) over most of the blade.
- The new trailing edge (the old nose) is closed to a sharp edge, the same way as in `../cad_sharp_te/`.

| File | Reynolds number (1250 rpm) | XFOIL test: angles converged, −4° to 12° |
|---|---|---|
| `cut_root.dat` | 16 396 | 33 / 33 |
| `cut_6-7.dat` | 20 424 | 33 / 33 |
| `cut_5-6.dat` | 29 106 | 32 / 33 |
| `cut_4-5.dat` | 36 616 | 32 / 33 |
| `cut_3-4.dat` | 43 339 | 31 / 33 |
| `cut_2-3.dat` | 44 825 | 33 / 33 |
| `cut_1-2.dat` | 36 909 | 32 / 33 |

The test used XFOIL 6.99 with `PANE` (160 nodes), Ncrit 5 and `ITER 200`. `as_built_round/` holds the exact turned
sections with both edges rounded. Use them for geometry only: XFOIL's viscous solution struggles with a rounded
trailing edge. Script: `analysis/xfoil_dat/cw_cuts.py`.
