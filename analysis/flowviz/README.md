# 3D flow view

The air paths over the blades, taken from the stored flow simulation `analysis/cfd/runs/ring_ccw_h077`
(one impeller, 1250 rpm, counter-clockwise seen from +Z, plain 228.6 mm opening, iteration 500).

| File | What it is |
|---|---|
| `web/impeller-flow-view.html` | The page: interactive 3D view (three.js), unrolled blade cuts, table per radius. It is written without `<html>`/`<body>` because it is published as an Artifact; `build_page.py` writes a stand-alone `web/local.html`. |
| `web/flowdata.json` | Impeller surface (36 000 triangles, with the computed surface pressure) and 216 air paths, packed for the page |
| `web/blade_cuts_wide.png`, `web/blade_cuts_tall.png` | The flow relative to the blade on cylinders of 55, 75 and 102 mm radius, unrolled |
| `web/poster.jpg` | Still picture shown before the 3D view has loaded |
| `cfd_radial_profiles.json` | Averages around the circle just above and below the blades, blade force per unit radius, flow split by direction |
| `blade_sections_mesh.json` | Chord, pitch and solidity of the blade as meshed, on seven cylinders |
| `static_figure.py` | Puts two screenshots of the 3D view together as `deliverables/airflow/flow_3d.png` |
| `run_all.sh` | Rebuilds everything above (about two minutes) and copies `web/blade_cuts_wide.png` to `deliverables/airflow/flow_over_blades.png` |

To look at the page locally, run `python3 -m http.server` in `web/` and open `http://localhost:8000/local.html`
(it loads three.js from the internet; opened straight from disk the browser blocks its data file).

Two independent checks of the page are in `analysis/flowviz_check_claims/` (its numbers against the solver's own
flux files) and `analysis/flowviz_check_page/` (layout, controls, fallbacks); their corrections are applied.

How the air paths are made: the solution is read with VTK, the velocity relative to the wheel is formed
(`W = U - omega x r`, omega = 130.9 rad/s about +Z) and streamlines of `W` are traced both ways from 216 points
(180 on ten rings 6 mm above the hub face, 36 on three rings just below the blade tips) with a Runge-Kutta 4/5 tracer.
Each path is stored at a constant time step of 0.4 ms, so the page can move a marker along it at the right speed.
"Riding with the wheel" shows these paths as they are. "Standing in the room" turns every point by the angle the
wheel has turned at that time, which gives the path of the air in the room; this matches the simulation inside its
rotating zone (about a tenth of each drawn path) and is an approximation outside it, where the simulation holds the
flow still in the room.

Bulk intermediates go to `work/` and are not in the repository.
