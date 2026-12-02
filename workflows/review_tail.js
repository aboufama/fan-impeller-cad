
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
