
// ---------------- fixer ----------------
const A = args || {}
const CUR = A.dir || `${ROOT}/fit/best`
const OTHER = A.other || ''
const ROUND = A.round || 1
const OUT = A.out || `${ROOT}/fit/r${ROUND}`
const RDIR = `${ROOT}/review/r${ROUND}`

const fixTask = CONTEXT + STATE + `
## Your task: fix the reviewed model (round ${ROUND}) -> ${OUT}/

Inputs: the current best model ${CUR}/ (params.json, cams.json, model/, score/, fit_report.json, its fitting code)${OTHER ? `; an independent second fit ${OTHER}/ (different strategy; a cross-check and a source of ideas and code)` : ''}; and the critics' findings ${RDIR}/findings_*.json with their evidence images (six lenses: the silhouettes in photos 01, 02 and 05; hub and interior edges; 3D consistency; strip close-ups).
1. Triage. Read every finding. Before acting on one, reproduce it yourself (look at its evidence, re-measure); reject what you cannot reproduce, with the reason. Group the rest by cause: cameras, hub dimensions, blade outline, blade surface (pitch, twist, camber), thickness, kernel limitation, mask error. Findings that several lenses report independently, and findings where the two independent fits disagree, come first.
2. Fix in order of impact on the photo overlays. Typical measures: add data terms the fit did not use (interior edges from ${ROOT}/work/edges01, edges02, edges05: root lines, blade edges over the hub, cut scars; hub ring edge points; strip sections; the loose blade); free parameters where a residual pattern demands it (principal point, more control points or outline points locally); re-weight priors that fight the photos. Where a critic proved the parametrisation cannot express what the photos show (root fillet or pad, rim rounding, thickness variation, wall draft, a lip, hub details), extend the kernel: in this round you ARE allowed to modify ${ROOT}/model (you are the only agent editing it): keep its tests passing, keep mesh and CAD the same geometry, keep old parameter files loadable, update its README. Where a critic proved a mask error, write a corrected mask into ${OUT}/mask_overrides/ and use it (never modify ${ROOT}/work or ${ROOT}/harness; if the harness needs a fix, describe it precisely in your report instead and work around it).
3. Re-optimise jointly on all three photos (reuse the fitters' code: copy it into your directory). One blade shape repeated at exactly 60 deg. No regressions: each photo's harness metrics must end equal or better than before unless you can justify the trade explicitly.
4. Deliver in ${OUT}/ the same file set as the input directory (params.json, cams.json, model/, score/ from the harness on photos 01, 02, 05 and all video views with all overlays, fit_report.json, history/ snapshots continuing the numbering for the process animation), a CAD build in ${OUT}/cad/ (fan.step, fan.stl via ${ROOT}/model/cad.py: must be one valid solid), and ${RDIR}/fix_report.json: for every finding id its status (fixed | partly | rejected-not-reproducible | cannot-fix, with the reason) and before/after numbers; the before/after metric table per photo; kernel changes; what you think is still wrong, with pixel locations.
LOOK at the final overlays and zoom tiles of all three photos before you finish. Budget up to about 75 minutes; if time runs short, deliver the best non-regressing state with an honest report.
`
const fix = await agent(fixTask + SHARED, { label: `fix:r${ROUND}`, phase: 'Fix', schema: REPORT })
return { round: ROUND, out: OUT, fix }
