export const meta = {
  name: 'fan-review',
  description: 'Adversarial review of the fitted fan model by independent critics, one lens each',
  phases: [{ title: 'Review', detail: 'critics measure every discrepancy within their lens' }],
}

const ROOT = '/home/user/fan-cad'

const REPORT = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
    key_values: {
      type: 'array',
      items: {
        type: 'object',
        properties: { name: { type: 'string' }, value: { type: 'string' }, note: { type: 'string' } },
        required: ['name', 'value'],
      },
    },
    concerns: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'files', 'key_values', 'concerns'],
}

const CONTEXT = `
You are one member of a team reverse-engineering a small SIX-blade white plastic axial fan impeller (one-piece moulding: cup-shaped hub + 6 thin, strongly cambered blades at 60 degree spacing) into an accurate CAD model, using ONLY 13 photos and one low-resolution walkaround video. The final CAD model will be judged by projecting it over the photos: it must overlay them as exactly as possible. Your output feeds a numeric fitting pipeline, so pixel-accurate, visually verified, honestly-uncertain measurements matter far more than speed or polish.

## Inputs (read-only, never modify)
${ROOT}/photos/01.png ... 13.png
- 01 (1144x1572): the intact fan (6 blades) lying on a light wooden bench, closed hub face up, seen obliquely from above. A General 6-inch stainless steel rule lies flat on the bench below the fan (inch numerals 1-5 visible; its left end is under a thumb). The blade nearest the rule carries 6 hand-drawn black marker lines across it, drawn at 10 mm increments along the blade. A caliper, a steel flat bar, steel rods, a lathe tool holder and a hair tie are clutter.
- 02 (800x1124) and 05 (954x1360): two DIFFERENT shots (different viewpoints) of one later scene on a brown bench. Top: the same fan after TWO neighbouring blades were sawn off at the root: 4 blades remain (at roughly 11:30, 1:30, 7:30 and 9:30 o'clock on screen), and the hub wall carries the cut stubs/scars of the two removed blades on its lower-right side (a protruding sliver near 5 o'clock; ragged saw marks next to the lower root corner of the 1:30 blade, whose own root region may be damaged). Bottom left: one removed blade (the marked one), sliced along the marker lines into 7 strips hand-numbered 1 (tip cap) to 7 (root piece), laid out in order with small gaps. Bottom right: the other removed blade, whole, lying on the bench.
- 03, 04, 06, 07, 08, 09, 10, 11, 12, 13: close-ups in which a hand holds ONE strip so the camera looks along its sawn edge, showing the blade cross-section (camber line) at that cut. The sawn edge is rough and blackened by marker ink. The other strips and the loose whole blade lie blurred on the bench behind.
- ${ROOT}/video/frames/f0001.png ... f0659.png: all frames (224x128 px, 15 fps, heavily compressed, often motion-blurred) of a 44 s walkaround video of the INTACT fan: lying closed-face-up on a bench seen from above and from low side angles, then flipped to show the open underside (thin-walled cup with a central shaft sleeve, an inner ring and radial ribs ending in small posts near the wall), then hand-held. ${ROOT}/video/contact.png and picks.png are overview sheets. Low resolution, but the only source of side views and of the underside.
- The user states: "The segments are cut in 10mm increments." The user also says the underside does not matter much: a plausible guess informed by the video is enough there.
- Handwriting on the hub top (visible in 01, 02, 05) seems to read "11 mm" or "1.1 mm" after a scribbled-out mark. Its meaning is unknown: do not rely on it, but mention any measurement that would explain it.

## Conventions (mandatory, shared by all agents)
- Pixel coordinates: (u, v) = (column, row) of the image, origin at the centre of the top-left pixel, u right, v down. Always report FULL-RESOLUTION photo pixels, never crop coordinates.
- Ellipses: {cx, cy, a, b, theta_deg}, a >= b semi-axes in px, theta_deg = direction of the major axis measured from +u toward +v (clockwise on screen), in (-90, 90].
- Fan frame (mm, right-handed): Z = rotation axis, +Z pointing out of the closed hub face (toward the camera in photos 01/02/05). Origin on the axis, in the plane of the flat annular top face of the hub (the flat band between the rounded outer shoulder and the central recess).
- Camera model: ideal pinhole, OpenCV convention: X_cam = R * X_fan + t, u = f*Xc/Zc + cx, v = f*Yc/Zc + cy, principal point at the image centre ((W-1)/2, (H-1)/2), square pixels, no distortion. The focal length f (px) is unknown for each image (crops of phone pictures); plausible range 0.6-1.6 x the longer image side.
- Blade positions in an image are indexed 0..5 clockwise on screen, starting from the blade position whose tip is (or would be) nearest the top of the image; removed blades keep their index.
- JSON: plain numbers; lengths are px unless the key ends in _mm. Give an uncertainty or confidence with every measured quantity where practical.

## Working rules
- Python 3.13 with numpy, scipy, opencv (cv2 5.x headless), scikit-image, matplotlib (use the Agg backend), shapely, trimesh and cadquery is installed; ffmpeg is available. The machine has 4 CPU cores shared with one other agent: keep any single computation under a few minutes.
- Write ONLY inside your assigned output directory (create it). Everything else is read-only unless your task says otherwise. Keep the scripts you write in your output directory so results are reproducible.
- The Read tool shows you images but downsamples large ones. To inspect detail, crop the region of interest, upscale it 3-6x (LANCZOS), save it in your output directory and Read that crop.
- Measure with code (edge detection, sub-pixel edge localisation, least-squares / RANSAC fitting), not by eyeballing coordinates. Then VERIFY every fit by drawing it over an upscaled crop of the image and LOOKING at it. A fit visibly off its edge by more than about 1 px at full resolution is not done: fix it or mark it low-confidence.
- Never invent a number. If something cannot be measured, write null with a note explaining why. Flag anything surprising or anything in this briefing that the images contradict.
- Budget roughly 20-30 minutes of work unless your task says otherwise. Your final answer is a compact structured report consumed by a script: what you produced, the key numbers, and your concerns.
`

const HUB_FEATURES = `
Canonical hub feature names (use where they apply; add others with a description if you see more; omit those not visible):
- wall_silhouette_far: occluding outline of the hub's outer body on the side away from the camera (rounded top shoulder seen against blades/bench).
- wall_bottom_rim: lower edge of the hub's outer wall on the side toward the camera (also report any flange/lip at the bottom as wall_bottom_lip).
- shoulder_inner: where the rounded outer shoulder meets the flat annular top face (may be a soft shading edge).
- recess_top_edge: inner edge of the flat annular top face = top of the step into the central recess.
- recess_floor_edge: bottom of that step = outer edge of the recessed floor.
- floor_line: the thin circular line (groove or seam) on the recessed floor, if distinct from the above.
- boss_base: where the central boss rises from the recessed floor.
- boss_top_edge: outer edge of the boss's top face (report any chamfer or inner step on the boss as extra features).
- bore: the shaft hole (also report its shape: round, D-shaped, flats, keyway; and whether you can see through it).
The camera looks obliquely, so every circle about the fan axis appears as an ellipse, and circles at different heights have their ellipse centres displaced along the image direction of the projected axis (the minor-axis direction). Decide carefully whether each step goes UP or DOWN toward the centre (use shading, cast shadows and the parallax between the two edges of a step) and state it in the feature description.
`

function sceneTask(id) {
  const dir = `${ROOT}/work/scene${id}`
  const common = `
## Your task: complete metrology of photo ${id} -> ${dir}/

Produce these files:

1. mask_fan.png: 8-bit, same size as the photo. 255 where a pixel shows the plastic of the assembled fan (hub + attached blades${id === '01' ? ', including the marker lines on the marked blade' : ' + the stubs of the two cut blades'}; shaded and specular plastic included), 0 elsewhere. Exclude cast shadows on the bench and all clutter${id === '01' ? ' (rule, hand, caliper, steel bar, rods)' : ' (the strips and the loose blade are NOT part of mask_fan)'}. Boundary accuracy target: 1 px or better. Suggested method: colour segmentation (the plastic is bright and unsaturated, the bench is saturated brown/tan) -> component of the fan -> hole fill (keep the bore dark hole filled: the mask is the silhouette) -> refine the boundary to the gradient maximum along the local normal. Then inspect at >=4x zoom every blade tip, both edges of every blade and every hub/blade junction, and fix leaks into shadows, grey clutter or bench highlights, and bites out of shaded plastic.
2. mask_ignore.png: 255 where the fan boundary is occluded or genuinely ambiguous (clutter touching a blade, unresolvable shadow contact${id === '01' ? '' : ', the stubs/saw scars of the two removed blades and their immediate surroundings, any damaged root region of the neighbouring 1:30 blade'}), 0 elsewhere. Keep it minimal.
3. contour_fan.json: outer boundary of mask_fan as an ordered sub-pixel polyline [[u,v],...] with about 1 px spacing.
4. hub.json: sub-pixel ellipse fits of every circular feature of the hub that is visible.
${HUB_FEATURES}
   For each feature: {name, description, cx, cy, a, b, theta_deg, n_points, rms_px, arc_coverage_deg, confidence (0-1), is_sharp_edge}. Save the supporting edge points per feature in hub_edges.npz (arrays named by feature, shape Nx2, full-res px). Also record in hub.json: the small round dimples/marks on the recessed floor (centres in px) if visible, other marks (seams, the faint rectangular outlines on the wall near blade roots, the handwriting position), and the straight tangent lines of the hub side-wall silhouette where visible (as point pairs).
5. blades.json: for each blade position 0..5 (indexing rule in the conventions${id === '01' ? '' : '; removed blades get an entry with "removed": true'}): the tip point (contour point farthest from the hub ellipse centre), the two junction points where the blade's edges meet the hub outline, the index range of the blade's own segment of contour_fan.json, the highlight/crease line that runs from root toward tip if visible (polyline), which edge of the blade is higher/closer to the camera where occlusion or shadows show it, and where the blade's root attachment line crosses the hub wall (its upper and lower end points on the wall, if visible).
`
  const s01 = `
6. ruler.json: the rule lies flat on the bench. Detect its graduation lines with sub-pixel accuracy. Give "inch_marks": for every whole-inch line you can localise (numerals 1-5; and check whether the right-hand end of the rule is the 6.000 inch end), the image points where that line meets the top edge and the bottom edge of the rule: {inch, top:[u,v], bottom:[u,v]}. Constrain the inch positions with the fine graduations: determine which graduations are on each edge by counting ticks per inch, and fit the periodic tick pattern (allowing for perspective, i.e. a 1-D projective map from inches to pixels along the edge) so that many ticks support the result. Also give "ticks": [{value_in, u, v, edge:"top"|"bottom"}] for individually localised ticks, the two long edges of the rule as fitted lines, the rule width in px at several stations, the fitted 1-D projective maps, and the physical width of the rule if the photo determines it (width / inch spacing; General 6 inch rules are commonly 3/4 inch = 19.05 mm or 15/32 inch wide: say which fits and how well).
7. In blades.json, for the marked blade: the 6 marker lines as centre-line polylines with both end points where they reach the blade edges, ordered from the hub outward, plus the distances between consecutive lines in px at the blade's middle and both edges.
8. scale.json: your best metric analysis. Assuming the hub top face is parallel to the bench: estimate the camera tilt from the hub ellipses, the bench-plane scale from the rule, and from these the hub outer diameter, the other hub feature diameters and heights (step depths, boss height, wall height), and the fan tip-circle diameter in mm. Note that the fan may rest on the low edges of its blades with the hub's bottom rim raised off the bench (the video side views suggest so). Do the analysis for at least three assumed focal lengths (0.7, 1.0, 1.4 x the image height) and for hub-bottom heights above the bench of 0, 5 and 10 mm, and report the spread. Explain the method in a "method" string. Give a best estimate and uncertainty for the hub outer diameter in mm, and say what the 10 mm marker-line spacing implies as a cross-check.
9. scene.json: an index: photo id, image size, file list, hub ellipse centre, approximate tilt (deg), the screen direction of the projected +Z axis, the blade tip points, and free-text notes (clutter, occlusions, damaged areas, anything a later fitting stage must know).
10. overlay_*.png: the verification overlays you looked at (mask outline over the photo, ruler ticks, every ellipse), with >=3x zoom for the hub and the rule.
`
  const s25 = `
6. loose_blade.json + mask_loose_blade.png: the whole detached blade lying on the bench to the right of the strips: mask, ordered sub-pixel contour, which part of the contour is the rough sawn root edge vs. the moulded edges, the tip point, the two root corners, the highlight/crease line if visible, and which face you believe is up (the face that was toward +Z on the fan, or the back; concave or convex) and why.
7. strips.json + strips_label.png (label image with values 1..7): for each numbered strip (read the handwritten labels; 1 = tip cap, 7 = root piece): ordered contour, corner points, polylines of its two sawn long edges (the one toward the tip and the one toward the root), the lengths of those edges along the polyline (px), the strip width (px) at 3-5 stations, the positions of both ends, and the gap widths to its neighbours. From the nominal 10 mm cut pitch, derive the bench-plane scale (px per mm) at the strips, state the scatter between strips and the saw-kerf loss you infer.
8. stub.json: the stubs/saw scars of the two removed blades on the hub wall: for each, the polyline of its cut face, its upper and lower end points on the wall, how far it protrudes; and a careful statement of whether the 1:30 blade is fully intact and attached along its whole root.
9. scale.json: with the bench-plane scale from the strips and the camera tilt from the hub ellipses (assume hub top face parallel to the bench), estimate the hub outer diameter in mm, other hub feature diameters and heights, the fan tip-circle diameter, and the bench-plane-rectified dimensions of the loose blade (root-to-tip length, maximum width, width at each 10 mm station from the tip) and of each strip (edge lengths, widths, in mm). Repeat for assumed focal lengths 0.7, 1.0 and 1.4 x the image height and report the spread. Explain the method in a "method" string. Save the rectified loose-blade outline (loose_blade_outline_mm.json) and rectified strip outlines (strips_outline_mm.json) in bench-plane mm.
10. scene.json: an index: photo id, image size, file list, hub ellipse centre, approximate tilt (deg), the screen direction of the projected +Z axis, the blade tip points, which blade positions are removed, and free-text notes (occlusions, damaged areas, anything a later fitting stage must know).
11. overlay_*.png: the verification overlays you looked at (mask outlines over the photo, strip contours with labels, every ellipse), with >=3x zoom for the hub and the strips.
`
  return CONTEXT + common + (id === '01' ? s01 : s25)
}

function verifyTask(id) {
  const dir = `${ROOT}/work/scene${id}`
  return CONTEXT + `
## Your task: adversarial verification of ${dir}/ (photo ${id})

Another agent produced that directory (masks, contours, hub ellipses, blades${id === '01' ? ', ruler' : ', strips, loose blade, stubs'}, scale analysis; start from its scene.json and skim its scripts). Assume it contains errors until you have proved otherwise: your job is to FIND and FIX them, using independent methods rather than re-running the author's code. You may modify files in ${dir}/ (keep each original as <name>.orig before changing it) and add files prefixed verify_.

Procedure:
1. Mask audit. Draw the mask boundary over the photo and tile the ENTIRE fan boundary into zoomed crops (>=4x, at least 12 tiles) and look at every one. Typical errors: cast shadows included, shaded/grey plastic excluded, clutter leaking in, boundary biased inward or outward by 1-2 px (check against an independent sub-pixel gradient-maximum edge estimate along normals and report the signed bias: mean and std), holes, wrongly bridged gaps between blades and hub. Fix the mask and regenerate contour_fan.json. Review mask_ignore (minimal but sufficient).
2. Ellipse audit. Independently re-fit each hub ellipse with a different method from the author's (for example: sample image-gradient maxima along rays from the ellipse centre, then a robust direct ellipse fit) and compare the parameters. Resolve discrepancies over 1 px. Check physical consistency: all hub circles are coaxial and lie in parallel planes, so their ellipses should share the major-axis direction, have nearly equal axis ratio b/a (small systematic variation from perspective), and centres that are collinear along the minor-axis direction. Re-examine any ellipse that violates this. Check each feature name really matches the physical feature, and independently judge every step direction (up or down toward the centre) and the bore shape.
3. ${id === '01'
    ? 'Ruler audit. Independently re-detect the inch lines and fine ticks (intensity profiles along the rule), verify the inch values assigned (numerals!), and confirm the 1-D projective fits. Verify the marker-line polylines on the marked blade.'
    : 'Strips / loose-blade audit. Check each strip label is read correctly, each strip contour and its long-edge lengths, the loose blade mask and contour at >=4x zoom, and the stub polylines and the statement about the 1:30 blade.'}
4. Scale audit. Re-derive the hub outer diameter in mm with your own implementation of the geometry (state assumptions) and compare with scale.json; examine the sensitivity to focal length and to the hub height above the bench. Check the rectified outlines if present.
5. Blade data audit: blade count and indexing (6 positions), tip points, junction points, crease lines and root attachment end points drawn over zoomed crops.

Write ${dir}/verify_report.json: {checks: [{item, verdict: "ok"|"fixed"|"unresolved", before, after, evidence}], mask_bias_px: {mean, std}, remaining_risks: [...]}. Update scene.json notes to reflect fixes. In your final report list every change you made and every unresolved doubt.
`
}

const videoTask = CONTEXT + `
## Your task: turn the walkaround video into usable silhouette views -> ${ROOT}/work/video/

The 659 frames are tiny (224x128) and often blurred, but they are the ONLY side views and underside views of the fan, so they will be used as extra silhouette constraints and as verification views for the 3D model (a camera pose will be fitted per frame to match the model's silhouette to your mask).

1. Survey: per-frame sharpness (e.g. Laplacian variance), a segmentation-based estimate of the fan's size and position, whether the fan is fully inside the frame, whether a hand touches it, which face is up (closed face / open underside), resting on the bench or hand-held. Write frames_index.json. Build a few contact sheets and LOOK at them to understand the camera path.
2. Select 30-45 frames that together cover the viewing sphere as widely as possible, prioritising: (a) the lowest side views with the closed face up (most valuable: they show blade pitch, camber and axial extent), (b) oblique and top views from several directions, (c) underside-up views from several directions, (d) hand-held views only if the hand occludes little. Prefer the sharpest frame in each neighbourhood; avoid near-duplicates (frames closer than about 8 apart unless the view changes fast); prefer frames where the whole fan is in view, but keep a few partially cropped ones if the view is unique (a silhouette clipped by the image border is fine).
3. For each selected frame NNNN create ${ROOT}/work/video/vNNNN/ containing:
   - frame.png: the original 224x128 frame; frame_4x.png: Lanczos 4x upscale (896x512). All masks and pixel coordinates for video views are in this 4x image (so sub-pixel boundaries of the original survive).
   - mask_fan.png (896x512, 255 = fan plastic silhouette, holes such as the bore filled; exclude cast shadows, the bench, white walls/trays/background, hands). Segment at the 4x scale from the upscaled frame so the boundary is sub-pixel in original pixels; the plastic is white and unsaturated, the bench is tan, but walls, a steel tray and the bench's blue edge also appear, so use connectivity from the fan's known location plus colour, and check each one.
   - mask_ignore.png (896x512, 255 = regions where the true fan boundary is hidden or unreliable: hands/fingers, strong motion blur streaks, fan parts merging with white background). Keep it minimal but honest.
   - scene.json: {id: "vNNNN", kind: "video", source_frame, image: "frame_4x.png", image_size: [896, 512], upscale: 4, face_up: "closed"|"open", support: "bench"|"hand", approx_elevation_deg (camera elevation above the fan's blade plane, your estimate), sharpness, fully_in_frame, blur_px_estimate, mask_confidence (0-1), notes}.
   - overlay.png: mask and ignore outlines over frame_4x; LOOK at every one of them and fix bad masks. Blur makes boundaries soft: place the boundary at the 50 percent transition, and report the expected boundary uncertainty (px at 4x).
4. video_views.json: the list of selected views with the fields above, sorted by usefulness, plus a recommended "core" subset of about 12 views (max diversity, best quality) for use inside optimisation loops.
5. video_notes.json: what the video tells us that the photos cannot. (a) Blade count check. (b) The underside: number of ribs/spokes, inner ring(s), central sleeve, posts near the wall, wall thickness impression, all as fractions of the hub outer diameter measured in the sharpest underside frames, with crops saved. (c) From the lowest side views: hub height / hub diameter, how far the blades extend below the hub's bottom rim and above its top face (as fractions of hub height), whether the fan rests on its blades with the hub's rim off the bench and by roughly how much, the side-view shape of the blades (S-camber, which edge is down), tip height relative to the hub top. (d) Chirality check: is the video mirrored relative to photo 01? Compare the blade twist sense seen from the closed face (which edge of each blade, the clockwise or the counter-clockwise one, is the raised one) with photo 01, and look for readable text. (e) Anything else notable (the marked blade's marks, damage).
Budget up to about 40 minutes.
`

function profileTask(pair) {
  const [a, b] = pair
  const dir = `${ROOT}/work/profiles`
  return CONTEXT + `
## Your task: strip cross-section profiles from photos ${a} and ${b} -> ${dir}/ (files prefixed p${a}_ and p${b}_; other agents write other prefixes in this directory, touch only yours)

First study photos 02 and 05 (crop and upscale the strips area) to learn what each numbered strip 1..7 looks like: its length, taper, the shape of each end, where its label is.

For EACH of your two photos:
1. Which strip is held? Use (a) which numbered strips remain on the bench in the background: count the pieces and read labels where legible after contrast enhancement; note their arrangement (pieces may have been regrouped as strips were picked up and put back), (b) the held strip's apparent length relative to its width and its end shapes compared with the strips in photos 02/05, (c) any label visible on the held strip. Give the most likely strip, a confidence, and the alternatives you could not exclude. Photos were probably, not certainly, taken in strip order.
2. Which of the strip's two sawn edges faces the camera (the one toward the blade tip or the one toward the root), and which end of the strip is pinched in the fingers? Express strip ends as "left"/"right" as the strip appears in photo 02 with the labels upright. Use end-cut shapes, strip taper, and the label on the broad face if visible. Also say which broad face is visible (the labelled/marker face or the back). Give confidences; null where indeterminable.
3. Trace the sawn-edge profile. Segment the edge-on face of the strip (a thin whitish band with black marker specks and a fuzzy burr). Fit its centre line (the blade's camber line at this cut) as a smooth curve, e.g. mid-points between the upper and lower boundaries sampled along the band, then a smoothing spline. Do not let burr fuzz bias it: follow the solid body of the band. Output centerline_px (ordered from the free end toward the fingers), upper_px, lower_px, the band thickness in px along the curve, and hidden_fraction_estimate (how much of the strip is hidden in the fingers, judged from the strip's known proportions in photos 02/05; null if unknown).
4. Perspective sanity. The edge is seen nearly but not exactly edge-on, from close range. If the strip's broad face is visible beside the sawn edge, estimate the obliquity and explain how it distorts the apparent camber. Note depth-of-field blur. Give view_quality (0-1).
5. Normalised shape: rotate and scale so the visible chord (free end to last visible point) runs from (0,0) to (1,0) with the convex side of the dominant camber toward +y. Give about 50 samples camber_norm [[x,y],...], the maximum camber and its chordwise position, the end slopes in degrees, the number of curvature sign changes (C-shaped vs S-shaped/reflexed) with the inflection position, and the thickness / visible-chord ratio. From the thickness ratio and the strip's known length (use ~10 mm strip width and proportions from photos 02/05) estimate the blade thickness in mm, with uncertainty.
6. Overlay PNG (>=3x zoom): the photo crop with centre line and both boundaries drawn. LOOK at it and iterate until the centre line sits in the middle of the sawn face along its whole visible length.

Write ${dir}/p${a}.json and ${dir}/p${b}.json with all of the above, plus overlays p${a}_overlay.png / p${b}_overlay.png. If both photos show the same strip, say whether the two traces agree after normalisation and give the RMS difference.
`
}

const reconcileTask = CONTEXT + `
## Your task: reconcile the strip profiles -> ${ROOT}/work/profiles/sections.json (+ sections_overview.png)

Inputs: ${ROOT}/work/profiles/pNN.json for NN in 03,04,06,07,08,09,10,11,12,13 (produced by 5 agents, two photos each) with their overlays, all the photos, the strip data in ${ROOT}/work/scene02 and scene05 (strips.json, strips_outline_mm.json, scale.json; read their verify_report.json too), and ${ROOT}/work/video (video_notes.json and the side-view frames, for the blades' 3D sense).

1. Settle which strip each of the 10 photos shows. Do NOT just trust the per-photo claims: re-examine the photos yourself (crop + enhance the background pieces), then apply global consistency (7 strips; which pieces remain on the bench in each photo; the picking order; held-strip proportions). Record the evidence and a confidence per photo, and list any strip that has no photo.
2. Check each trace's overlay; discard or down-weight bad traces (centre line off the sawn face, heavy blur, strong obliquity).
3. For each strip k = 1..7 produce the best camber-line shape of the blade cross-section there: normalised samples over the full strip length where possible (state which part of the chord is unobserved because fingers hid it, and extrapolate only with a flag), max camber as a fraction of chord and its position, S-shape/reflex description, estimated uncertainty. State to which cut each profile belongs: a strip has two sawn edges (strip k lies between cut line k-1 and cut line k counting from the tip, where cut line 6 is the innermost marker line and strip 7 ends at the root cut); say which edge was photographed if known, else treat the profile as the strip's mid-line section.
4. Orientation, expressed in a blade-fixed description that does not assume the direction of rotation: view the blade from +Z (the marked face, i.e. the face carrying the marker lines and numbers, is the +Z face) with the tip pointing up, as the strips are laid out in photo 02. For each strip profile state which profile end is the LEFT blade edge and which is the RIGHT blade edge in that view, and whether the profile's dominant convexity points toward +Z (the marked face is convex) or -Z, each with a confidence. Use every cue available (labels visible on held strips, end-cut shapes, taper, and the 3D appearance of the blades in photos 01/02/05 and in the video side views: which edge of each blade is raised, where the crease/highlight line runs, where the S-curve reverses). If it stays ambiguous, say so explicitly rather than guessing.
5. Blade thickness: combine the per-photo thickness estimates into a best value (mm) with uncertainty; compare with the "1.1 mm" reading of the handwriting.
6. Trends along the span: tabulate camber, camber position and reflex against strip number; flag non-smooth outliers.

sections.json: {photo_assignments: [...], strips: [{strip, cut_description, chord_length_mm (from scene data, with source), camber_norm: [[x,z],...] with x from the LEFT blade edge (0) to the RIGHT blade edge (1) when orientation is known, orientation_confidence, convex_toward (+Z|-Z|unknown), max_camber_frac, max_camber_pos, reflex, observed_range: [x0,x1], sigma_frac, sources: [...]}], thickness_mm: {value, sigma}, notes}. Draw sections_overview.png (all seven normalised profiles stacked, with uncertainty bands) and look at it.
`

const hubTask = CONTEXT + `
## Your task: hub cross-section profile -> ${ROOT}/work/hub/

Inputs: verified ${ROOT}/work/scene01, scene02, scene05 (hub.json, hub_edges.npz, scale.json, ruler.json for 01, strips.json for 02/05, verify_report.json, overlays), ${ROOT}/work/video (video_notes.json, underside and side-view frames) and the photos.
Goal: ONE consistent axisymmetric description of the hub (radius and axial height of every feature, in mm, with uncertainties) that reprojects onto the hub edges of all three photos.

Method (numerical, not by eye): parametrise the hub feature circles {name: (r_i, z_i)} in the fan frame and a pinhole camera per photo (f, rotation, translation; the hub alone leaves the rotation about Z free, so fix it). Coaxial circles in three oblique views are strong constraints: jointly optimise the three cameras and the shared (r_i, z_i) with scipy.optimize.least_squares (robust loss) so that the projected circles match the supporting edge points from hub_edges.npz in every photo. Match features across photos by physical identity, not just by name: check for mismatches. Occluding outlines of rounded surfaces (the shoulder silhouette) are not fixed circles: model the shoulder as a fillet (torus) and use its silhouette, or down-weight it. Gauge: z = 0 at the flat annular top face; overall scale from the ruler in photo 01 (ruler ticks back-projected onto the bench plane; the fan probably rests on its blades with the hub's bottom rim some mm above the bench, so report the result for the bench at 0, 4, 8 and 12 mm below the hub's bottom rim to show the sensitivity, and use the video side views to say which is most plausible). Report the strips-based scale from photos 02/05 as an independent cross-check. Focal lengths are weakly determined: report the result for free f and for f fixed at 0.8, 1.0 and 1.3 x the image height, and take the spread into the uncertainties.

Deliver:
- hub_profile.json: {scale_source, features: [{name, description, r_mm, z_mm, sigma_r_mm, sigma_z_mm, step_direction, confidence}], outer_wall: {r_top_mm, r_bottom_mm, height_mm, draft_deg, shoulder_fillet_r_mm}, top_annulus, recess: {depth_mm, ...}, boss: {r_mm, height_above_floor_mm, top_z_mm, ...}, bore: {d_mm, shape, notes}, dimples: {count, radial_position_mm, diameter_mm, azimuths_deg relative to each other}, bottom: {lip/flange if any}, cameras: {per photo f, R, t}, residuals_px per photo and feature, cross_checks, assumptions}.
- A proposed complete revolve profile for CAD as an ordered list of (r_mm, z_mm) vertices with fillet radii (profile_polyline in hub_profile.json), covering what is visible, plus the underside: the user says the underside does not matter much, so propose a plausible moulded-cup interior informed by the video's underside frames (uniform thin wall, central shaft sleeve, inner ring, the radial ribs and posts: give counts and proportions) and mark every such dimension "assumed": true.
- hub_overlay_NN.png for NN in 01, 02, 05: the fitted circles projected on >=3x crops of each photo. LOOK at them; iterate until every circle sits on its edge.
- hub_section.png: a dimensioned drawing of the half cross-section.
Mention anything that would explain an "11 mm" or "1.1 mm" note.
`

const planformTask = CONTEXT + `
## Your task: blade planform and strip dimensions -> ${ROOT}/work/planform/

Inputs: verified ${ROOT}/work/scene02 and scene05 (loose blade contour, strips, rectified mm outlines, scale.json, verify_report.json), ${ROOT}/work/scene01 (marked blade with its 6 marker lines, intact blades, ruler), ${ROOT}/work/profiles (if present) and the photos. The rectified outlines in the scene directories assume a bench-plane homography; re-derive the rectification yourself if you doubt it.

Goal: the best metric description of ONE blade's outline as a flat pattern, i.e. approximately what you would get by pressing the cut-off blade flat and tracing it, with the cut lines located on it.
1. Loose whole blade: rectified outline (mm) from photo 02 and from photo 05; align them (similarity + optional small affine) and quantify disagreement. The blade is a cambered shell lying on the bench, so its top view is slightly foreshortened across the chord relative to the true flat pattern: estimate that correction from the strip profile cambers if ${ROOT}/work/profiles/ has data, otherwise state the expected magnitude.
2. Strips: for each cut (tip cap base, cut lines 1..6 from the tip, root cut) the blade width along the cut (strip edge length in mm, from both photos, both adjacent strips), each strip's width (nominally 10 mm minus kerf), tip-cap height, the height range of strip 7, and the reassembled outline of the strip set (close the gaps, restore the kerf) compared with the loose blade outline.
3. Marked blade in photo 01: positions of the 6 lines relative to tip and hub, consistent with the above?
4. Define a blade-pattern frame: origin at the midpoint of the root cut, +y toward the tip along the blade's long axis, +x toward the RIGHT blade edge when viewing the marked (+Z) face with the tip up, as the strips are laid out in photo 02. If the loose blade lies with the other face up, say so and map it consistently (the fan is chiral: get the handedness right and state your evidence).
Deliver planform.json: {outline_mm: [[x,y],...] closed, root_cut_polyline_mm, cut_lines: [{k, y_mm, x_left_mm, x_right_mm, width_mm, sigma_mm}], strip_table: [...], total_length_mm, max_width_mm, tip_radius_mm, kerf_mm, scale_px_per_mm per photo, disagreement stats, assumptions}, plus planform.png (outline with cut lines and dimensions, both photos' outlines overlaid) which you must look at, and overlays of the final outline mapped back onto photos 02 and 05.
`

const harnessTask = CONTEXT + `
## Your task: build the overlay-scoring harness -> ${ROOT}/harness/

This harness is the team's single yardstick. Given a candidate 3D model of the fan it finds the best camera for each view (photos 01, 02, 05 and the selected video frames) and reports how well the model overlays the image. Later agents will call it hundreds of times while fitting, and reviewers will judge the model by its overlay images. Correctness and robustness are paramount; it must also be reasonably fast.

Inputs:
- Photo scenes: verified data in ${ROOT}/work/scene01, scene02, scene05 (read each scene.json and verify_report.json first: mask_fan.png, mask_ignore.png, contour_fan.json, hub.json + hub_edges.npz, blades.json, ruler.json for 01; strips.json, loose_blade.json, mask_loose_blade.png, stub.json for 02/05). In 02/05 two NEIGHBOURING blades are missing.
- Video views: ${ROOT}/work/video/video_views.json and one directory per view ${ROOT}/work/video/vNNNN/ with frame_4x.png (896x512), mask_fan.png, mask_ignore.png, scene.json (kind "video", face_up, support, approx_elevation_deg, ...). These have NO hub ellipses and no metric references; all 6 blades are present; some show the open underside; some are clipped by the image border.

Model interface (what candidate models will provide), all in the fan frame, in mm, inside one model directory:
- hub.stl: the hub (essentially axisymmetric about Z, possibly with ribs inside the cup).
- blade.stl: ONE blade (at any azimuth) including its root where it meets the hub. The full fan is hub + the blade rotated about Z by k*60 deg, k = 0..5.
- features.json (optional): {"circles": [{"name": <canonical hub feature name as used in sceneNN/hub.json>, "r": mm, "z": mm}, ...]}.
- blade_cut.stl (optional): one blade as cut off at its root, for the loose-blade check.

Deliver:
A. fanview.py (library):
 - Camera class (f, cx, cy, rvec, tvec) with project(), JSON round-trip.
 - load_scene(id) for photo ids ("01","02","05") and video ids ("vNNNN"); list_views(kind); load_model(dir) -> triangle arrays; build_fan(parts, n=6, missing=()).
 - render_silhouette(tris, cam, size, supersample=1) -> uint8 mask (cv2.fillPoly / fillConvexPoly over projected triangles is fine; handle triangles behind or crossing the camera plane; respect the pixel-centre convention exactly).
 - render_shaded(tris, cam, size) -> z-buffered depth, normals and a simple Lambert image (must handle ~80k triangles at full photo resolution in under ~20 s), and model_edges(depth, normals) -> mask of visible silhouette, occlusion and crease edges.
 - Boundary metrics between a model mask and the image mask excluding mask_ignore (dilated a few px) and a thin band at the image border: IoU; symmetric boundary-distance statistics (mean, median, p90, p95, max) in px and in mm (mm per px = Zc / f at the fan origin); a signed map of where the model lies outside/inside the image mask.
 - fit_camera(scene, parts, init=None, missing=None|"auto", features=None): optimise (f, rvec, tvec), 7 dof, to minimise a robust symmetric chamfer boundary distance (distance transforms of the image-mask boundary and of the model boundary; coarse-to-fine) plus, for photo scenes, optional reprojection residuals of the hub feature circles against the scene's hub edge points.
   Initialisation for photo scenes: from the scene's hub ellipses (tilt from the axis ratio, in-plane direction from the minor axis, distance from f*r/a), trying f in {0.8, 1.0, 1.3} x the image height, both solutions of the tilt ambiguity where applicable, and 6 azimuth offsets (60 deg steps; azimuth is then refined continuously); for 02/05 each of the 6 choices of the adjacent missing pair unless given.
   Initialisation for video views (no ellipses): a global multi-start search: sample the viewing direction over the sphere (both hemispheres unless scene.json face_up decides it; elevation grid about every 10-15 deg), azimuth over one 60 deg period, in-plane roll, with scale and translation set from the mask's centroid/area/bounding box; evaluate cheaply at low resolution, then refine the best several. f is nearly unobservable in these small images: fix a prior (about 1.0 x the image width equivalent of a phone video, allow +-30 percent) so it cannot run away.
   Keep f within [0.5, 2.0] x the larger image side. Return the camera, the metrics and the per-start table. Use scipy; least_squares on boundary-point residuals sampled from distance transforms usually converges best, with a derivative-free polish.
B. score.py (CLI): python3 ${ROOT}/harness/score.py --model DIR [--photos 01,02,05|none] [--video core|all|none|v0094,v0137] [--out DIR/score] [--cams cams.json] [--no-refit] [--fast]
   Writes score.json {per view: camera, IoU, boundary stats in px and mm, feature-circle residuals, missing blade indices; aggregates for photos and for video separately}, cams.json, and per view: overlay_ID.png (image at 2x for photos, the 4x frame for video, with the model's outer silhouette outline in magenta and the model's interior visible edges in cyan, 1-2 px lines), diff_ID.png (dimmed image; model-only area red, image-only area blue, ignore area hatched grey), shaded_ID.png (shaded render alpha-blended 50% over the image), and for photos zoom tiles overlay_ID_zoom_k.png covering the fan at ~4x so reviewers can inspect edges; plus one contact sheet of all video overlays.
   --cams reuses cameras (refining from them unless --no-refit) so repeated scoring during optimisation is fast; --fast = metrics only, no pictures.
   Also expose score_model(parts, cams=None, refit=True, views=(...)) -> dict for in-process use by optimisers (no file I/O; with fixed cameras it should take well under 1 s per photo and under 0.2 s per video view), and a function returning per-boundary-point signed residuals for a view (usable as a least-squares residual vector for shape optimisation, in px and in mm).
C. Metric-scale check for photo 01, reported as "ruler_check": after the camera fit, take the bench plane as the plane perpendicular to Z through the lowest point of the full fan model (the fan resting on the bench on its blades), back-project the ruler's inch marks/ticks from ruler.json onto that plane, and report the measured mm per inch and scale_correction = 25.4 / measured (the factor by which the model should be scaled). As a diagnostic also fit a bench plane free in tilt and offset from the ruler's own perspective (if the ruler width is usable) and report how it differs.
D. Loose-blade check for photos 02 and 05, reported as "loose_blade_check" when blade_cut.stl exists: keep the camera from the fan fit, take the bench plane as above, and fit the 6-dof pose of the single cut blade to mask_loose_blade (silhouette chamfer, multi-start over in-plane rotation and both faces up), with a soft penalty against penetrating or floating above the bench. Report IoU and boundary stats, resting height, and write overlay_loose_NN.png.
E. selftest.py: a synthetic ground-truth test needing no real images: procedurally build a fan-like mesh (cup hub + 6 twisted cambered plates), render masks with known cameras resembling the real ones (photo-like: tilt 20-45 deg, distance 300-450 mm, f about 1.0 x image height, with and without two adjacent blades missing; video-like: 896x512, elevations from 5 to 85 deg and underside views), run fit_camera from the generic initialisations and assert IoU > 0.98 (photo-like) / > 0.96 (video-like), boundary mean < 0.6 px (photo-like), f within 10 percent (photo-like), rotation within 1.5 deg (photo-like) / 4 deg (video-like, modulo the 60 deg symmetry). Also test the ruler check (synthetic ticks on the bench plane -> scale_correction within 0.5 percent).
F. README.md: usage, conventions, cost-function definition, limitations.
G. baseline/: a crude placeholder model (hub = cylinder cup with the scene-estimated diameter and height; blades = tilted cambered elliptical plates sized from the scene data, 6 of them) written as hub.stl / blade.stl / features.json and scored with score.py on the real photos and the core video views to prove the pipeline runs end to end. LOOK at the overlays: even with this crude model the camera must lock onto the hub and the blade azimuths in the photos, and find roughly the right viewpoint in the video views. Report the baseline numbers.
This is a large task: budget up to about 75 minutes, prioritising A, B, E, G, then C, D, F.
`

const harnessTestTask = CONTEXT + `
## Your task: adversarially test and harden the harness in ${ROOT}/harness/ (you may modify files there)

Another agent just wrote fanview.py, score.py, selftest.py, README.md and a baseline model (read README.md first, then the code). The whole project depends on this harness being right, and nobody has checked it. Try hard to break it. Write your own independent tests in ${ROOT}/harness/tests/. Hunt in particular for:
- Projection convention bugs: 0.5 px pixel-centre offsets, swapped/mirrored axes, rotation handedness, principal point. Test: project a 3D circle of known radius analytically and compare the rendered silhouette boundary with the analytic ellipse (must agree within 0.3 px); check that overlay images are registered with the masks (draw a known pixel pattern), including the 2x photo overlays and the 4x video frames.
- Chirality: in a synthetic oblique view, the mirror image of the true model must score clearly worse than the true model.
- Silhouette rendering errors: triangles behind or crossing the camera plane, thin triangles dropping out, supersampling bias (boundary bias must be < 0.2 px).
- Metric errors: IoU and boundary distances with the ignore mask and image-border clipping, px-to-mm conversion, asymmetric chamfer mistakes.
- fit_camera fragility: run the synthetic recovery from many random ground-truth cameras (photo-like: tilt 15-50 deg, f 0.7-1.4 x height, distances 300-500 mm; video-like: all elevations including near side-on and underside views, partial clipping) with mask noise (1-2 px boundary jitter, missing adjacent blade pair, an ignore region) and with a deliberately imperfect model (blade pitch and chord off by 10 percent); report the failure rate and fix the causes (more starts, better initialisation, coarse-to-fine). Check specifically for 60-degree-symmetry and top/bottom-flip confusions in video views.
- The ruler scale check and the loose-blade check: verify with synthetic ground truth (a known scale error must be recovered within 0.5 percent; a known loose-blade pose must be recovered).
- Performance of the fixed-camera fast path.
- Real data: run the baseline model on photos 01/02/05 and the core video views, LOOK at overlay, diff and zoom images, and check the camera really locks onto the hub rings and blade azimuths; compare fitted hub-circle projections with the scene ellipses.
Fix every bug you find in place, re-run selftest.py and the baseline, and keep README.md accurate. Final report: bugs found and fixed, residual weaknesses, measured accuracy (px) and run times. Budget up to about 45 minutes.
`

const masterTask = CONTEXT + `
## Your task: master measurement spec + completeness critique -> ${ROOT}/measurements.json and ${ROOT}/MEASUREMENTS.md

Inputs: everything under ${ROOT}/work (scene01, scene02, scene05 with verify reports; video/video_notes.json and views; profiles/sections.json; hub/hub_profile.json; planform/planform.json), ${ROOT}/harness (README.md, baseline score) and the images. You may write only the two files above plus scratch files in ${ROOT}/work/master/.

1. Compile ONE reconciled source of truth for the model builders: overall scale and its uncertainty (ruler-based vs strips-based vs marker-line-based: reconcile, explain), hub profile (all radii/heights), blade count (6) and azimuths, blade root attachment (where on the hub wall, its inclination, upper and lower end heights), tip radius, axial extent of the blades relative to the hub (from the video side views), blade outline/planform with cut-line widths, section camber shapes per strip with orientation, thickness, the stubs, dimples, bore, underside layout. Every entry: value, unit, sigma, source files, confidence, and "assumed": true where nothing in the images supports it.
2. Cross-check sources against each other and against the images (spot-check at least 6 key numbers yourself by direct measurement); list conflicts and how you resolved them.
3. Chirality: state unambiguously, with evidence from photos 01/02/05 and the video, the handedness of the fan in the fan frame: viewed from +Z, which blade edge (the one at the clockwise side or the counter-clockwise side of each blade) is the higher one (toward +Z), and how the root attachment line runs across the hub wall.
4. Completeness critique: what is still unmeasured, unverified or contradictory; which images or features nobody used; what a builder would have to guess. Rank by impact on overlay accuracy and propose a concrete measurement for each gap.
MEASUREMENTS.md: a readable summary of the same content (tables), with the open questions at the top.
`


// ---------------- shared addenda (wide run) ----------------
const SHARED = `

## Addendum (overrides the briefing where they differ)
- The machine's 4 CPU cores are now shared with up to TEN other agents working in parallel (not one). Prefix heavy numpy/scipy/OpenCV commands with OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 (and call cv2.setNumThreads(1)), do not use process pools larger than 2, and keep any single computation under about 2 minutes: prefer smarter algorithms over brute force.
- Other agents read and write neighbouring directories at the same time. When you replace a file that others may read, write it under a temporary name and os.replace() it; never leave half-written JSON behind. Touch only what your task assigns to you.
- Photos 01, 02 and 05 metrology (work/scene01, scene02, scene05) and the video views (work/video) are complete. Adversarial verification of the three scene directories is running RIGHT NOW in parallel: verifiers may replace masks, contours and hub.json (originals kept as NAME.orig) and write verify_report.json when done. If your task reads those directories: load the data fresh inside your scripts (do not copy it), and before you finalise, check whether verify_report.json has appeared or the files' modification times changed; if so re-run your final computation on the updated data and say so in your report.
`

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


// ---------------- adversarial review ----------------
const A = args || {}
const CUR = A.dir || `${ROOT}/fit/best`
const OTHER = A.other || ''
const ROUND = A.round || 1
const RDIR = `${ROOT}/review/r${ROUND}`

const FINDINGS = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    findings_file: { type: 'string' },
    n_high: { type: 'integer' },
    n_medium: { type: 'integer' },
    n_low: { type: 'integer' },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          photo: { type: 'string' },
          region: { type: 'string' },
          model_element: { type: 'string' },
          signed_error_px: { type: 'string' },
          cls: { type: 'string' },
          severity: { type: 'string' },
          diagnosis: { type: 'string' },
          suggested_fix: { type: 'string' },
        },
        required: ['id', 'region', 'severity', 'diagnosis'],
      },
    },
    verified_clean: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'findings_file', 'n_high', 'n_medium', 'n_low', 'findings', 'verified_clean'],
}

const CRITIC_COMMON = `
The current best model is in ${CUR}/ (params.json = kernel parameters, cams.json = cameras, model/ = STL parts, score/ = the harness's overlays and score.json, fit_report.json).${OTHER ? ` An independent second fit made with a different strategy is in ${OTHER}/ (same layout): use it as a cross-check (where the two geometries differ, one of them is wrong), not as truth.` : ''}${ROUND > 1 ? ` This is review round ${ROUND}: earlier findings and the fixer's responses are in ${ROOT}/review/r${ROUND - 1}/ (findings_*.json, fix_report.json). Check that claimed fixes really hold, look for regressions, then look for what is still wrong.` : ''}
Its authors claim it overlays the photos. Assume it does not until you have measured it. You do NOT fix anything and you modify nothing outside ${RDIR}/ (write your scratch files and evidence images there, prefixed with your lens name). Your job is to FIND every discrepancy within your lens and to diagnose each well enough that a fixer can act on it.

Method:
- Do not rely on the existing overlay PNGs alone. Use the harness library (${ROOT}/harness/README.md, fanview.py) and the kernel (${ROOT}/model/README.md) to render what you need: the model's silhouette and visible internal edges with the cameras in cams.json, over >= 4x zoom tiles that cover your whole region without gaps. LOOK at every tile.
- Measure, do not eyeball: signed distance (px, sub-pixel) from the model edge to the photographed edge along the model edge's normal (use the scene masks/contours, work/edgesNN polylines, hub_edges, or your own gradient-maximum search in the photo), profile it along each edge, and report where it exceeds 1 px.
- Classify each discrepancy: "shape" (the same place on every blade, or a hub dimension), "camera" (varies smoothly with azimuth or across the image: pose, focal length, principal point, distortion), "mask" (the photo evidence itself is wrong or ambiguous there: shadow, ink, damage, clutter, a mask error: say exactly what and where), "kernel" (the parametrisation cannot express what the photo shows, e.g. a root fillet or pad, rim rounding, thickness variation, wall draft, a lip), or "other". Say what change to which model element (pattern coordinates on the blade, hub feature, camera) would remove it, and by how many mm.
- Severity: high = more than 3 px over more than 30 px of edge, or a wrong/missing feature; medium = 1.5 to 3 px systematic; low = smaller or very local. Report low ones too, briefly. Also list what you verified to be clean, with numbers.
Write ${RDIR}/findings_LENS.json: {lens, findings: [{id, photo, region, model_element, location_px, extent_px, signed_error_px (positive = model outside the photo's edge), error_mm, cls, evidence_files, diagnosis, suggested_fix, severity, confidence}], verified_clean: [...], stats}. Your structured answer repeats the findings in short form. Budget about 30 minutes.
`

const LENSES = {
  photo01: `the OUTER SILHOUETTE in photo 01 (intact fan, 6 blades): every blade's two edges and tip, every blade/hub junction, and the hub outline between blades. Per blade give the signed error profile along the rim (start at the counter-clockwise junction) and compare the six profiles after mapping them to the same blade coordinates: what is common to all blades, what varies with azimuth? Check the mask itself where the model disagrees (blade 3 ink notches, the caliper under blade 5, the steel bar at blade 1's tip, cast shadows).`,
  photo02: `the OUTER SILHOUETTE in photo 02 (4 blades; positions 2 and 3 removed; blade 1 partly detached at its clockwise root corner): every remaining blade's edges and tip, the junctions, the hub outline including the exposed wall where the blades were removed, and the hub's bottom rim. Per blade give the signed error profile along the rim and compare across blades. Also run the harness loose-blade check (the cut blade model against the loose whole blade on the bench) and inspect its overlay.`,
  photo05: `the OUTER SILHOUETTE in photo 05 (near-top view, 4 blades; positions 2 and 3 removed; blade 1 partly detached): every remaining blade's edges and tip, the junctions, the hub outline including the exposed wall and bottom rim. Per blade give the signed error profile along the rim and compare across blades. Also run the harness loose-blade check for this photo and inspect its overlay; and compare the model's strip widths at the cut lines with the strips on the bench (work/scene05/strips.json, work/planform/planform.json).`,
  hub: `the HUB and everything INSIDE the silhouette, in all three photos: shoulder outline, flat annular face, recess top and floor edges, boss base and top, bore (size, D-flat and its azimuth relative to the blades), the 3 dimples (radius and azimuths), wall bottom rim, any lip or step; the handwriting position is irrelevant. Then the internal edges: blade edges seen against the hub, the hub outline seen against far-side blades, the root lines on the hub wall, rim-face bands (thickness), and in photos 02/05 the cut scars of the removed blades on the wall versus where the model's blades 2 and 3 would attach (use ${ROOT}/work/edges01, edges02, edges05 and scene*/hub.json + hub_edges.npz). Report each hub dimension you believe is off, in mm, with the evidence from each photo.`,
  consistency: `the model's 3D CONSISTENCY with everything that is not a photo-01/02/05 silhouette: (1) cross-sections: the model's section curves along the saw cuts (kernel section_curve at the cut positions from work/planform/planform.json) against the strip profiles (work/profiles/sections.json and the per-photo traces/overlays in work/profiles): camber amplitude, S-shape, orientation, per cut; (2) the flat pattern and cut widths against planform.json and the strip table; total root-to-tip length; (3) thickness against the strip photos and rim-face bands; (4) the video views: run/inspect the harness on all video views, LOOK at the low side views (v0069, v0077, v0086, v0094 and the underside-up low views): axial extent of the blades relative to the hub, which edge is low, hub height/diameter; (5) the fan resting on its low blade edges with the hub rim off the bench, and the harness's ruler_check scale factor for photo 01; (6) fairness: plot Gaussian/mean curvature and control-net displacements: ripples, kinks or overfitted wiggles that a moulded blade would not have; pitch/twist distribution along the span plausible?; (7) chirality; (8) CAD: build it with ${ROOT}/model/cad.py from params.json into ${RDIR}/consistency_cad/: valid single solid? compare the STEP tessellation with the fitted mesh; look at shaded renders from 4 directions for anything a human would call wrong (blade roots not fused, stubs inside the cup, ugly rims, missing underside details).`,
  strips: `the STRIP CLOSE-UP PHOTOS 03, 04, 06-13 as direct evidence: for each photo, take the strip and sawn edge it shows (work/profiles/sections.json photo_assignments), compute the corresponding model section (kernel section_curve at that cut, with thickness), and overlay it on the photo's traced profile after a best 2D similarity alignment restricted to the visible part of the chord: residual profile in percent of chord and in mm, per photo. Report where the model's camber line departs from the traced one beyond the trace's own uncertainty, whether the S-shape and its inflection position match, which end is which (check the orientation assumptions independently: a mirrored or flipped assignment that fits better is a finding), and the thickness. Also compare against photo 01's marker lines (work/edges01 marker_line polylines, if present): project the model's cut lines (pattern y = const at the planform cut positions) into photo 01 on the marked blade (index 3) and compare with the drawn lines.`,
}

function criticTask(lens) {
  return CONTEXT + STATE + `
## Your task: adversarial review, lens "${lens}" -> ${RDIR}/findings_${lens}.json

Your lens: ${LENSES[lens]}
` + CRITIC_COMMON.replace(/LENS/g, lens)
}

const NAMES = A.lenses || Object.keys(LENSES)
const out = await parallel(NAMES.map(lens => () =>
  agent(criticTask(lens) + SHARED, { label: `critic:${lens}:r${ROUND}`, phase: 'Review', schema: FINDINGS })))
return { round: ROUND, dir: CUR, critics: NAMES.map((n, i) => ({ lens: n, result: out[i] })) }
