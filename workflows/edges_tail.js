
// ---------------- interior edges ----------------
function edgesTask(id) {
  const dir = `${ROOT}/work/edges${id}`
  const cut = id === '01'
    ? `g. Marker lines on blade 3 are NOT geometric edges, but trace their centre lines anyway as class marker_line (6 lines; ends where the ink stops): once the 3D model exists they tell where the saw cuts run on the blade surface.`
    : `g. cut_scar: the sawn root stubs/scars of the two removed blades (positions 2 and 3) on the hub wall. They show directly WHERE on the wall, over what height range and at what inclination a blade root attaches: trace each scar/stub band carefully (upper and lower outline, both end points, the hanging sliver separately), say which parts are sawn plastic surface, remaining blade stub, or shadow. Also the kerf wedge at blade 1's clockwise root corner (outline, and which side is hub wall / blade / bench).`
  return CONTEXT + `
## Your task: interior edges of the fan in photo ${id} -> ${dir}/

The silhouette mask (${ROOT}/work/scene${id}/mask_fan.png, see scene.json, blades.json and hub.json there) captures only the fan's OUTER outline. The 3D model will also be judged on its internal edges: lines inside the silhouette where the model predicts a visible edge, and it will be fitted to them. Measure them in photo ${id}.

Classes (name every polyline with its class and the blade index or indices, using the scene's blade indexing 0..5 from blades.json):
a. blade_over_hub: an edge of a blade seen in front of the hub wall or shoulder (near-side blades whose raised edge or root region overlaps the hub in the image).
b. hub_over_blade: the hub's outline (shoulder silhouette, wall, bottom rim) seen against a blade lying behind it (far-side blades disappear behind the hub; the hub outline continues inside the fan silhouette there).
c. root_line: the line along which a blade's visible face meets the hub wall (junction or fillet line), with its two end points; say whether a fillet, pad or thickening is visible at the root and how wide it is.
d. blade_over_blade: where one blade overlaps a neighbour, if anywhere.
e. rim_face: places where the blade's thickness (its edge face) is visible as a narrow band along the rim: polyline of the inner boundary of that band plus the band width in px along it (this tells the thickness and which rims are turned toward the camera).
f. other moulded features NOT already in scene${id}/hub.json (do not redo the hub rings): parting lines or steps on the wall, a lip at the wall bottom, gate or ejector marks, the outlined rectangular patches on the wall near blade roots, ribs seen through gaps.
${cut}
Exclude (but list separately as distractors, so nobody fits to them): handwriting, specular highlights, soft shading gradients and cast-shadow edges${id === '01' ? '' : ', marker ink'}.

Method: sub-pixel edge/ridge tracing (e.g. Canny or Steger-type line extraction at one or two scales on the L channel and on a local-contrast-normalised image) inside the fan mask eroded by about 2 px; then classify by LOOKING: tile the whole fan into zoomed crops (>= 4x, at least 12 tiles) with the candidate polylines drawn and numbered, decide for each what it physically is (which surface is in front, which blade), merge or split, and snap the accepted polylines to the gradient maximum along their normals. For each polyline give: points (full-resolution px, about 1 px spacing), class, blade index, which side of the edge is the nearer surface (if determinable), contrast, confidence (0-1) and sigma_px.

Deliver in ${dir}/: edges.json ({photo, polylines: [...], distractors: [...], notes}), edge_map.png (uint8, same size as the photo: strength of GEOMETRIC interior edges only, zero outside the eroded mask and on distractors), overlay tiles (overlay_tile_K.png, >= 4x) and one full overlay; LOOK at every tile and fix what is off by more than about 1 px. In the report list, per blade, which of its root line / edges-over-hub you could and could not measure, and anything surprising about how the blades meet the hub.
`
}

const IDS = (args && args.ids) || ['01', '02', '05']
const out = await parallel(IDS.map(id => () =>
  agent(edgesTask(id) + SHARED, { label: `edges:${id}`, phase: 'Interior edges', schema: REPORT })))
return { edges: out }
