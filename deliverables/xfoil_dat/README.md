# Blade sections at the saw cuts: XFOIL airfoil files

One blade of the fan was sawn off and cut into 7 strips along 6 marker lines, about 10 mm apart. The cut faces were
photographed. This folder holds one XFOIL airfoil file (`.dat`) for each cut, made in two ways:

- **from the CAD model** of the fan (`deliverables/fan.stl`), cut in the plane of each saw cut;
- **from the photos** of the cut faces, traced from the images and scaled.

![The seven cuts: CAD outline and photo traces](cuts_overview.png)

*Each panel is one cut, from the hub (top) to the tip (bottom). Solid blue: the CAD file to run in XFOIL. Thin grey:
the CAD as built. Dashed: the photo traces. Every outline is shown in its own normalised coordinates, as in its file.*

## Short answer

- **To run XFOIL, use `cad_sharp_te/`**: one file per cut, complete and to scale. The paneling to use for each file is
  in the [XFOIL test](#xfoil-test) table.
- To see what the photos show, use `photos/` (one file per cut) and `photos/extra_views/` (three more photos).
- Do not run viscous XFOIL on `cad_asbuilt_roundTE/`. It is the exact CAD shape, but XFOIL fails on its rounded
  trailing edge.
- `xfoil_dat_files.zip` holds all 24 `.dat` files with their folder names, the README files and the figure.

## Folders

| Folder | What is in it | Use it for |
|---|---|---|
| `cad_sharp_te/` | 7 files, one per cut, from the CAD. The rounded trailing edge is replaced by a sharp one over the last 12–25 % of the chord. | XFOIL and any calculation. Has its own README with more detail. |
| `cad_asbuilt_roundTE/` | The same 7 sections exactly as built, with the 0.6 mm rounded trailing edge. | Geometry only. XFOIL's viscous solution fails on 11 of 14 test runs with these files. |
| `photos/` | 7 files, one per cut, traced from the best photo of each cut. | Comparison with the CAD. |
| `photos/extra_views/` | Photos 03 and 12 (second views of the faces in 04 and 13) and photo 09 (root or 6\|7, not reliable). | Comparison only. |
| `xfoil_dat_files.zip` | Everything above in one download. | Handing the files on. |
| `fan_blade_cuts_10_dat.zip` | An earlier zip of the 10 photo files only (the same files as in `photos/`). | Superseded by `xfoil_dat_files.zip`. |

## File format and conventions

Each file is a plain text file. Line 1 is the airfoil name. Every other line is one point, `x y`, with 6 decimals.

- **Normalised to the chord.** The chord is the straight line from the trailing edge to the point of the outline
  farthest from it; that point is the leading edge. The leading edge is at (0, 0), the trailing edge at (1, 0), so the
  chord has length 1 and lies along +x.
- **Selig order** (the order XFOIL expects): start at the trailing edge, go along the upper surface to the leading
  edge, then along the lower surface back to the trailing edge. The leading edge (0, 0) appears exactly once.
- **About 100 points per surface**, closer together near both edges, so that the rounded leading edge is kept.
- **Upper surface (+y) = suction side** = the face of the blade toward the incoming air. The fan blows away from its
  closed hub face (the side with the bore and the boss), so this is the blade face on the closed-hub-face side.
- **Leading edge = the raised edge.** Lay the fan on a table with the closed hub face up: it rests on its trailing
  edges, and the leading edges are the raised ones.
- These roles hold for the fan's normal rotation: counter-clockwise seen from the closed hub face, 1250 rpm.
- **CAD files** have a closed trailing edge: the first and last points are both (1, 0).
- **Photo files** have an open, blunt trailing edge as thick as the blade (a gap of 3–5 % of the chord): the first
  point is the upper corner, the last point the lower corner, and their midpoint is (1, 0).

### If the fan turns the other way

Turning clockwise (seen from the closed hub face), the low edge leads and the other face (on the open side of the hub
cup) becomes the suction side. The section is the same piece of plastic, seen with the other edge in front. Its
coordinates are a half turn of the file about the point (0.5, 0):

> x' = 1 − x  
> y' = −y

The points must also be put back into Selig order: start at the old leading edge, go along the old lower surface to
the old trailing edge, then along the old upper surface back to the old leading edge. This Python snippet does both:

```python
import numpy as np
src, dst = "cad_sharp_te/cut_4-5.dat", "cut_4-5_reversed.dat"
name = open(src).readline().strip()
xy = np.loadtxt(src, skiprows=1)
i = np.flatnonzero((xy[:, 0] == 0) & (xy[:, 1] == 0))[0]   # the leading-edge point (0, 0)
xy = np.vstack([xy[i:], xy[1:i + 1]])                       # restart the loop at the old leading edge
xy = np.column_stack([1 - xy[:, 0], 0 - xy[:, 1]])          # x' = 1 - x, y' = -y
np.savetxt(dst, xy, fmt="%.6f", header=name + " reversed", comments="")
```

Chord, radius, Reynolds number and the chord angle stay the same. The camber changes sign: cut 4|5 goes from +7.4 %
to −7.4 %. The new trailing edge is the old rounded nose, and XFOIL handles a rounded trailing edge badly (see
[Caveats](#caveats)). For a photo file the half turn puts the open blunt base at the nose, so the result is not
usable as it is.

## The cuts

Numbers are those of the CAD files in `cad_sharp_te/`. The strips are numbered 1 (tip cap) to 7 (root piece). A cut is
named after the two strips it separates; "root" is the cut that took the blade off the hub.

| Cut | CAD file (for XFOIL) | Photos of this cut | Radius r (mm) | Chord (mm) | Thickness (% chord) | Max camber (% chord) | Chord angle to plane of rotation | Reynolds number at 1250 rpm |
|---|---|---|---|---|---|---|---|---|
| root | `cad_sharp_te/cut_root.dat` | 13 `photo13_cut_root.dat`; 12 (same face) `extra_views/photo12_cut_root.dat`; 09 (root or 6\|7) `extra_views/photo09_cut_root-or-6-7.dat` | 40.3–45.0 (40.6) | 39.3 | 6.2 (2.43 mm) | −4.7 at x/c 0.31, S-shaped | 35.5° | 16396 |
| 6\|7 | `cad_sharp_te/cut_6-7.dat` | 10 (uncertain) `photo10_cut_6-7.dat` | 47.4–51.5 (47.4) | 43.6 | 4.8 (2.08 mm) | −3.6 at 0.26, S-shaped | 33.2° | 20424 |
| 5\|6 | `cad_sharp_te/cut_5-6.dat` | 11 (uncertain) `photo11_cut_5-6.dat` | 59.2–65.5 (59.5) | 51.6 | 3.9 (2.02 mm) | +5.7 at 0.76 | 30.5° | 29106 |
| 4\|5 | `cad_sharp_te/cut_4-5.dat` | 08 `photo08_cut_4-5.dat` | 69.0–76.0 (69.4) | 56.9 | 3.4 (1.94 mm) | +7.4 at 0.74 | 28.2° | 36616 |
| 3\|4 | `cad_sharp_te/cut_3-4.dat` | 07 `photo07_cut_3-4.dat` | 78.1–85.6 (78.6) | 60.2 | 3.0 (1.82 mm) | +8.7 at 0.73 | 25.6° | 43339 |
| 2\|3 | `cad_sharp_te/cut_2-3.dat` | 06 (uncertain) `photo06_cut_2-3.dat` | 87.9–94.4 (88.3) | 55.9 | 3.0 (1.68 mm) | +7.8 at 0.72 | 19.1° | 44825 |
| 1\|2 | `cad_sharp_te/cut_1-2.dat` | 04 `photo04_cut_1-2.dat`; 03 (same face) `extra_views/photo03_cut_1-2.dat` | 97.8–101.6 (98.1) | 41.8 | 3.9 (1.61 mm) | +4.9 at 0.71 | 9.4° | 36909 |

- **Photo files** are in `photos/`. "Uncertain" means the photo may show a neighbouring cut (see
  [The ten photos](#the-ten-photos-seven-cuts)).
- **Radius:** the range of the outline, and in brackets the radius at mid-chord, which is used for the Reynolds number.
  The saw cuts are straight, so each section spans several millimetres of radius.
- **Thickness:** the blade's own thickness at mid-chord, measured square to the camber line, in % of the chord and in
  mm. When it loads a file, XFOIL reports a slightly larger "max thickness" (3.2–4.9 %, root 7.5 %). XFOIL measures
  square to the chord line, which counts the bent-down tail as thicker. The root section includes the CAD's 0.5 mm
  blend into the hub, so it is 2.4–2.9 mm thick against 2.0 mm for the bare blade.
- **Camber:** the camber line is halfway between the two surfaces. Max camber is its largest distance from the chord
  line, in % of the chord. A plus sign means it bulges toward the suction (upper) face. "S-shaped" means the line
  bulges toward the lower face over the front half and toward the upper face over the rear. XFOIL's own
  definition is used. x/c is the position along the chord: 0 at the leading edge, 1 at the trailing edge.
- **Chord angle:** the angle between the chord line and the plane the blade turns in, the blade's pitch at that cut.
  It belongs to the sharp-trailing-edge chord. The as-built chord is 0.2–0.7° flatter.
- **Reynolds number** Re = W c / ν. W = √((ω r)² + vₐ²) is the speed of the air relative to the blade. ω = 130.9 rad/s
  (1250 rpm), r is the mid-chord radius, vₐ = 3.3 m/s is the mean axial air speed through the blades from the earlier
  flow simulation, c is the chord in metres, and ν = 1.5 × 10⁻⁵ m²/s is the kinematic viscosity of air. The value in
  the table is what was typed after `VISC` in the test.

## Which set to use for what

**CAD set (`cad_sharp_te/`): use it for calculations.**

- It is complete: all 7 cuts, the full chord, in millimetres.
- It is consistent: all cuts come from one model, and the same cuts through the other five blades agree within
  0.04 mm.
- The model's outline matches the photos of the whole fan to 0.16–0.26 mm on average (`deliverables/README.md`).
- It is the same blade surface that the earlier XFOIL strip estimate and the flow simulation used
  (`deliverables/AIRFLOW.md`). That work cut the surface along cylinders (r = constant); these files are the flat saw
  cuts.
- Its weakest part is the camber between the blade edges near the hub (cuts root and 6|7). There the CAD has an S
  shape, while the photos show a single bulge toward the suction face over the rear half. Held the other way round,
  photos 10, 12 and 13 would match the CAD within about 1 % of the chord, but the other photos (label ink on the
  convex face, strips lying as arches with bent-down trailing ends) speak against that.

**Photo set (`photos/`): use it to check the CAD, not as the main input.**

- Each file is the shape seen in one photo, normalised to the **visible** chord only. About 3–16 % of the chord at the
  leading edge was hidden by the fingers holding the strip, so x = 0 is where the fingers were, not the true leading
  edge. XFOIL's angle of attack is then measured from this shorter chord.
- The thickness is read from the photo (±0.3 mm), or taken from the CAD where the photo is too blurred (03, 06).
  Photos 12 and 13 read 1.25–1.28 mm at the root, against 2.0 mm in the CAD.
- For some photos it is uncertain which cut they show and which way round they are (next section).
- Mid-span, the two sets agree closely: at cuts 5|6, 4|5 and 3|4 the camber lines differ by 1.0–1.2 % of the chord
  (rms). This is partly because the CAD camber was fitted to these photos. At 2|3 they differ by 2.9 %, at 1|2 by
  about 4 %, and at the root and 6|7 by 3–6.6 %.

## The ten photos: seven cuts

The ten close-up photos show 7 different cuts. Two pairs are duplicates: **03 and 04 show the same face** (cut 1|2), and
**12 and 13 show the same face** (the root cut). Photo 09 shows either the root cut or cut 6|7, and its trailing end
is unclear, so it is not used for either.

| Photo | File | Cut | How likely | Could also be | Orientation confidence | Visible chord (mm) | Hidden in fingers | Thickness (mm) | Max camber (% visible chord) |
|---|---|---|---|---|---|---|---|---|---|
| 04 | `photos/photo04_cut_1-2.dat` | 1\|2 | 0.90 | 2\|3 (0.05) | 0.50 | 30.9 | 10 % | 1.58 | +2.5 / −1.8, S-shaped |
| 03 | `photos/extra_views/photo03_cut_1-2.dat` | 1\|2, same face as 04 | 0.93 | 2\|3 (0.03) | 0.50 | 31.0 | 10 % | 1.62 (CAD) | +2.3 / −1.7, S-shaped |
| 06 | `photos/photo06_cut_2-3.dat` | 2\|3 | 0.34 | 1\|2 (0.48), 3\|4 (0.11), 4\|5 (0.07) | 0.45 | 52.0 | 10 % | 1.68 (CAD) | +5.7 / −1.8 |
| 07 | `photos/photo07_cut_3-4.dat` | 3\|4 | 0.65 | 2\|3 (0.27) | 0.75 | 57.1 | 5 % | 2.06 | +8.9 |
| 08 | `photos/photo08_cut_4-5.dat` | 4\|5 | 0.65 | 3\|4 (0.27) | 0.78 | 53.5 | 7 % | 1.94 | +7.5 |
| 11 | `photos/photo11_cut_5-6.dat` | 5\|6 | 0.31 | 4\|5 (0.42), 3\|4 (0.14) | 0.55 | 43.0 | 16 % | 1.93 | +6.5 |
| 10 | `photos/photo10_cut_6-7.dat` | 6\|7 | 0.37 | 5\|6 (0.38), 4\|5 (0.13) | 0.60 | 38.8 | 12 % | 2.16 | +7.3 |
| 13 | `photos/photo13_cut_root.dat` | root | 0.60 | 6\|7 (0.27) | 0.70 | 36.1 | 3 % | 1.28 | +7.5 |
| 12 | `photos/extra_views/photo12_cut_root.dat` | root, same face as 13 | 0.60 | 6\|7 (0.27) | 0.70 | 36.1 | 3 % | 1.25 | +8.3 |
| 09 | `photos/extra_views/photo09_cut_root-or-6-7.dat` | root or 6\|7 | 0.43 | 6\|7 (0.38) | 0.50 | 41.8 | 5 % | 1.81 | +7.0 (trailing end unsure) |

- **How likely / Could also be:** the chance that the photo shows this cut, read from the photo (which strip is held,
  times which of its two faces faces the camera; `work/profiles/pNN.json`). Most alternatives are the other face of
  the same strip. The photo set's builder argues that all ten photos show a hub-side face, because all ten show the S
  in the same sense. If that holds, the main readings are more likely than these numbers say. **Photos 06, 09, 10
  and 11 are uncertain either way.**
- **Orientation confidence:** the chance that the photo is the right way round: the end in the fingers is the leading
  edge and the bulge points toward the suction face. If it is wrong, the true section is the half turn of the file,
  x' = 1 − x, y' = −y. The hidden part is then at the trailing edge.
- **Visible chord:** the length of the strip outside the fingers. At cut 1|2 the whole photographed face is only about
  34 mm long, against 41.8 mm in the CAD. Its camber is also much flatter than the CAD's (+2.5 / −1.8 % against
  +4.9 %).

## XFOIL test

Every file was run in XFOIL 6.99 with the same steps: `LOAD`; paneling with `PANE` (160 panel nodes) and, in a
separate run, `PPAR` with `N 200` (200 nodes); `OPER`; an inviscid sweep `ASEQ -4 12 1`; then `VPAR` `N 5`, `VISC`
with the cut's Reynolds number, `ITER 200`, and a viscous sweep `ASEQ -4 12 0.5` saved with `PACC`.

- **Paneling** is how XFOIL places its own points (panel nodes) on the outline before it solves.
- **Ncrit** (`N 5`) sets how easily the boundary layer turns turbulent; 5 suits a fairly disturbed flow and was used
  throughout this project.
- **Converged** means XFOIL found a solution at that angle. The share is out of the 33 angles from −4° to 12°.

All 24 files load with no warning. XFOIL keeps the name line and reads 200 or 201 points.

| Cut | CAD file: use | CAD converged, PANE / PPAR N 200 | CAD CL max (at angle) | Photo file | Photo converged, PANE / PPAR N 200 | Photo CL max (at angle) |
|---|---|---|---|---|---|---|
| root | PPAR N 200 | 0.94 / 0.97 | 0.45 (3.0°) | 13 | 1.00 / 0.94 | 1.39 (7.0°) |
| 6\|7 | PANE | 0.97 / 0.82 | 0.68 (12°, end of range) | 10 | 0.97 / 0.88 | 1.46 (5.5°) |
| 5\|6 | PPAR N 200 | 0.91 / 0.97 | 0.89 (11.5°) | 11 | 0.91 / 0.97 | 1.25 (7.0°) |
| 4\|5 | PANE | 0.91 / 0.09 (XFOIL hangs) | 1.03 (9.0°) | 08 | 0.97 / 0.88 | 1.29 (8.0°) |
| 3\|4 | PANE | 0.91 / 0.30 (stops) | 1.19 (8.5°) | 07 | 0.94 / 0.91 | 1.43 (6.5°) |
| 2\|3 | PPAR N 200 | 0.33 (stops) / 0.88 | 1.20 (7.5°) | 06 | 0.97 / 0.91 | 1.12 (12°, end of range) |
| 1\|2 | PANE | 0.97 / 0.91 | 1.02 (8.0°) | 04 | 0.97 / 0.94 | 1.04 (12°, end of range) |
| extra views | | | | 03 / 12 / 09 | 0.97 / 0.97, 0.88 / 1.00, 0.97 / 1.00 | 0.98, 1.48, 1.14 |

- CL max is the largest lift coefficient between −4° and 12° in the run with the paneling in the "use" column (photo
  files: PPAR N 200). At 12° it is just the end of the range, not a stall.
- The photo files were run at Reynolds numbers based on the CAD's mid-surface chord at the marker line. These are
  within 3 % of the table above (for example 36373 instead of 36616 for 4|5).
- The photo files give more lift than the CAD files. Their angle is measured from the shorter visible chord, and their
  blunt base raises the lift and the drag in XFOIL. Compare lift and drag between the two sets with care.
- The rounded files in `cad_asbuilt_roundTE/` also load without warning. With PPAR N 200 all 7 fail (0 of 33 angles).
  With PANE, 4 of them converge at 0–6 % and 3 at 85–91 %.

## Running XFOIL

Type the lines below at the XFOIL prompt one by one, or paste the whole block into a terminal. An empty line means
"press Enter". This example runs cut 4|5 with PANE.

```bash
cd deliverables/xfoil_dat/cad_sharp_te
xfoil << 'EOF'
LOAD cut_4-5.dat
PANE
OPER
VPAR
N 5

VISC 36616
ITER 200
PACC
polar_4-5.txt

ASEQ -4 12 0.5

QUIT
EOF
```

- **Another cut:** change the file name, the Reynolds number after `VISC` (main table) and the polar file name. XFOIL
  asks different questions if the polar file already exists, so use a new name or delete the old file first.
- **PPAR N 200** (root, 5|6, 2|3): replace the line `PANE` with the four lines `PPAR`, `N 200` and two empty lines.
- **The polar** (lift, drag and moment against angle) is written to `polar_4-5.txt`. This run gives 30 of 33 angles
  and CL max 1.03 at 9°.
- **If XFOIL prints `Sequence halted since previous 4 points did not converge`**, type `INIT`, then `ASEQ` from the
  next angle to 12 (for example `ASEQ 1.5 12 0.5`). If XFOIL prints nothing for more than a minute, it is stuck:
  stop it, start again and continue from the next angle. With such a restart every CAD file gives 79–97 % of the
  angles with both panelings.
- **Graphics:** XFOIL opens a plot window. On a computer without a screen, start with the three lines `PLOP`, `G F`
  and an empty line to switch the plots off. On this project's Linux machine, XFOIL 6.99 then also needs
  `LD_PRELOAD=analysis/xfoil_b/nofpe.so` in front of `xfoil`, or it crashes.

## Caveats

- **Low Reynolds number.** At 16 000–45 000 the boundary layer is laminar over much of the blade. It separates and
  may reattach further back (a "laminar separation bubble"). XFOIL's results there are less reliable than for an
  aircraft wing. Some angles do not converge, the lift jumps between about 1° and 4°, and the result depends on Ncrit
  and even on the paneling.
- **Rounded edges.** The real blade has 0.6 mm rounds on both edges. XFOIL cannot solve the rounded trailing edge.
  The CAD set closes it to a sharp edge, the photo set cuts it off square, and neither is the real shape. The choice
  matters. Compared with the rounded file, the sharp edge moves XFOIL's inviscid zero-lift angle by 3–7° toward
  negative angles; an independent check with an open blunt edge suggests that the sharp edge is the better model.
  The blunt base of the photo files adds 0.003–0.011 to the minimum drag coefficient and 0.2–0.5 to the lift
  coefficient at 4°, against a sharp edge on the same camber line.
- **Saw kerf.** The saw removed about 1 mm, so the two faces of each cut lie about 0.5 mm either side of the marker
  line. The CAD files are taken on the line itself. The faces differ from them by about 0.2 % of the chord in shape
  and by up to 1.1 mm in chord length (at 1|2: 40.7 and 42.8 mm against 41.8 mm).
- **The root cut.** On the line itself the cut plane runs into the hub wall, so the CAD root file is taken 0.5 mm
  further out, on the blade's own face of the kerf. Even there the section comes within 0.22 mm of the hub wall, so
  the flow there is a corner flow, not a 2D airfoil flow.
- **Flat saw cuts, not cylinders.** Each cut is a plane across the twisted blade and crosses several millimetres of
  radius. A blade-element (strip) calculation normally uses sections at one radius, on a cylinder. Those have 2–4 % of
  the chord more camber and 1–3° more pitch than the flat cuts here (for example at r = 82 mm, the middle of cut 3|4:
  10.7 % and 26.6°; cut 3|4 as built: 7.9 % and 24.9°). Cylinder sections are listed in `deliverables/README.md`
  and `analysis/sections.json`.
- **The model is reverse-engineered.** The CAD comes from photos and a video, not from measurement of the part. Its
  overall scale is good to about ±3 %. Its camber is least certain near the hub.

## Where the numbers come from

- `analysis/xfoil_dat/cad_cuts.py` makes the CAD files and writes `cad_cuts.json` (geometry) and `xfoil_test_cad.json`
  (XFOIL runs). `analysis/xfoil_dat/cad_check.png` is its check figure.
- `analysis/xfoil_dat/photo_cuts.py` makes the photo files and writes `photo_cuts.json` and `xfoil_test_photos.json`.
  `analysis/xfoil_dat/photo_check.png` is its check figure.
- `analysis/xfoil_dat/verify_cad/` and `verify_photos/` hold the independent checks of both sets, including the
  PANE runs of the photo files.
- The photo readings are in `work/profiles/pNN.json`; the photos are `photos/NN.png`.
