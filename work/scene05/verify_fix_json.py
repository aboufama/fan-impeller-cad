"""Verifier fix 2: value-only edits (no key or format changes) to hub.json, stub.json, blades.json; originals kept as *.orig"""
from verify_lib import *
import shutil
for f in ('hub.json','stub.json','blades.json','scene.json'):
    if not os.path.exists(D+f+'.orig'): shutil.copy2(D+f, D+f+'.orig')
res=json.load(open(D+'verify_ell_fits.json'))
# ---------------- hub.json
h=json.load(open(D+'hub.json.orig')); F={f['name']:f for f in h['features']}
V=' | VERIFIER: '
F['wall_silhouette_far']['description']+=V+'independent free fit to the three gap arcs only (refined contour) agrees over the observed arc 125..305 deg to mean +0.02 / max 0.72 px; outside that arc b and theta are weakly determined (b +-1.7 px, theta +-5 deg, near-side extrapolation differs by up to 2.8 px). The hub outline over blades 5/0/1 is a soft low-contrast step (independent traces scatter +-1.4 px), so only the gap arcs are hard data.'
F['wall_bottom_rim']['description']+=V+'the right-flank arc (v=450..491, contour 1059..1101) is NOT rim: it is the limb/shoulder outline carrying the sawn-flush root scar of removed blade 2 (now in mask_ignore). The two clean arcs alone (right_lower, bottom) allow a degenerate family of ellipses (a 134..143 px, centre sliding ~8 px along the projected axis: rim radius trades against wall height; a shape-constrained refit without the flank gives cx 516.15 cy 501.55 a 134.19 b 128.68). This ellipse still fits the two clean arcs (mean -0.08 / +0.26 px, rms 0.43 / 0.89) and is kept, but use the contour arcs themselves, not the ellipse, as data. In this near-axial view 1 px on the bottom arc = 1.8 mm of wall height.'
F['wall_bottom_rim']['confidence']=0.3
F['recess_top_edge']['description']+=V+'confirmed: a fit to the far-side rise points plus the near-side highlight peaks of the lit step wall (5.1-6 px outside the floor edge at 90 deg, not <=2 px) lies within mean +0.13 / max 1.56 px of this ellipse. A far-arc-only free fit is misleading (2.4 px inside on the near side). Step run ~2.1 mm, depth ~2.0-2.5 mm from the band widths (10 px far / ~5.3 px near).'
F['recess_floor_edge']['description']+=V+'independent ray/gradient refit (far drop + near dark line): cx 499.11 cy 468.52 a 97.42 b 92.68 theta -42.4, ellipse-to-ellipse max 0.77 px: ok.'
F['boss_base']['description']+=V+'independent refit agrees to 0.13 px (cx 498.75 cy 467.86 a 55.54 b 53.05 theta -37.2).'
F['boss_top_edge']['description']+=V+'independent refit agrees to 0.06 px (cx 496.02 cy 462.63 a 46.51 b 44.01 theta -37.5). Boss height from two independent cues (centre parallax 5.86 px; flank width 14.9 px near / 3.2 px far) is 4.8-5.3 mm at tilt 17.4 deg, which is larger than the 3.9 mm of the photo-01 analysis.'
b=res['bore_round']; ch=res['bore_chord']
F['bore']['description']+=V+'the round part re-measured as the half-level contour in LINEAR light (the L-based contour is biased ~0.3 px toward the dark side) gives cx %.2f cy %.2f a %.2f b %.2f (same shape constraint), i.e. a radius 0.4 px (3.5 %%) larger: outer edge of the opening incl. any chamfer, ~6.0 mm at the baseline scale. Chord (linear light): through (%.2f,%.2f), direction %.1f deg, %.2f px from that centre = 0.47 R. The straight lower boundary bulges slightly DOWN-screen, opposite to what the far edge of a blind-hole floor would do, and the bright part is level with the boss top: a D-shaped bore (flat on the screen-lower side) is the consistent reading. Values in this record are the author\'s (difference < 1 px).'%(b['cx'],b['cy'],b['a'],b['b'],ch['point'][0],ch['point'][1],np.rad2deg(np.arctan2(ch['direction'][1],ch['direction'][0])),ch['distance_from_centre_px'])
t0=h['hub_wall_tangent_lines'][0]; t0['note']+=V+'this flank carries the sawn-flush root scar of removed blade 2 (bright rough strip 3-4 px wide with a dark crevice line inside, v 445..500); it agrees with the predicted pristine hub silhouette only to about +-1 px and is now in mask_ignore.'; t0['confidence']=0.4
atomic_json(D+'hub.json',h)
# ---------------- stub.json
s=json.load(open(D+'stub.json.orig'))
s['stubs'][1]['description']+=V+'on the right flank v 445..500 (contour ~1050..1113) the silhouette is the sawn scar itself (bright rough strip 3-4 px wide, dark crevice line on its inner side); compared with the hub cylinder predicted from an independent 3D fit it is flush to about +-1 px (f = 1.0 x H: +0.9 / -0.1 px), so the "no protruding stub > 2 px" statement holds, but the segment is not pristine wall and has been added to mask_ignore (polygon blade2_sawn_root_scar_right_flank, u 639..659, v 444..512). The clean rim starts at contour ~1124 (v > 512).'
s['stubs'][0]['description']+=V+'the darker band at the bottom of the wall left of the sliver is a rectangular patch only for u 481..505 (bounded by the line v~621 and the oblique tick (501,621)-(507,629)); from u 507 to 545 the wall runs smoothly down to the rim (v 631-632): no stub ledge there.'
atomic_json(D+'stub.json',s)
# ---------------- blades.json
bl=json.load(open(D+'blades.json.orig'))
b4=[x for x in bl['blades'] if x['index']==4][0]
keep=[]; removed=[]
for hl in b4['highlight_lines']:
    p=np.array(hl['polyline'])
    if p[:,0].mean()>560: removed.append(hl)       # lies on the blade-3 stub band (u 585..617, v 571..601), not on blade 4
    else: keep.append(hl)
b4['highlight_lines']=keep
bl['notes']+=V+'removed one highlight polyline wrongly listed under blade 4 ((617.2,571.2)..(585.2,601.4)): it lies on the cut stub of blade 3. Blade count/indexing, tips (blunt maxima, blade 5 +-3 contour points), junction indices and the higher-edge statements were checked against the refined contour: ok. contour_fan.json was refined by <=0.25 px along the normals with unchanged indexing, so the u,v of tips/junctions stored here can differ from contour_fan.json[points][contour_index] by up to 0.25 px (cw_corner_of_blade 0.41 px).'
atomic_json(D+'blades.json',bl)
print('removed highlight lines:',len(removed), [ (r['polyline'][0],r['polyline'][-1]) for r in removed])
