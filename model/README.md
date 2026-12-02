# fan-cad geometry kernel

One JSON parameter set -> (a) fast numpy triangle meshes, (b) characteristic curves for
silhouette / section residuals, (c) a CadQuery/OCP B-rep solid of the same geometry.

| file | purpose |
|---|---|
| `fanmodel.py` | the kernel: pure numpy, no CAD imports, imports in ~0.1 s |
| `cad.py` | B-rep construction, STEP/STL export, CAD-vs-mesh verification |
| `render.py` | painter's-algorithm preview renderer (pinhole camera of the team convention) |
| `tests/test_model.py` | tests; results in `tests/results/`, summary in `tests/test_report.json` |
| `default/` | default model: harness files, STEP/STL, previews |

```
python3 fanmodel.py --export default                      # hub.stl blade.stl blade_cut.stl features.json params.json
python3 cad.py --params default/params.json --out default # fan.step fan.stl hub.step blade.step blade_trimmed.step cad_report.json
python3 render.py --params default/params.json --out default
python3 tests/test_model.py            # kernel tests + CAD default + CAD-vs-mesh  (~2 min)
python3 tests/test_model.py --kernel   # kernel tests only (~3 s)
python3 tests/test_model.py --perturb 0 8   # CAD validity of random perturbations (seeds 0..7)
python3 tests/test_model.py --summary  # merge stored results -> tests/test_report.json
```

## Conventions

* **Fan frame** (mm, right-handed): Z = rotation axis, +Z out of the closed hub face; origin on
  the axis in the plane of the flat annular top face (z = 0). Hub wall goes down to
  `hub.z_bottom` (< 0); the boss top is at `z = +hub.boss_height`.
* **Blade pattern frame** (x, y) mm: origin at the midpoint of the root cut, +y toward the tip,
  +x toward the RIGHT edge when looking at the +Z face with the tip up (= the clockwise side
  seen from +Z). By default the x < 0 edge (counter-clockwise side) is the raised one.
  The surface normal `Su x Sv` points to the +Z side.
* **Blade k** = blade 0 rotated by `global.azimuth_deg + k*360/n_blades` about +Z,
  **counter-clockwise seen from +Z**. (The scene files index blade positions clockwise on
  screen; that mapping belongs to the scene, not to the kernel.) With azimuth 0 and the default
  design, blade 0 points along +X.
* Cameras (only `render.py`): `X_cam = R X_fan + t`, OpenCV axes, principal point at the image
  centre.

## Geometry definition

**Blade mid-surface**: ONE tensor-product B-spline `S(x, y) -> R^3` over the rectangle
`blade.surface.x_range x y_range` (default [-38, 38] x [-12, 72]), degree 3, clamped uniform
knots (`clamped_uniform_knots(n, 3, lo, hi)`), control net `blade.surface.ctrl[i][j] = [X, Y, Z]`
(i along x, j along y; default 6 x 7; any size >= 4 x 4). Flattening used everywhere:
`ctrl.reshape(-1, 3)`, index `i*nv + j`. (x, y) outside the rectangle are clamped.

**Outline**: closed uniform periodic cubic B-spline in the pattern plane with K control points
`blade.outline.ctrl` (default K = 20, any K >= 4); span j uses poles j..j+3 (mod K), parameter
s in [0, K). Either orientation is accepted (sampled counter-clockwise internally). It must
stay inside the surface rectangle and be star-shaped about `blade.outline.center` (default:
mean of the control points) - `check_params()` reports violations.

**Blade solid**: the trimmed mid-surface thickened by +-t/2 along the unit normal; rim = ruled
surface along the normal over the outline (square rim). `t = blade.thickness`; optional smooth
taper `t(y) = t0 + (thickness_tip - t0) * smoothstep(y / thickness_y_tip)`; optional rounded
rim corners `blade.rim_round` (radius <= 0.49 t).

**Fast mesh of the blade** (fixed topology for a fixed resolution `res = (n_theta, n_rings)`,
default (96, 12) -> 4608 triangles): mapped disc `centre + rho_j * (C(s_i) - centre)` with the
outline sampled at fixed curve parameters `s_i`, so vertices move smoothly (linearly) with the
outline control points, and the mid-surface samples are **linear in the control net**:
`mid = A @ ctrl.reshape(-1, 3)` with `A = blade_basis(params)["A"]` (also `Au`, `Av` for the
derivatives; cached per outline). Solid vertices = `[mid + h n ; mid - h n]`, faces
`blade_basis(...)["faces"]`.

**Hub**: solid of revolution of a profile built from named dimensions (ordered (r, z)
vertices with fillet radii, resolved to lines + arcs; the mesh samples the arcs, the CAD uses
the exact arcs), D-shaped bore (`bore_d`, `bore_across_flat`, `bore_flat_angle_deg`,
`bore_depth` = null for through), 3 dimples (CAD only), underside (thin-walled cup, stepped
ceiling, shaft sleeve, radial ribs, posts, inner ring). `draft_deg > 0` widens the wall toward
the bottom rim; `r_outer` is the wall radius at the virtual sharp top corner (z = 0).

## Parameter schema (`default_params()`)

```
meta      {units, schema, note}
global    {n_blades: 6, azimuth_deg}
hub       r_outer, z_bottom, draft_deg, shoulder_fillet,
          recess_r_top, recess_r_floor, recess_depth, recess_top_fillet, recess_floor_fillet,
          boss_r_base, boss_r_top, boss_height (top of boss above z=0), boss_top_fillet, boss_base_fillet,
          bore_d, bore_across_flat, bore_flat_angle_deg, bore_depth (null = through),
          n_dimples, dimple_r, dimple_d, dimple_depth, dimple_angle_deg,
          wall_t, top_t, sleeve_d, sleeve_z_end,
          n_ribs, rib_t, rib_z_end, rib_angle_deg, post_circle_r, post_d, post_z_end,
          ring_r, ring_t (0 = no ring), ring_z_end
blade     thickness, thickness_tip (null = constant), thickness_y_tip, rim_round, y_cut,
          surface {degree: 3, x_range, y_range, ctrl[nu][nv][3]},
          outline {ctrl[K][2], center (null = mean of ctrl)}
design    stations_y[], r[], theta_deg[], z[], pitch_deg[], yaw_deg[], lean_deg[],
          half_chord[], camber[][]          (optional convenience layer, see below)
```

`design` is NOT read by the geometry functions; only `blade.surface.ctrl` is. Call
`apply_design(params)` to regenerate the control net from `design`.

### Convenience layer `design_to_surface(design, surface, nu, nv)`

Per station (pattern y = `stations_y[s]`; natural cubic interpolation between stations, linear
extrapolation outside): chord mid-point in cylindrical coordinates (`r`, `theta_deg`, `z`);
chord direction = clockwise tangential (-e_theta), rotated by `yaw_deg` about Z (sweep of the
chord line; > 0: clockwise end further out), then pitched by `pitch_deg` against the rotor
plane (> 0: counter-clockwise edge raised); camber direction n perpendicular to the chord
(+Z-ish), tilted by `lean_deg` about the chord; camber line
`h(xi) / (2 w) = (1 - xi^2) * sum_k camber[k] * xi^k`, `xi = X / w`, `w = half_chord`
(`camber[0]` = arc camber as a fraction of the chord, > 0 bulges toward +n; `camber[1]` =
S-shape / reflex; more coefficients allowed), continued by its end tangents for |xi| > 1.
The section is parametrised by its arc length x (pattern mm = arc length across the blade).
The lofted grid is fitted by least squares; `design_to_surface` returns the control net and
the fit residual (default design, 6 x 7 net: see `tests/results/kernel.json`).
`fit_control_net(G, x, y, surface, nu, nv)` fits any grid; `outline_from_polygon(poly, K)`
fits the periodic outline to a measured flat outline (reports rms / max error; tight corners
need a larger K).

## API (`fanmodel.py`)

| function | returns |
|---|---|
| `default_params()`, `load_params(f)`, `save_params(p, f)` | nested JSON-serialisable dict (atomic writes) |
| `pack(params, spec)` -> `(x0, lo, hi, names)`; `unpack(x, params, spec)` -> new params | spec entries: path string or `{"path", "idx", "lo", "hi", "delta", "scale"}`; e.g. `"hub.r_outer"`, `{"path": "blade.surface.ctrl", "delta": 3.0}` |
| `hub_profile(params, underside=False, outer_only=True)` | resolved (r, z) polyline; `hub_profile_segments` gives the exact lines / arcs |
| `hub_mesh(params, n_seg=128, underside=False)` | (M,3,3) closed outward triangles (cached per hub parameters); `hub_mesh_parts` lists the components |
| `hub_features(params)` | `{"circles": {name: {r, z, virtual}}, "dimples": [...], "bore": {...}}`; names: `wall_bottom_rim`, `recess_top_edge`, `recess_floor_edge`, `boss_base`, `boss_top_edge`, `bore`, `wall_widest`, `shoulder_tangent_on_wall`, `shoulder_tangent_on_top`, `outer_radius_at_top_face_plane` (virtual corner), `wall_bottom_rim_inner`, `sleeve_end_outer` |
| `hub_outer_radius(params, z)` | radius of the outer surface (shoulder + wall) at height z |
| `Blade(params)` | numeric view: `.eval(x, y)` -> S, Su, Sv, n; `.basis(x, y, du, dv)`; `.outline(s, deriv)`; `.thickness(y)`; `.ku`, `.kv`, `.P` |
| `blade_eval(params, x, y, k=0)` | positions, d/dx, d/dy, unit normals of blade k |
| `blade_basis(params, res=None)` | `xy`, `A`, `Au`, `Av`, `faces`, `n_mid`, `boundary`, `half_thickness` |
| `blade_mesh(params, k=0, res=None, return_vertices=False)` | (M,3,3) closed thin solid (+t/2 face, -t/2 face, rim) |
| `blade_cut_mesh(params, k=0, res=None, y_cut=None)` | the blade sawn off along the pattern line y = y_cut |
| `blade_rim_curves(params, n=200, k=0)` | `xy`, `mid`, `top`, `bot`, `normal`, `tangent`, `outward`, `half_thickness` (counter-clockwise in the pattern) |
| `section_curve(params, y, n=101, k=0)` | 3D polyline along y = const between the outline edges; `profile` = (xi, eta) chord-normalised in the best-fit plane (xi from the x<0 end, eta > 0 on the +n side); `chord_mm`, `arc_mm`, `max_camber`, `pitch_deg`, `chord_mid`, `out_of_plane_rms_mm` |
| `flat_pattern(params, n=400, y_min=None)` | outline polygon in pattern mm, area, widths every 10 mm, isometry defect (`E-1`, `F`, `G-1`: mean / rms / max over the blade) |
| `root_curve(params, n=61, k=0)` | intersection of the mid-surface with the hub's outer surface: `xy`, `points`, `valid`, `on_wall` |
| `fan_mesh(params, missing=(), res=None, underside=False)` | `{"hub", "blades": {k: tris}, "tris", "part"}` |
| `lowest_point(params)`, `axial_extent(params)` | min-z point (bench contact when lying closed-face-up), z range, tip radius |
| `export_model_dir(params, dir)` | harness directory: `hub.stl`, `blade.stl` (blade 0 with its root), `blade_cut.stl`, `features.json`, `params.json` |
| `check_params(params)` | list of warnings (outline outside the patch, not star-shaped, degenerate surface) |

`cad.py`: `build_cad(params, underside=True)` -> one `cq.Solid`; `build_cad_info(...)` ->
(solid, report); `build_blade(params, method="auto")`; `build_hub(params, underside, dimples)`;
`export(params, out_dir)`; `verify_cad_vs_mesh(params)`.

## CAD construction

Blade routes, tried in this order, the one used is reported in `info["blade"]["method"]`:

1. **shell** (default): the +t/2 and -t/2 faces are bicubic B-spline surfaces over the SAME
   (x, y) rectangle as the kernel surface, least-squares fitted to `S +- t(y)/2 n` on a refined
   knot vector (kernel knots doubled + subdivision; error < 2e-4 mm, reported); the outline is
   the kernel's periodic B-spline as a `Geom2d_BSplineCurve` in (u, v) = (x, y) ->
   edge on surface -> trimmed face; rim = ruled surface between the two rim edges; sewing ->
   solid. Pure B-spline geometry, supports the thickness taper.
2. **thicken**: trimmed face on `Geom_OffsetSurface(S_kernel, -t/2)`, BRepOffset thickening
   (constant thickness only; result contains offset surfaces).
3. **prism**: thickened untrimmed patch intersected with a prism swept from the outline along
   the mean surface normal (rim follows the mean normal instead of the local one).

All three routes produce a valid solid of the right volume for the default parameters. Then:
the blade is cut by the cup cavity (and by the cylinder of the bottom-rim radius below the
rim), copied n times, and fused with the hub (general fuse with oriented-bounding-box
filtering; fuzzy tolerances 1e-5 .. 1e-3 are tried when the plain fuse is not valid). The
result is checked: exactly one solid, `BRepCheck` valid. `ShapeUpgrade_UnifySameDomain`
(`clean()`) is applied only when the result stays valid.

## Performance (single thread, shared machine)

See `tests/results/kernel.json` -> `test_timings` for the numbers measured on this machine:
`fan_mesh` (hub + 6 blades, 32k triangles) ~2 ms with a cached outline, a few ms when both
control net and outline change; `blade_rim_curves(n=200)` ~0.2 ms. CAD: blade ~0.5 s, whole
fan ~8-12 s, `verify_cad_vs_mesh` ~40 s.

## Limitations / things to know

* The fast-mesh rim is the polygon inscribed in the outline (96 samples): it is up to
  ~0.06 mm inside the true rim at the tightest curvature (reported separately by
  `verify_cad_vs_mesh`; < 0.005 mm at res (384, 48)).
* `blade.stl` / the fast blade mesh include the root part inside the hub (y < 0 down to the
  outline's lower edge); with the default outline it pokes ~5 mm into the cup interior, which
  only an underside view can see. The CAD removes it (`blade_trimmed.step`).
* The mesh hub with `underside=True` is a union of closed, overlapping components (body, ribs,
  posts, ring): watertight per component, volume over-counted in the overlaps.
* The dimples exist only in the CAD (0.3 mm deep by default); `features.json` lists their centres.
* `rim_round`: implemented in the mesh (3 extra rings); in the CAD it is an edge fillet attempt
  on the rim edges (reported in the blade info, square rim kept if the fillet fails).
* The pattern -> surface map is NOT constrained to be an isometry; `flat_pattern()` reports the
  defect so that fitters can regularise it.
* `root_curve` uses the crossing closest to y = 0 for each x and assumes one crossing per x.
* BRepGProp volumes are unreliable on these trimmed B-spline faces (1-3 % errors observed), so
  all reported CAD volumes come from a 0.01 mm tessellation.
* Underside dimensions (sleeve, ribs, posts, ring) and all default values are placeholders,
  not measurements.
