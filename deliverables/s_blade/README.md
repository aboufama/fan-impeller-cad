# Less S and more S

Two modified impellers with the blade's S-shaped camber scaled: way less S (× 0.3) and way more S (× 1.7). Edges, chord,
pitch, outline and thickness are unchanged (`blade_shapes.png`, `fan_less_S.stl`, `fan_more_S.stl`). Each was run in the
same flow simulation as the as-built fan: OpenFOAM, one impeller at 1250 rpm in a 9 in opening.

## Real direction (counter-clockwise seen from the motor side)

| | Less S | **As built** | More S |
|---|---|---|---|
| Airflow | 141 CFM | **176 CFM** | 146 CFM |
| Thrust | 0.23 N | **0.16 N** | 0.13 N |
| Motor power | 1.62 W | **1.93 W** | 2.66 W |
| Swirl angle leaving the fan | 26° | **27°** | 41° |

- **The as-built camber moves the most air,** 20–25 % more than either change.
- **More S costs power and adds swirl:** 38 % more power for 17 % less air.
- **Less S throws a straight jet; as built and more S do not.** As built and more S send the air out in a wide cone,
  so 0.1 m past the opening almost none of it is still moving forward (see `../airfoil_compare/where_the_air_goes.png`).
  Less S still has 148 CFM moving forward there, so it has the most thrust, but it moves 20 % less air in total.
- Graph: `swirl_comparison_real_direction.png`. Numbers: `results_real_direction.json`. All three runs converged (airflow
  within 1.7 % over the last 200 iterations).

## Other direction (clockwise seen from the motor side)

| | Less S | **As built** | More S |
|---|---|---|---|
| Airflow | 161 CFM | **174 CFM** | 159 CFM |
| Thrust | 0.39 N | **0.43 N** | 0.26 N |
| Motor power | 2.16 W | **2.80 W** | 2.66 W |
| Swirl angle leaving the fan | 26° | **29°** | 33° |

The same pattern holds: the as-built camber moves the most air, and more S leaves more swirl. The more-S run does not
settle in this direction (airflow swings by ±2.4 %). Graph: `swirl_comparison.png`. Numbers: `results.json`.

Scripts: `analysis/s_blade/` (`make_variants.py`, `run_cfd.sh`, `compare.py [--cw]`); real-direction runs with
`analysis/naca_blade/run_cfd_rot.sh`.
