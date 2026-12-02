
// ---------------- fit stage ----------------
const STATE = `

## State of the project (overrides the briefing where they differ)
Measurement is essentially done and the tools exist. Everything is under ${ROOT}:
- work/scene01, scene02, scene05: per-photo metrology. Read scene.json first. mask_fan.png = fan silhouette (ground truth for the fit), mask_ignore.png = unreliable boundary, contour_fan.json, hub.json + hub_edges.npz (ellipses and edge points of the hub rings), blades.json (tips, junctions, per-blade contour ranges), scale.json, verify_report.json (what an independent auditor changed; may still be appearing); 01 also ruler.json; 02/05 also strips.json, loose_blade.json, mask_loose_blade.png, stub.json and rectified *_outline_mm.json.
- work/hub/hub_profile.json (+ overlays): joint 3-photo fit of the hub: feature radii and heights in mm, a revolve profile, per-photo cameras (f, R, t; rotation about Z arbitrary), scale analysis.
- work/planform/planform.json: the blade's flat-pattern outline in the blade-pattern frame, cut-line positions and widths, strip table.
- work/profiles/sections.json (reconciled; may appear while you work) and work/profiles/pNN.json (per-photo traces): camber-line shapes of the blade cross-section at the saw cuts, their orientation, blade thickness (~1.5 mm).
- work/edges01, edges02, edges05 (edges.json, edge_map.png; may still be appearing): interior edges traced inside the silhouette: blade edges seen against the hub, hub outline against blades, root lines on the hub wall, rim-face bands (thickness), and for 02/05 the cut scars of the removed blades on the wall (they show where and at what inclination a root attaches). Use them as soon as they exist, at least for the root line and for checking internal edges.
- work/video: 33 selected video views (frame_4x.png 896x512, mask_fan.png, mask_ignore.png, scene.json), video_views.json (with a "core" subset of 12), video_notes.json. Low resolution (1 native px is about 2 mm on the fan), many low side views have most of their boundary ignored: weak constraints, good sanity checks of axial extent and pitch.
- measurements.json / MEASUREMENTS.md: reconciled master spec; may not exist yet. Use it if present.
- model/ (README.md first): the geometry kernel. fanmodel.py: parameters -> fast numpy mesh, rim curves, sections, flat pattern, export_model_dir(); cad.py: the same parameters -> CadQuery solid / STEP. It is being adversarially tested in parallel and may receive bug fixes: import it from its location (do not copy it), and re-run your final export at the end.
- harness/ (README.md first): the scoring harness (fanview.py library, score.py CLI). It is the team's official yardstick and produces the overlay images reviewers will judge. It may still be under adversarial test while you start: if it is missing or broken at some moment, carry on with your own loss and score with it as soon as it works.

Facts established so far (verify against the files, they hold the details):
- Scale gauge: silhouettes cannot fix absolute size. Take the hub outer diameter from work/hub/hub_profile.json (about 78.5 mm, ruler- and strip-based) and keep it FIXED; everything else scales with it.
- Photo 01: intact fan, 6 blades; blade index 3 is the marked blade (its ink notches were bridged in the mask); blade 5 lies on a caliper jaw and the tip of blade 1 touches a steel bar; the fan is tilted a few degrees relative to the bench (irrelevant for the fit: cameras are free).
- Photos 02 and 05: blade positions 2 and 3 are removed (stubs and scars remain, covered by mask_ignore). Blade 1 is partly detached: a saw kerf runs into roughly a third of its root from its clockwise corner, so its root region is unreliable and the whole blade may be slightly displaced: down-weight blade 1 in these two photos and report its residuals separately.
- Chirality: seen from +Z (the closed hub face, which faces the camera in all three photos), the counter-clockwise edge of each blade is the raised one.
- Camera tilts (axis to viewing ray): about 29 deg (01), 27-28 deg (02), 17-20 deg (05); f around 0.65-0.75 x image height for 01 and around 1.0 x for 02/05. The photos are crops of phone pictures, so the principal point is NOT necessarily at the image centre: you may free (cx, cy) with a weak prior toward the centre if the residuals call for it, and report it.
- Loose whole blade (photos 02/05): root chord ~38 mm, root-to-tip ~66.5 mm, max width ~60.6 mm; it probably lies with its -Z face up. Strips: tip cap ~5-6 mm, then five ~10 mm strips, root piece ~8.6 mm; saw kerf ~1 mm per cut.
- Tip circle diameter about 206-212 mm; hub wall height about 26 mm.
`

const FIT_COMMON = `
### What "best fit" means
The model is judged by projecting it over photos 01, 02 and 05: its silhouette must coincide with the fan's silhouette everywhere, its hub rings with the photographed rings, and its visible internal edges (blade edges seen against the hub or against other blades, root lines on the hub wall) with the photographed ones. Targets per photo, excluding ignore regions: symmetric boundary distance mean <= 1.0 px and p95 <= 3 px, hub ring residuals <= 1 px. Secondary: consistency with the strip cross-sections (camber shapes at the cuts), with the flat-pattern outline and cut widths, with the root attachment line seen on the hub wall, with the fan resting on its low blade edges, and with the video side views (axial extent, pitch). One blade shape, repeated 6 times at exactly 60 deg: do not fit blades individually (per-blade residuals are diagnostics: a pattern common to all blades at the same blade location is a shape error; a pattern varying with blade azimuth is a camera, pitch or height error; a single blade is a mask problem or physical damage).

### Rules
- Write only inside your own output directory. Do NOT modify ${ROOT}/model or ${ROOT}/harness or ${ROOT}/work. If the kernel cannot express something you need or has a bug, work around it in your own code and describe the needed change precisely in your report.
- All geometry you deliver must be a parameter set of the kernel (params.json loadable by fanmodel.load_params), so that CAD can be generated from it exactly.
- Unknowns: the blade control net and outline, blade thickness (prior 1.5 +- 0.3 mm), hub dimensions (start from hub_profile.json; small adjustments allowed, outer diameter fixed), one camera per photo (f, pose, optionally principal point), one camera per video view (fitted afterwards with the model fixed, or in an outer loop).
- Regularise sensibly (control-net smoothness, near-isometry of the pattern mapping, priors from sections and planform with weights reflecting their stated uncertainties) and show that the data terms, not the priors, determine what the photos can determine.
- Look at your results: after each major stage write overlay images (model outline over the photo, zoomed tiles) and READ them. Numbers alone have fooled previous agents.
- The machine is crowded: time your loss function early and design the optimisation around its cost (analytic or semi-analytic Jacobians where possible, coarse-to-fine, few free parameters first).

### Deliverables (in your output directory)
- params.json (kernel format), cams.json (harness format, all scored views), model/ (export_model_dir output: hub.stl, blade.stl, blade_cut.stl, features.json).
- score/ : the harness's own output for your final model on photos 01, 02, 05 and on all video views (python3 ${ROOT}/harness/score.py --model ... --photos 01,02,05 --video all --out ...), with overlays. If the harness refits cameras and gets a worse score than yours, investigate which is right.
- fit_report.json: final per-photo metrics (yours and the harness's), per-blade residual statistics, the list of free parameters and priors with weights, the optimisation history, model-vs-measurement comparisons (hub features; section camber at each cut vs sections.json; flat pattern outline and cut widths vs planform.json; tip radius; axial extent of the blades relative to the hub; lowest point; root line end heights), the ruler_check scale factor from the harness, and an honest list of where the model still deviates from the photos (with pixel locations) and why you think so.
- history/: snapshots for a process animation that will be rendered later: at least 20 parameter sets with their photo cameras (NNN_params.json + NNN_cams.json, kernel and harness formats, numbered in chronological order from the very first initial guess through the coarse and fine stages to the final result), plus history/index.json listing stage name, iteration and loss for each. Cheap to write: do it from inside your optimisation loops.
- Figures: residual maps per photo (signed distance along the boundary, colour-coded), sections comparison, planform comparison, a few video overlays including the lowest side views.
`

function fitTask(tag) {
  const dir = `${ROOT}/fit/${tag}`
  const strategy = tag === 'A'
    ? `### Your strategy: "measurement-first" (another agent works independently with a different strategy; do not look at ${ROOT}/fit/B)
1. Initialise from the measurements: hub from hub_profile.json; blade outline = planform.json outline; cameras from hub_profile.json with the rotation about Z set from the blade tip azimuths in blades.json; blade surface from the kernel's design layer (pitch, twist, axial position, lean, camber from sections.json if present, otherwise a gentle S).
2. Coarse stage: few global blade parameters (root and tip pitch, axial offset, lean/sweep, camber amplitude, overall outline scale in x and y) plus the three cameras, against the three photo silhouettes.
3. Fine stage: free the control net and the outline control points, with regularisation and with the section and planform priors. Recommended loss: sample the blade rim curves (both faces) and the hub's silhouette generator in 3D, project them, and use signed distances looked up in precomputed distance transforms of each photo's mask boundary (bilinear interpolation, robust loss); restrict to samples that are actually on the model's silhouette in that view (not hidden behind the hub or another blade, not inside the model's own silhouette), recomputing that visibility set by rendering every few iterations; add the reverse term (photo boundary points to the nearest projected model silhouette sample) so that nothing is left unexplained. This is cheap enough for dense finite differences or exact Jacobians through the kernel's linear basis. Alternate with camera refinement until converged.
4. Then use the harness as the judge, study residual maps, and iterate on whatever is systematically off (more control points where needed, thickness, hub shoulder, root region).`
    : `### Your strategy: "image-first" (another agent works independently with a different strategy; do not look at ${ROOT}/fit/A)
1. Cameras from the hub: take the hub and per-photo cameras from hub_profile.json, fix the rotation about Z from the blade tips. Because the fan has 6-fold symmetry, each photo shows the SAME blade from 6 (photo 01) or 4 (photos 02/05) different directions: transform the cameras into the frame of one reference blade to get about 14 calibrated views of a single blade.
2. Reconstruct the blade rim as a free 3D space curve directly from those 14 silhouettes, without using the planform or sections: e.g. initialise from a visual-hull / space-carving estimate or from a plane, then optimise a closed 3D spline so that its projections follow the blade outlines in all views (distance transforms of the mask boundary; handle the part hidden behind the hub and the ends where the rim meets the hub wall), jointly refining the cameras. Report the rim's 3D uncertainty (how much it moves when one photo is left out).
3. Span the rim with a smooth surface (minimal bending), then represent rim + surface in the kernel's parameters (fit the control net and the pattern outline; choose the pattern mapping as close to an isometry as possible). Only now compare with planform.json and sections.json as an independent validation, report the discrepancies, and then add the section camber shapes as soft constraints for the interior of the surface, which silhouettes cannot see.
4. Final joint refinement of all parameters and cameras on the three photos (rendered silhouettes, e.g. via the harness's residual functions or your own renderer), then use the harness as the judge, study residual maps and iterate on whatever is systematically off.`
  return CONTEXT + STATE + `
## Your task: fit the parametric fan model to the photos -> ${dir}/

${strategy}
` + FIT_COMMON + `
Budget up to about 80 minutes. If you are running out of time, deliver the best state with an honest report rather than an unfinished optimisation.
`
}

const judgeTask = CONTEXT + STATE + `
## Your task: judge and merge two independent fits -> ${ROOT}/fit/best/

Two agents fitted the parametric model independently: ${ROOT}/fit/A ("measurement-first": planform + sections + design layer, then refinement) and ${ROOT}/fit/B ("image-first": blade rim reconstructed from ~14 views, then the surface). Each directory has params.json, cams.json, model/, score/, fit_report.json and figures. Trust neither report.
1. Re-score both yourself with the harness from scratch (fresh camera fits, photos 01, 02, 05 and all video views) and also with each fit's own cameras; tabulate. READ the overlays, zoom tiles and diff images of both for all three photos and note, region by region (each blade's two edges and tip, the root junctions, the hub outline, the hub rings, internal edges), which one is closer to the photo.
2. Compare the two geometries in 3D: distance between the blade surfaces (map and statistics), rim curves, pitch/twist along the span, axial position, thickness, hub dimensions, cameras. Where they agree within ~0.5 mm the photos determine the shape; where they differ, find out which data decide it (leave-one-photo-out scoring, sections, planform, video side views) and say which is right.
3. Produce the merged best model: start from the better one, take over what the other does better (if any), and re-optimise jointly with the better loss (you may reuse their code; copy it into your directory) on all three photos until no systematic residual remains that the parametrisation can remove. Check the result is not a regression on any photo.
4. Deliver the same file set as the fitters in ${ROOT}/fit/best/ (params.json, cams.json, model/, score/ from the harness with all overlays, fit_report.json, figures) plus judge_report.json: the comparison tables, the 3D differences, decisions with reasons, remaining discrepancies with pixel locations, and what a further refinement should attack first. Also build the CAD once (python3 ${ROOT}/model/cad.py ... into ${ROOT}/fit/best/cad/) to make sure the fitted parameters produce a valid single solid; report failures precisely.
Budget up to about 60 minutes.
`

const [fitA, fitB] = await parallel([
  () => agent(fitTask('A') + SHARED, { label: 'fit:A measurement-first', phase: 'Fit', schema: REPORT }),
  () => agent(fitTask('B') + SHARED, { label: 'fit:B image-first', phase: 'Fit', schema: REPORT }),
])
log('both fits returned; judging and merging')
const judge = await agent(judgeTask + SHARED, { label: 'fit:judge+merge', phase: 'Judge', schema: REPORT })
return { fitA, fitB, judge }
