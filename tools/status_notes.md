## Notes added as stages finished (newest facts; details in `reports/`)

- **Hub fit** (`work/hub/hub_profile.json`): one axisymmetric hub + three cameras sharing ONE fan frame (rotation about Z
  fixed by 17 point features) reproject onto photos 01/02/05 within ≈ 0.5 px rms on sharp edges. Outer Ø 77.0 ± 1.7 mm
  (top of wall), wall height 26.3 mm, draft ≈ +1.1°, shoulder fillet R4.2, flat face Ø53.4–68.6, recess floor Ø50.7 at
  z = −2.9, boss base/top Ø28.9/Ø23.8, boss top +0.7 mm, bore Ø5.9 D-shaped (4.4 across the flat; a 6 mm D-shaft),
  3 dimples at r = 20.6 mm. Fitted focal lengths are low: 0.63 / 0.75 / 0.83 × image height for 01 / 02 / 05.
  Recess depth and boss-top height are the weakest numbers (2.1–2.9 mm and +0.7–1.6 mm depending on edge definition).
- **Interior edges** (`work/edgesNN/edges.json`): each blade root starts about one third down the hub wall at its
  counter-clockwise (raised) end and descends clockwise at ≈ 40–45° to the bottom rim ≈ 33° of azimuth later; no pad
  or thick fillet at the root; bright rim-face bands appear only on the raised (ccw) edges; two mould witness lines on
  the wall repeat at 60°.
- **Open conflict to resolve with the 3D model**: photo 01's interior edges put the raised-end root corner of blades 3
  and 4 only ≈ 9–14 px above the bottom rim (about two thirds of the way DOWN the wall), whereas photo 05's analysis
  put it ≈ 8.7–10.7 ± 3.5 mm below the top of the wall (about one third down; model-dependent). Also in photo 01 the
  true hub outline beside blade 5 lies up to 5 px outside the `wall_silhouette_far` ellipse of scene01/hub.json
  (that ellipse follows a shading edge there). The review lens "hub" must check both.
- **Strip photos**: 03+04 = strip 1; 06 ≈ strip 2 (defocused, low weight); 09 = strip 7; 10 ≈ strip 6; 11 ≈ strip 5;
  12+13 = strip 7; 07/08 see `reports/profiles_07+08.json`. Orientation (which sawn edge / which end) is uncertain in
  several; `work/profiles/sections.json` settles it globally once the reconciliation finishes.
- **Harness** (`harness/README.md`): needs gcc for its compiled rasteriser (falls back to OpenCV, ≈ 0.5 px fatter).
  Synthetic self-test: photo-like boundary mean ≤ 0.12 px. It applies a weak focal prior centred at 1.0 × long side —
  the hub fit prefers lower f, so pass cameras explicitly (`--cams`) rather than trusting fresh fits with a poor model.
  Low video views with large ignore regions can score high IoU without being right.
- **20:10 UTC: all agents stopped** (model usage limit). Planform, sections reconciliation and the fits were cut off
  before producing their deliverables. See HANDOFF.md §0 and §0a for the lean plan.
