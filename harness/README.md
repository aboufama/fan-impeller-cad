# Overlay-scoring harness

Given a candidate 3-D model of the fan, find the best camera for every view (photos 01, 02, 05 and
the selected video frames) and report how well the model overlays the image.

    fanview.py        library: Camera, scenes, rasteriser, metrics, fit_camera
    score.py          CLI + score_model() / view_residuals() / residual_vector() for optimisers
    checks.py         ruler (metric scale) check for photo 01, loose-blade check for photos 02 / 05
    selftest.py       synthetic ground-truth test (no real images needed)
    synth.py          procedural fan-like meshes (self test and baseline)
    make_baseline.py  writes the crude placeholder model baseline/
    baseline/         placeholder model + its score (baseline/score/)
    _build/           compiled C rasteriser (created on first import; safe to delete)

## Usage

    python3 score.py --model DIR [--photos 01,02,05|none] [--video core|all|none|v0094,v0137]
                     [--out DIR/score] [--cams cams.json] [--no-refit] [--fast]
                     [--no-polish] [--no-checks] [-v]
    python3 selftest.py [--thorough] [--only render,photo,video,ruler,loose]

On a crowded machine prefix with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1` (the library already
calls `cv2.setNumThreads(1)`; it never starts worker processes).

Model directory (fan frame, mm): `hub.stl`, `blade.stl` (one blade incl. root; the fan is hub + blade
rotated by k*60 deg), optional `features.json` `{"circles": [{"name", "r", "z"}, ...]}` (names as in
`work/sceneNN/hub.json` / `hub_edges.npz`), optional `blade_cut.stl` (enables the loose-blade check).

Outputs in `--out` (default `DIR/score`):

* `score.json`: per view camera, IoU, boundary statistics in px and mm, feature-circle residuals,
  missing blade indices, view angles, per-start table; `aggregate.photos` / `aggregate.video`;
  `ruler_check`; `loose_blade_check`.
* `cams.json`: `{"views": {id: {"camera": {f, cx, cy, rvec, tvec}, "missing_model": [...]}}}`.
  Pass it back with `--cams` (refined from there; `--no-refit` uses it unchanged).
* per view `overlay_ID.png` (photo at 2x / video 4x frame; model outer silhouette magenta, interior
  visible edges cyan), `diff_ID.png` (dimmed image; red = model only, blue = image only, grey hatch =
  excluded from the metrics, green = image-mask outline), `shaded_ID.png` (shaded render blended 50 %),
  photos also `overlay_ID_zoom_k.png` (4x tiles of 300x300 source px; the source rectangle is printed
  in the tile and listed in score.json), `overlay_loose_NN.png`, and `contact_video.png`.
* `--fast`: metrics only, no pictures, quick refinement, no polish.

In-process:

    import sys; sys.path.insert(0, "/home/user/fan-cad/harness")
    import fanview as fv, score
    parts = fv.load_model(DIR)                       # or fv.parts_from_arrays(hub_tris, blade_tris, features)
    first = score.score_model(parts, views=score.resolve_views("01,02,05", "core"), fast=False)
    cams  = first["cams"]                            # same structure as cams.json["views"]
    s = score.score_model(parts, cams=cams, refit=False)       # ~0.1 s per photo, ~0.02 s per video view
    s = score.score_model(parts, cams=cams, refit=True)        # quick re-fit, ~0.15-0.3 s per view
    r = score.view_residuals(parts, "01", cams["01"], units="mm")   # signed residuals of one view
    v = score.residual_vector(parts, cams, units="mm")              # fixed-length vector, all views

`view_residuals` returns `r_i2m` (signed distance of the model silhouette at the N fixed image
boundary points; + = image outline outside the model = model too small there), `r_m2i` (same length:
for every image point the largest-magnitude signed image-mask distance of the model outline points
whose nearest image point it is; + = model sticks out; 0 if none), `fixed` = both concatenated and
clipped (constant length for a scene), and the raw model outline points with their fan-frame 3-D
position and part id (0 hub, 1+k blade k).

## Conventions

* Pixel (u, v) = (column, row), origin at the centre of the top-left pixel. Rendered masks cover the
  pixels whose centre lies inside the projected triangle. A view resized by s uses
  `Camera.scaled(s)`: `f*s`, `c' = (c + 0.5)*s - 0.5`.
* Pinhole, OpenCV: `Xc = R X + t`, `u = f Xc/Zc + cx`, principal point `((W-1)/2, (H-1)/2)`.
* Fan frame mm, +Z out of the closed hub face. `mm per px = Zc / f` at the fan origin.
* Blade indices: `missing_model` are MODEL blade indices k (blade rotated by k*60 deg).
  `missing_screen` are the shared screen indices (0..5 clockwise on screen from the top-most tip).
  The fan is 6-fold symmetric, so for photos 02/05 the model always lacks blades (0, 1) and the
  choice among the 6 adjacent pairs is made by the camera azimuth, searched over the full turn.
* Elevation in `view`: angle of the camera above the fan's XY plane (+ = closed-face side).

## Cost function

Image side (static per scene): mask, sub-pixel boundary points P (contour_fan.json for photos if it
agrees with the mask, otherwise from the mask), signed distance field SDF_I (negative inside; exact
EDT, refined within 2 px of the edge from the Gaussian-blurred mask so that it is sub-pixel).
Valid region = not (mask_ignore dilated by 3 px for photos, 6 px for video) and not within 3 px
(photos) / 8 px (video) of the image border. Boundary points outside the valid region are dropped
on both sides; inside mask_ignore neither mask is trusted.

Reported metrics (`compare`):

* IoU of model mask and image mask over the valid region.
* model -> image: |SDF_I| at the sub-pixel model-outline points Q; image -> model: |SDF_M| at P,
  SDF_M from the rendered model mask. `boundary_*` = statistics over both sets pooled
  (mean, median, p90, p95, max), also in mm. Signed means tell which side is too large.
* `cost_px` = 0.5 mean(min(|d_m2i|, 30)) + 0.5 mean(min(|d_i2m|, 30)): robust symmetric chamfer
  distance.
* Candidate cameras (starts, polish steps) are RANKED by
  `rank_cost = cost_px + (1 - IoU) * mask_area / boundary_length + 0.5 * feature_cost`, where
  feature_cost is the confidence-weighted mean capped |reprojection residual| of the feature circles
  used in the fit. The area term is the mean outline displacement implied by the area mismatch; it
  keeps growing for gross errors (a blade where the image has none) where the capped chamfer
  saturates. Without it the wrong adjacent pair of missing blades can win in photos 02/05.

Fit (`fit_camera`), 7 dof in a decoupled parametrisation (log f, projection (u0, v0) of the fan
origin, log magnification f/Zc, rotation relative to the viewing ray):

1. Initialisation. Photos: pose from one hub ellipse (a model feature circle if features.json has a
   matching one, else the hub outline ellipse with the hub's own radius) for f in {0.8, 1.0, 1.3} H
   and both tilt solutions; azimuth scanned in 6 deg steps at 1/8 resolution (one 60 deg period, or
   the full turn when two blades are missing). Video: grid over elevation (5..85 deg in 10 deg
   steps, hemisphere from scene.json face_up, both if unknown) x azimuth (10 deg steps) x roll
   (15 deg steps), each aligned in position and scale to the mask by moments on the valid region and
   ranked by IoU at 1/8 resolution; 6 distinct best kept.
2. Each candidate is refined at 1/4 resolution, the best two at 1/2 and full resolution, by an
   ICP-like loop: render (z-buffer) -> 3-D points of the visible model outline -> robust least
   squares (scipy `least_squares`, soft-L1, scale 16 -> 3 px) on
   A) SDF_I sampled at the projected 3-D outline points,
   B) normal distance between each image boundary point and its nearest projected outline point,
   C) hub feature-circle reprojection residuals against `hub_edges.npz` points (photos; features
      with confidence >= 0.3 and is_sharp_edge; weight sqrt(confidence)),
   D) focal prior: log f ~ N(log f0, sigma): video f0 = 1.0 W, sigma 0.15, bounds [0.7, 1.3] W;
      photos f0 = 1.0 x long side, sigma 0.30, bounds [0.5, 2.0] x long side.
   Coarse levels use a vertex-clustered copy of the mesh (error below half a pixel of that level).
3. Derivative-free polish (Nelder-Mead, 40 evaluations; photos at 1/2 resolution) of the rendered
   rank_cost; accepted only if rank_cost at full resolution improves. On by default in the CLI and
   in `fit_camera`, off in `score_model` (pass polish=True) and with `--fast` / `--no-polish`.

## Checks

* `ruler_check` (photo 01): bench = plane perpendicular to Z through the lowest model point; the
  rule's graduated face is `assumed_rule_thickness_mm` above it. All ticks of ruler.json are
  back-projected, an affine map (value_in, frac_across) -> plane is fitted: `mm_per_inch`,
  `scale_correction = 25.4 / mm_per_inch` (factor by which the MODEL must be scaled), rule width,
  mm/inch of the low and high half of the rule (they differ when the plane tilt is wrong).
  `free_plane`: the rule homography decomposed with the fitted intrinsics gives the rule plane in
  true mm, free in tilt and offset; the model is scaled so that its lowest point touches that plane.
  Reported: its scale_correction, the tilt between bench normal and fan axis, rule width.
* `loose_blade_check` (photos 02, 05; needs blade_cut.stl): camera of the fan fit fixed, bench as
  above, 6-dof pose of the blade fitted to mask_loose_blade (24 in-plane rotations x both faces at
  1/4 resolution, 3 best refined), soft penalty 0.5 px-equivalent per px of lowest-point height.

## Self test

`selftest.py` renders a procedural fan with known cameras and requires: photo-like IoU > 0.98,
boundary mean < 0.6 px, f within 10 %, rotation within 1.5 deg; video-like (global search) IoU >
0.96, rotation within 4 deg modulo 60 deg; ruler scale_correction within 0.5 %; loose blade IoU >
0.97. The synthetic model is exact, so this validates the optimiser and the conventions, NOT the
accuracy reachable with an imperfect model.

## Limitations

* f is weakly observable from silhouettes. With an inexact model it trades against distance and
  shape error and can drift toward a bound; the photo prior is deliberately weak. Compare
  `f_over_long_side` across models before trusting distances or `ruler_check`.
* Silhouette-only cost: geometry inside the outline (camber, hub recess, underside ribs) is checked
  only through the hub feature circles and by eye in the overlays (cyan edges).
* The model outline is assumed to be the image outline: cast shadows, motion blur (video masks are
  uncertain by 2-5 px at 4x) and mask errors enter the score directly. Photos 02/05: blade 1 has a
  sawn root corner and may be displaced; the removed blades' stubs are in mask_ignore.
* A model part lying wholly inside mask_ignore or outside the image is not penalised.
* Video views with a large ignored boundary fraction (v0077, v0086, ...) constrain the camera
  poorly; their viewpoint can be wrong by many degrees with a crude model. `ignored_boundary_fraction`
  is reported per view.
* Symmetric local minima: the azimuth is only defined modulo 60 deg for the intact fan; near
  top-down views roll and azimuth are degenerate (harmless).
* ruler_check assumes the fan rests on the bench with its axis perpendicular to it; photo 01 probably
  violates this (fan lifted by the caliper), see `free_plane.tilt_to_fan_axis_deg`.
* Without gcc the rasteriser falls back to an OpenCV painter's algorithm: about 5x slower, coverage
  dilated by ~0.5 px, depth constant per triangle. Set FANVIEW_NO_C=1 to force it.
* Scene data are read from `work/` at load time and cached per process; `score.get_scene` reloads
  when the files' modification times change.
