# Audit of the simulation setup

An independent, adversarial check of the flow simulation, made because the computed airflow (about 175 CFM per impeller)
is far below the seller's figure (870 CFM for the twin fan). The auditor worked from the raw meshes, fields and logs with
its own reader (`foamio.py`), not from the study's post-processing. All numbers are in `result.json`; the scripts
`a01` ... `a12` reproduce them.

**Verdict: no error found in the setup, the mesh or the post-processing.** The computed 0.082-0.083 m3/s (174-176 CFM)
per impeller at 1250 rpm in the sharp 228.6 mm opening stands.

| Check | Result |
|---|---|
| Rotor as meshed against `deliverables/fan.stl` | Tip radius 105.40 mm, six blades, same hand. Blade faces a median 0.05 mm from the STL (99th percentile 0.13 mm); 5 mm from its mirror image. Closed surface, blade area 99.6-99.8 % of the STL, thickness kept |
| Rotation | 130.90 rad/s = 1250.0 rpm about +Z, counter-clockwise seen from +Z. Every rotor face carries exactly omega x r. No stationary wall inside the rotating zone, no rotor face outside it |
| Boundary conditions | Total pressure zero on both open boundaries, no fixed velocity, no resistance. Total pressure ahead of the rotor is zero as it should be |
| Numerics | Second-order convection for the velocity. Velocity limiter (40 m/s) never active (maximum 16.6 m/s). Eddy-viscosity ratio in the rotor zone 7.5-10.6 on average |
| Flow rate, recomputed three ways | 0.082-0.084 m3/s (174-178 CFM), against 0.0831 m3/s in `summary.json` |
| Domain size (new run, box twice as wide and deep) | Flow x 1.0002, thrust x 0.9997 |
| Speed scaling (new run, speed doubled) | Flow x 2.05, thrust x 4.23, power x 8.26 (expected 2 / 4 / 8) |
| Blade loading at mid-span | Leading edge leads, angle of attack to the chord 8-10 degrees, not stalled. The air leaves at 40 degrees and 6.1 m/s, the loss-free value for that angle |

**Why the flow is what it is.** Ahead of the blades the air enters over the whole opening at 3.0-3.4 m/s. Behind them it
leaves as a jet over r = 45-90 mm at 4-6 m/s, and outside r = 95 mm it flows backward at 0.5-2.4 m/s. The outer blade has
little pitch (mean surface pitch 17 degrees at r = 92-97 mm and 10 degrees at r = 97-102 mm, against 26-30 degrees at
mid-span) and there is an 8.9 mm gap between tip and opening. The jet fills about half of the opening.

**One documentation error found.** The stored field of `ring_ccw_h077` is 500 second-order iterations started from rest,
not 60 first-order plus 440: the 60 start iterations were not written. No effect on the result; the CFD README now says so.

**A possible origin of the published figure (not verified).** 5 mm outside the exit the jet averages 5.2 m/s over
r = 50-85 mm. Multiplied by the full area of the 9 inch opening this gives 449-533 CFM per impeller, 900-1070 CFM for the
pair. 870 CFM for the pair corresponds to 5.0 m/s over the full opening. An air-speed reading in the jet multiplied by
the opening area would therefore land on the published figure, although only about half of the opening carries that jet.

**Not covered.** The rotation speed (1250 rpm), the plain opening without grilles and motor, and the CAD shape itself
are inputs to the audit, not results of it. The housing variants and the runs with back pressure were not re-read.
Near-wall accuracy (wall functions) and unsteady effects remain limits of roughly 10-15 %.

New runs made for the audit: `ring_ccw_h102_w2` (speed doubled) and `ring_ccw_big_h102` on `mesh_big_h102` (larger box).
Their fields are not in the repository; logs and force histories are.
