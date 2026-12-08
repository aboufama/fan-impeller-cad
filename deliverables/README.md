# Fan impeller CAD — deliverables

A one-piece 6-blade axial fan impeller, modelled from 13 phone photos and one low-resolution video.

| File | What it is |
|---|---|
| `fan.step` | The CAD: one valid B-rep solid (157 faces), millimetres, Z = rotation axis, +Z out of the closed hub face, z = 0 on the flat annular top face |
| `fan.stl` | The same solid tessellated (watertight, 255 k triangles) |
| `fan_params.json` | Every dimension of the parametric model (`model/fanmodel.py`) |
| `cad_report.json` | Build report: which edge details were applied, validity, volume, bounding box |
| `process.mp4` | 40-second clip showing how the model was derived |
| `score/` | The delivered CAD overlaid on photos 01 / 02 / 05 (`overlay_NN.jpg`) and the numbers (`score.json`) |
| `score_video/` | The same check on video frames the fit never used |
| `renders/` | Shaded views of `fan.stl` |
| `build_cad.py`, `round_rim.py`, `render_cad.py`, `make_process_video.py` | Scripts that produce all of the above |
| `AIRFLOW.md`, `airflow/` | Computed airflow of the impeller at 1250 RPM compared with the published 870 CFM: simulation, blade theory, an audit of the simulation setup, the flow over the blades in 3D and an XFOIL strip estimate, with seven figures |
| `AIRFLOW_onepage.pdf`, `AIRFLOW_onepage.html` | The airflow result on one page with one chart (source and build script in `analysis/onepage/`) |
| `dissection/` | The teardown video (`fan_dissection.mp4`) and the animated slice through the blades on its own (`blade_slice_flow.mp4`) |
| `potato_chip/` | Renders of one blade with the seven saw cuts drawn on it |
| `airfoil_compare/` | Our blade against normal airfoils, in the real turning direction and the other one: airflow of the whole fan with NACA 4412 / 8412 blades (OpenFOAM), where the air goes, and two saw-cut sections against a NACA 4412 in XFOIL |
| `s_blade/` | Less-S and more-S versions of the blade with their flow simulations, in both turning directions |
| `xfoil_dat/` | XFOIL airfoil files (`.dat`) of the seven saw cuts of the sliced blade, from the CAD (`cad_sharp_te/` for XFOIL) and from the cut photos, with a comparison figure, the XFOIL test results and a zip of all files; start with [`xfoil_dat/README.md`](xfoil_dat/README.md) |

## Main dimensions

| | |
|---|---|
| Blades | 6, identical, 60° apart |
| Tip diameter | 210.8 mm (8.30 in, the published blade diameter of the Utilitech WDF9-1) |
| Overall height | 35.1 mm (boss top +0.72 mm, lowest blade point −34.40 mm) |
| Hub | cup, OD 79.1 mm at the top of the wall, 1.1° draft (80.2 mm at the bottom rim), wall 27.0 mm high, shoulder R4.3 |
| Hub top | flat ring, recess Ø55.0 → Ø52.2 floor, 3.0 mm deep; boss Ø29.7 → Ø24.5, 0.7 mm proud |
| Bore | Ø6.0 mm D-shape, 4.5 mm across the flat; three Ø1.5 dimples on a 42.3 mm circle |
| Blade thickness | 2.0 mm at the root → 1.6 mm at the tip |
| Blade root | meets the hub wall from z ≈ −16.5 mm (raised end) down to the bottom rim, over ≈ 27° of azimuth |

Blade sections on cylinders about the axis (`analysis/sections.json` has 18 of them):

| Radius (mm) | Chord (mm) | Pitch | Solidity | Camber |
|---|---|---|---|---|
| 45.5 | 40.9 | 35.1° | 0.86 | S-shaped, +3.0 % / −4.1 % |
| 56.5 | 47.6 | 32.6° | 0.81 | 5.5 % (2.6 mm) |
| 67.4 | 54.1 | 30.5° | 0.77 | 8.2 % (4.4 mm) |
| 78.4 | 59.2 | 27.9° | 0.72 | 10.1 % (6.0 mm) |
| 89.3 | 58.5 | 22.5° | 0.63 | 11.1 % (6.5 mm) |
| 100.2 | 41.5 | 10.1° | 0.40 | 7.3 % (3.0 mm) |

Pitch is the chord angle above the plane of rotation. Each blade's counter-clockwise edge (seen from the closed
hub face) is the high edge. The camber bulges toward the closed hub face, and from mid-span outward its maximum
sits about 30 % of the chord from the low edge; near the hub the section is S-shaped.

## Small edge details

| Detail | Value | How it is built |
|---|---|---|
| Blade rims | full rounds R0.6 on both faces, 0.4–0.8 mm flat band between | by construction (`round_rim.py`) |
| Blade / hub junction | concave blend, 0.5 mm high × 1.0 mm wide | built into the blade faces |
| Boss top edge / boss base | R0.6 / R0.8 | in the revolved profile |
| Recess top / floor edges | R0.8 / R0.3 (fitted) | in the revolved profile |
| Hub shoulder | R4.3 (fitted) | in the revolved profile |
| Bore mouth | 0.4 mm lead-in chamfer | chamfer |
| Bottom rim, outer edge | R0.4 | fillet |

The photos resolve 0.26–0.30 mm per pixel, so these small radii are good to about ±0.3 mm.

## How close it is

Silhouette of the delivered solid against the hand-checked outline of the part, cameras held fixed:

| Photo | IoU | Mean boundary error | 95 % of the boundary within |
|---|---|---|---|
| 01 | 0.989 | 0.89 px = 0.26 mm | 2.0 px = 0.58 mm |
| 02 | 0.993 | 0.54 px = 0.16 mm | 1.1 px = 0.34 mm |
| 05 | 0.993 | 0.61 px = 0.16 mm | 1.4 px = 0.36 mm |

- The largest local deviations in photo 01 (up to 20 px over a few pixels) are at the hub's lower rim between
  two blade roots, which is in shadow, and where the caliper jaw touches a blade.
- Steel rule in photo 01: with the scale set from the published blade diameter, the rule's inch reads 25.77 mm in
  the model, so the two scale sources differ by 1.4 %. The rule is hand-held at the edge of the photo and that
  check is only good to about ±2 %.
- Sawn-off blade lying on the bench in photos 02 / 05 against the model blade: IoU 0.95, mean 0.9 mm. That blade
  was cut by hand, so this is a looser check.
- Video frames not used in the fit (224 × 128 px, only the camera solved per frame): IoU 0.94–0.98 on 9 of 12
  frames. The other three (0.84–0.89) are low side views, two of them with over 60 % of the outline hidden.

## How it was done

1. **Measure the photos.** Outline of the part, hub edges, steel-rule ticks, the loose blade and the seven
   sawn strips were traced in photos 01 / 02 / 05 and the strip close-ups (`work/`).
2. **Hub and cameras.** One axisymmetric hub profile and three cameras sharing a single fan frame were fitted
   to the hub's rim, recess, boss, bore and dimples (`work/hub`).
3. **Blade.** A blade described by 8 stations (pitch, twist, camber, axial position) and a free outline was
   fitted to the silhouettes of all three photos together with Levenberg–Marquardt, cameras refined jointly
   (`fit/A/fit.py`). One blade that is bent in photos 02 / 05 (it hangs by a partial saw cut) was left out.
4. **Camber.** Silhouettes do not see the section shape between the edges. The pen lines drawn across one
   blade at 10 mm steps and the sawn-strip sections supply it.
5. **Scale.** The steel rule in photo 01 gave ×1.012 ± 2 %. The final scale (×1.029, `fit/A/finalize.py`) makes
   the tip diameter equal the 8.3 in blade diameter published for the Utilitech WDF9-1, which is the tighter
   number.
6. **CAD.** Hub = revolved profile with D-bore, dimples and underside; blade = two fitted B-spline faces joined
   by a rounded rim; six copies fused into one solid (`build_cad.py`). The exported solid was then scored
   against the photos again.

## What is assumed, and how sure each part is

- **Scale: ±0.6 %,** the rounding of the published 8.3 in blade diameter, provided that figure is the tip
  diameter of this impeller. The steel rule in photo 01 suggests a fan 1.4 % smaller (207.8 mm).
- **Camber between the blade edges: about ±1 mm.** Outline, pitch and twist are much tighter (table above).
- **Thickness 2.0 → 1.6 mm: ±0.3 mm,** from the strip photos.
- **Underside (six ribs, posts, shaft sleeve, inner ring) and the 2.0 mm wall thickness are estimates** from
  the low-resolution video only. Treat them as representative, not measured.
- **All six blades are the same shape.** The fit uses one blade for all positions.
- **Rim rounds and outline.** The outline was fitted with square blade edges; rounding the rims pulls the
  silhouette in, so the outline is grown by 0.22 mm to compensate (value chosen by re-scoring the photos).
- **Root blend.** OpenCascade could not fillet the blade / hub junction, so the blend is a flare of the blade
  faces rather than a true rolling-ball fillet. The two blade faces follow their target shape to 0.02 mm.
- Handwriting on the part and the pen lines are not modelled.

## Airflow at 1250 RPM

Computed from this CAD model, turning counter-clockwise (the direction its blades favour): about 175 CFM per impeller
by flow simulation (range 148–193) and about 200 CFM by blade theory (170–240), so 350–400 CFM for the twin fan
against 870 CFM published. Turning clockwise the pair moves about 300–320 CFM. The real fan turns clockwise seen from
the closed hub face (counter-clockwise seen from the motor side); `airfoil_compare/` shows how the air leaves that way. Method, figures, the reasons for the
gap and the limits of the estimate are in [`AIRFLOW.md`](AIRFLOW.md). A one-page version is [`AIRFLOW_onepage.pdf`](AIRFLOW_onepage.pdf).

## Rebuild

```bash
pip install numpy scipy opencv-python-headless scikit-image shapely trimesh cadquery pillow
```

```bash
python3 deliverables/build_cad.py
```

```bash
python3 harness/score.py --model deliverables/cad_model --cams fit/A/cams.json --no-refit --video none --out deliverables/score
```

```bash
python3 deliverables/render_cad.py turntable
```

```bash
python3 deliverables/make_process_video.py
```

Several older scripts hard-code `/home/user/fan-cad`; a symlink from that path to the repository makes them run.
The 150 MB state files of the fit are not in the repository; `fit/A/params.json` and `fit/A/cams.json` are its
result, and `python3 fit/A/fit.py init` … `final` regenerates the rest.
