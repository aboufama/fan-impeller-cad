
// ---------------- tools: harness + geometry kernel ----------------
const MODEL_INTERFACE = `
Harness model interface (what the scoring harness in ${ROOT}/harness consumes; it is being written right now by another agent): a model directory with hub.stl (the hub), blade.stl (ONE blade including its root; the fan is hub + that blade rotated about Z by k*60 deg, k = 0..5), optional features.json {"circles": [{"name": <canonical hub feature name>, "r": mm, "z": mm}, ...]} and optional blade_cut.stl (one blade as sawn off at its root). All in the fan frame, mm.
`

const kernelTask = CONTEXT + `
## Your task: the parametric geometry kernel -> ${ROOT}/model/ (fanmodel.py, cad.py, tests, default parameters)

The team will fit a parametric 3D model of the fan to the photos (hundreds of thousands of evaluations) and then export exactly the fitted geometry as CAD (STEP + STL). You build the single geometry kernel that both uses: one JSON parameter set -> (a) a fast numpy triangle mesh, (b) characteristic curves for fast silhouette residuals, (c) a CadQuery/OCP B-rep solid of the SAME geometry. The measurements are still being produced by other agents; you need only the conventions above and the rough dimensions below for defaults. Everything must be driven by parameters so that fitted values can be dropped in later. You do not measure photos in this task.

### Rough dimensions (defaults only; fitted values replace them later)
Hub: outer diameter ~78.5 mm; outer wall from the flat annular top face (z = 0) down to the bottom rim at z ~ -26 mm, slight draft possible; rounded outer shoulder (fillet ~3.5 mm); flat annular top face; central recess (top edge diameter ~54, floor edge diameter ~52, depth ~2-3 mm, sloping wall); 3 small dimples on the recess floor at r ~ 21 mm, 120 deg apart; conical central boss rising from the recess floor (base diameter ~29.5, top diameter ~24.4, flat top ~1-2 mm ABOVE the annular face); bore ~5 mm, D-shaped (about 4.4 mm across the flat), blind or through. Underside (a video-informed guess, low importance): open thin-walled cup (wall ~2 mm), central shaft sleeve (outer diameter ~0.15 x hub diameter), 6 radial ribs at 60 deg from the sleeve to 6 small posts near the wall (post circle radius ~0.76 x hub outer radius, post diameter ~0.035 x hub diameter), possibly an inner ring.
Blades: six, tip radius ~106 mm. Each blade is a thin shell, thickness ~1.5 mm; its flat pattern is ~66 mm long from the root cut to the tip, ~61 mm wide at about mid-span, ~38 mm at the root, with a broad rounded tip (5 mm inboard of the tip it is still ~34 mm wide). Cross-sections (cuts across the blade every 10 mm of span) are gently S-shaped (reflexed) camber lines, a few percent of chord deep. The blades are pitched and somewhat twisted: seen from +Z, the counter-clockwise edge of each blade is the raised one (higher z, reaching about hub-top level) and the clockwise edge is the low one (it reaches somewhat below the hub's bottom rim; the fan rests on those edges when it lies closed-face-up on a bench). The root attaches along a slanted line across the hub's outer wall.

### Geometry definition (mandatory: mesh and CAD must be the same mathematical geometry)
- Blade-pattern frame (x, y), mm: origin at the midpoint of the root cut, +y toward the tip along the blade's long axis, +x toward the RIGHT blade edge when looking at the +Z face with the tip up. (With the tip pointing radially outward and viewed from +Z, "right" is the clockwise side, so by default the x < 0 edge is the raised one.)
- Blade mid-surface: ONE tensor-product B-spline surface S(x, y) -> R^3 (fan frame, mm) over a rectangle of the pattern frame (default about [-38, 38] x [-12, 72]; the part with y < 0 lies inside the hub and only guarantees overlap), bicubic, clamped uniform knots, control net of configurable size (default 6 x 7 control points, each a free 3D point). The mapping should be close to an isometry (pattern mm = arc length on the surface), but this is a soft property the fitters will regularise, not a constraint of the kernel.
- Blade outline: a closed smooth curve in the pattern plane, a periodic cubic B-spline defined by K control points (default K ~ 20, configurable), which trims the mid-surface. The visible root line is where the blade meets the hub's outer surface.
- Blade solid: the trimmed mid-surface thickened symmetrically (+-t/2 along the surface normal); t = t0 by default with an optional smooth variation along y; square rim by default, optional rounded rim.
- Blade k = blade 0 rotated by k*60 deg about Z (plus a global azimuth parameter).
- Hub: a solid of revolution from a parametric profile (named dimensions -> ordered (r, z) vertices with fillet radii -> arcs), with the D-bore, the 3 dimples, and the optional underside details (sleeve, ribs, posts, ring).
- A convenience layer design_to_surface(design): builds the control net from intuitive per-station parameters (for stations along y: the 3D position of the chord mid-point in cylindrical coordinates (r, theta, z), the pitch angle of the chord relative to the rotor plane, lean/sweep, and camber-line coefficients able to represent S-shapes) by least-squares fitting the control net to the lofted grid. Fitters will start from it and then move control points directly.

### Deliverables
A. ${ROOT}/model/fanmodel.py (pure numpy/scipy, no CAD imports, importable in under 1 s):
 - default_params() -> nested JSON-serialisable dict; load_params/save_params; pack(params, spec)/unpack(vector, params, spec) to flatten any chosen subset of parameters into a vector with bounds for optimisers.
 - hub_profile(params) -> resolved (r, z) polyline; hub_mesh(params, n_seg=128, underside=False|True); hub_features(params) -> named circles (canonical names used by the scene files: wall_bottom_rim, recess_top_edge, recess_floor_edge, boss_base, boss_top_edge, bore, plus the widest wall circle and the shoulder tangent circle under descriptive names).
 - blade surface evaluator: positions, first derivatives, unit normals at arbitrary (x, y); blade_mesh(params, k=0, res=...) -> (M,3,3) triangles of a closed, consistently outward-oriented thin solid (both faces + rim) with FIXED topology for a fixed resolution (use a star-shaped or mapped-disc parametrisation of the outline interior so vertices move smoothly with the parameters); the vertex positions of the mid-surface samples are LINEAR in the control points for a fixed outline: precompute and expose that basis matrix so optimisers can get exact Jacobians cheaply.
 - blade_rim_curves(params, n) -> 3D polylines of the rim (mid-surface, +t/2 face and -t/2 face) with their pattern coordinates, surface normals and in-surface outward directions; section_curve(params, y, n) -> the mid-surface curve along the pattern line y = const (the saw cuts were made along such lines), in 3D and as a 2D profile developed into its best-fit plane (chord-normalised, for comparison with the strip photos); flat_pattern(params) -> the outline polygon in pattern mm plus isometry-defect statistics of the mapping (first fundamental form E-1, F, G-1 over the blade); root_curve(params) -> the intersection polyline of the mid-surface with the hub's outer surface; fan_mesh(params, missing=()) -> dict of parts and the merged triangle array; lowest_point / axial extent helpers.
 - export_model_dir(params, dir): writes hub.stl, blade.stl, blade_cut.stl (the blade cut along the pattern line y = y_cut, default 0), features.json and params.json for the harness.
 - Speed targets (single thread): fan_mesh at the default resolution (about 3-6k triangles per blade) under 30 ms, rim curves under 5 ms.
B. ${ROOT}/model/cad.py: build_cad(params, underside=True) -> one CadQuery solid. Construct the blade from the SAME B-spline (build the OCP Geom_BSplineSurface directly from the kernel's knots and control points; the outline as a Geom2d B-spline curve in the surface's own (u, v) = (x, y) parameter space -> edge on surface -> trimmed face -> thicken +-t/2), the hub by revolve + fillets + recess + boss + D-bore + dimples + underside details; fuse the 6 blades to the hub, remove the blade roots that protrude into the cup interior; the result must be ONE valid solid (check isValid(), exactly one Solid, sensible volume). export(params, out_dir): fan.step, fan.stl (deflection <= 0.02 mm), plus hub-only and single-blade STEP. If thickening the trimmed face proves fragile, fall back automatically (and report it) to thickening the untrimmed patch and intersecting it with a prism swept from the outline along the mean surface normal. A feasibility probe of the spline-face -> thicken -> fuse -> STEP route exists at ${ROOT}/work/probe/probe_blade.py (it worked; read it first). verify_cad_vs_mesh(params): two-sided sampled distance between the CAD tessellation and the fast mesh: must be under 0.05 mm on the faces (state the rim deviation separately).
C. ${ROOT}/model/tests/test_model.py, run and passing: mesh watertightness and outward orientation (trimesh), default chirality (counter-clockwise edge raised, seen from +Z), exact-Jacobian check of the linear basis, section_curve / flat_pattern sanity on an analytically known surface (e.g. a cylinder patch: isometry defect ~0, section = circular arc), CAD validity for the default parameters AND for at least 20 random smooth perturbations of control net and outline (report the failure rate and fix causes), CAD-vs-mesh deviation, timings.
D. A default model: python3 ${ROOT}/model/fanmodel.py --export ${ROOT}/model/default writes the harness files; python3 ${ROOT}/model/cad.py --params ${ROOT}/model/default/params.json --out ${ROOT}/model/default writes STEP/STL. Render preview PNGs of the default fan (top view, an oblique view with the camera tilted about 28 deg from the axis as in photo 01, a side view, the underside) with a simple rasteriser or matplotlib and LOOK at them: it should already resemble the fan in ${ROOT}/photos/01.png (compare side by side) in proportions, blade shape and twist sense.
E. ${ROOT}/model/README.md: parameter schema, conventions, API, performance, limitations.
` + MODEL_INTERFACE + `
Budget up to about 60 minutes; prioritise A (correct, fast, well-tested) then B, C, D, E.
`

const kernelReviewTask = CONTEXT + `
## Your task: adversarially test and harden the geometry kernel in ${ROOT}/model/ (you may modify files there)

Another agent just wrote fanmodel.py (parameters -> fast numpy mesh, rim curves, sections, flat pattern), cad.py (the same parameters -> CadQuery solid, STEP/STL) and tests (read README.md first, then the code). The numeric fit and the final CAD both depend on it, and nobody has checked it. Try hard to break it; write your own independent tests in ${ROOT}/model/tests/ (prefix review_). Hunt in particular for:
- Mesh/CAD mismatch: the fast mesh and the CAD solid must be the same geometry (independently sample both; faces within 0.05 mm; check the rim, the blade/hub junction, the root trimming inside the cup, and that blade k really is blade 0 rotated by k*60 deg in both).
- B-spline evaluation errors (knot vectors, clamping, parameter scaling between pattern mm and (u, v), derivative and normal sign), outline trimming errors (periodic spline closure, self-intersection handling, orientation), thickness offset direction, non-watertight or inward-facing triangles, degenerate triangles at the outline, topology changing with parameters.
- Chirality and conventions: +Z out of the closed hub face; pattern +x = clockwise side seen from +Z with the tip outward; default raised edge = counter-clockwise edge; hub feature names and heights (z = 0 at the annular top face; recess goes DOWN, boss top ABOVE the face).
- Robustness of the CAD route: at least 50 random smooth perturbations (control points up to +-4 mm, outline points up to +-3 mm, thickness 1.0-2.0 mm, twist changes) plus strongly twisted/cambered cases: failure rate of the primary route and of the fallback, validity (one solid), time per build. Fix what fails.
- The helper functions the fitters will rely on: exact-Jacobian basis, rim curves (ordering, normals, outward directions), section_curve developed profiles, flat-pattern isometry statistics, root_curve, pack/unpack round trips and bounds, export_model_dir file contents (STL units mm, triangle orientation).
- Performance against the stated targets under OMP_NUM_THREADS=1.
- Harness compatibility: if ${ROOT}/harness/score.py already exists when you get there, run it on ${ROOT}/model/default with --photos 01 --video none and check that the files load and the result is sane (the default model is NOT fitted, large errors are expected); if it does not exist yet, validate the exported files against the interface below instead.
Fix every bug in place, re-run all tests, keep README.md accurate. Final report: bugs found and fixed, residual weaknesses, measured deviations and timings.
` + MODEL_INTERFACE + `
Budget up to about 40 minutes.
`

const HNOTE = `
- A geometry-kernel agent is concurrently writing ${ROOT}/model/ (a parametric fan generator that will export model directories in exactly the interface described in your task). You do not depend on it; build and test with your own baseline model.
- Because the machine is crowded, make fit_camera economical: coarse-to-fine on downsampled masks first, few full-resolution refinements, and keep the default test sizes in selftest.py modest (a fuller sweep behind a --thorough flag).
`

const harnessP = (async () => {
  const built = await agent(harnessTask + SHARED + HNOTE, { label: 'harness:build', phase: 'Harness', schema: REPORT })
  const tested = await agent(harnessTestTask + SHARED, { label: 'harness:adversarial-test', phase: 'Harness', schema: REPORT })
  return { built, tested }
})()
const kernelP = (async () => {
  const built = await agent(kernelTask + SHARED, { label: 'kernel:build', phase: 'Geometry kernel', schema: REPORT })
  const reviewed = await agent(kernelReviewTask + SHARED, { label: 'kernel:adversarial-test', phase: 'Geometry kernel', schema: REPORT })
  return { built, reviewed }
})()
const [harness, kernel] = await Promise.all([harnessP, kernelP])
return { harness, kernel }
