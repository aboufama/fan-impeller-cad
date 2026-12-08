# What does the S-shaped blade section do?

Two modified impellers, the same CFD as the as-built coarse baseline, and a comparison of the swirl they leave in the air.

| step | script | output |
|---|---|---|
| less-S / more-S impellers | `make_variants.py 0.3 1.7` | `out/fan_k0.30.stl`, `out/fan_k1.70.stl` (copied to `deliverables/s_blade/fan_less_S.stl`, `fan_more_S.stl`), `out/sections.json` |
| shape figure | `figure_shapes.py` | `deliverables/s_blade/blade_shapes.png` |
| CFD | `run_cfd.sh 0.30 1.70` | `cfd_k*/runs/ring_ccw_h102` (git-ignored; same settings as `analysis/cfd/runs/ring_ccw_h102`) |
| comparison | `compare.py` | `deliverables/s_blade/swirl_comparison.png`, `deliverables/s_blade/results.json` |

**How the blades are changed.** At each radius the blade is cut by a cylinder and unrolled. The camber line (the mid line
between the two surfaces) is measured from the straight line joining its ends, and every blade point is moved across that
line by (k - 1) x camber. k = 0.3 is "way less S", k = 1.7 "way more S". Leading and trailing edges, chord, pitch, outline,
thickness and hub are unchanged (the root blends into the hub over r = 39.9 ... 46 mm).

**Result** (one impeller, 1250 rpm, sharp 9 in ring, coarse mesh):

| | less S (x0.3) | as built | more S (x1.7) |
|---|---|---|---|
| airflow | 161 CFM | **174 CFM** | 159 CFM (156 ... 164, unsteady) |
| thrust | 0.39 N | **0.43 N** | 0.26 N (unsteady) |
| shaft power | 2.16 W | **2.80 W** | 2.66 W |
| swirl angle just past the opening | 26 deg | **29 deg** | 33 deg |
| swirl angle 0.1 m downstream | 29 deg | **31 deg** | 35 deg |

More S leaves MORE swirl, not less: the hooked trailing edge is where the blade turns the air, and turning the air in the
rotating blade's frame is exactly what makes it spin in the room (Euler's turbine equation: torque = swirl carried away).
Taking swirl back out needs something that does not rotate (guide vanes). The as-built camber gives the most airflow of the
three; less S pushes less air with less power, more S spends more power on swirl and the flow separates off the exaggerated
hook (the run does not settle: its flow swings by +-2.4 %).

Limits: coarse mesh only (the baseline's three-mesh study put the as-built CCW flow within 1.5 % between meshes), wall
functions, steady RANS; the more-S case is unsteady, so its numbers are averages over the last 400 of 800 iterations.

**Real turning direction.** The real fan turns the other way (counter-clockwise seen from the motor side, clockwise from
the closed hub face). `analysis/naca_blade/run_cfd_rot.sh s_k0.30 <abs path>/out/fan_k0.30.stl CW s_k1.70 ... CW` runs
the two variants that way (into `analysis/naca_blade/cfd_s_k*/runs/ring_cw_h102`) and `compare.py --cw` writes
`swirl_comparison_real_direction.png` and `results_real_direction.json`: 141 / 176 / 146 CFM, 0.23 / 0.16 / 0.13 N,
1.62 / 1.93 / 2.66 W (less S / as built / more S). Summary in `deliverables/s_blade/README.md`.
